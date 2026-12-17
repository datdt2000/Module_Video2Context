from pathlib import Path

import pytest

from video2context.writing import script
from video2context.common import LABELS, ROLES, load, save
from video2context.writing import package


def beat(order, role, **extra):
    return {"order": order, "role": role, "cue": "c", "optional": False, "words": 6, "shot_count": 1,
            "shots": [{"label": "problem", "seconds": 1.0}], "example_text": "một hai ba bốn năm sáu bảy tám"} | extra


def layout():
    return {"id": "mau", "name": "Mẫu", "words_per_second": 4.0, "beats": [
        beat(1, "problem"), beat(2, "proof", optional=True), beat(3, "cta", secondary_role="curiosity")]}


def product(**extra):
    base = dict.fromkeys(script.PRODUCT_KEYS) | dict.fromkeys(script.REQUIRED, "x")
    return base | {"name": "Kem Gót"} | extra


def shot(text="cận gót", **extra):
    return {"description": text, "footage": "any", "must_show": ["gót"], "queries_vi": ["a"], "queries_en": ["b"]} | extra


def good():
    return {"layout_id": "mau", "title": "t", "narrator": "n",
            "lines": [{"beat": 1, "text": "gót chân nứt đau", "shots": [shot()]},
                      {"beat": 3, "text": "lấy cái này đi", "shots": [shot("hộp")]}],
            "skipped": [{"beat": 2, "reason": "chưa có bằng chứng"}]}


def test_good_script_passes():
    assert script.script_problems(good(), layout(), product()) == []


@pytest.mark.parametrize("change, expected", [
    (lambda s: s["lines"].reverse(), "đúng thứ tự"),
    (lambda s: s["skipped"].clear(), "đúng thứ tự"),
    (lambda s: s["lines"].append(dict(s["lines"][1])), "đúng thứ tự"),
    (lambda s: s["skipped"][0].update(reason=""), "lý do"),
    (lambda s: s["lines"][0].update(text="a " * 9), "tối đa 8"),
    (lambda s: s["lines"][0].update(text="giá {price}"), "chưa điền"),
    (lambda s: s["lines"][0].update(shots=[]), "cảnh quay"),
    (lambda s: s["lines"][0].update(shots=["cận gót"]), "object"),
    (lambda s: s["lines"][0]["shots"][0].update(footage="web"), "footage"),
    (lambda s: s["lines"][0]["shots"][0].update(must_show=[]), "must_show"),
    (lambda s: s.update(to_confirm=[{"beat": 2, "claim": "x"}]), "to_confirm"),
    (lambda s: s["lines"][0].update(text="Hai ba, bốn năm sáu bảy"), "chép lại"),
    (lambda s: s["lines"][1].update(text="mua kem gót đi"), "gây tò mò"),
])
def test_bad_script_is_reported(change, expected):
    data = good()
    change(data)
    assert any(expected in p for p in script.script_problems(data, layout(), product()))


def test_main_beat_cannot_be_skipped():
    data = good()
    data["skipped"].append({"beat": data["lines"].pop(0)["beat"], "reason": "r"})
    assert any("không được bỏ" in p for p in script.script_problems(data, layout(), product()))


def test_claim_needs_product_fact():
    data = good()
    data["skipped"] = []
    data["lines"].insert(1, {"beat": 2, "text": "đã kiểm nghiệm", "shots": [shot("giấy")]})
    assert any("cần thông tin proof" in p for p in script.script_problems(data, layout(), product()))
    assert script.script_problems(data, layout(), product(proof="giấy kiểm nghiệm")) == []


def test_product_must_state_unknowns():
    data = product()
    del data["price"]
    data["usage"] = None
    assert len(script.product_problems(data)) == 2


def test_build_writes_readable_file(tmp_path, capsys):
    for path, data in (("products/kem/info", product()), ("library/mau", layout()), ("products/kem/kich_ban/mau", good())):
        save(tmp_path / f"{path}.json", data)
    (tmp_path / "products/_huong_dan.md").write_text("hướng dẫn", encoding="utf-8")
    paths = [x for k in ("products", "library") for x in (f"--{k}", str(tmp_path / k))]
    assert script.main(["product", "kem", *paths]) == 0
    assert script.main(["build", "kem", *paths]) == 0
    text = (tmp_path / "products/kem/kich_ban/index.md").read_text(encoding="utf-8")
    assert "gót chân nứt đau" in text and "Câu đã bỏ: 2 (Đưa bằng chứng): chưa có bằng chứng." in text
    folder = tmp_path / "products/kem/ban_giao/mau"
    assert load(folder / "kich_ban.json")["status"] == "ready"
    assert (folder / "HUONG_DAN.md").read_text(encoding="utf-8") == "hướng dẫn"
    assert script.main(["check", "missing", *paths]) == 1


def test_package_shots_cover_whole_video_and_keep_claims():
    data, frame = good(), layout()
    frame["beats"][0] |= {"shot_count": 2, "shots": [{"label": "problem", "seconds": 9.0}, {"label": "result", "seconds": 0.1}]}
    data["lines"][0]["shots"].append(shot("gót lành"))
    data["lines"].insert(1, {"beat": 2, "text": "đã kiểm nghiệm", "shots": []})
    data["to_confirm"] = [{"beat": 1, "claim": "gót hết nứt"}]
    result = package.build_package("id", product(), data, frame)
    shots = [s for line in result["lines"] for s in line["shots"]]
    assert [s["label"] for s in shots] == ["problem", "result", "problem"]
    assert shots[0]["start"] == 0 and shots[-1]["end"] == result["video"]["duration"]
    assert all(a["end"] == b["start"] for a, b in zip(shots, shots[1:]))
    assert result["status"] == "draft" and result["lines"][0]["unconfirmed_claims"] == ["c1"]


def test_short_shots_are_stretched_without_changing_total():
    assert package.split_time(4.0, [9.0, 0.1]) == pytest.approx([3.4, 0.6])
    assert package.split_time(0.8, [3.0, 1.0]) == pytest.approx([0.4, 0.4])


def test_guide_explains_every_field_and_label():
    guide = (Path(__file__).parent.parent / "products/_huong_dan.md").read_text(encoding="utf-8")
    result = package.build_package("id", product(), good(), layout())
    line = result["lines"][0]
    used = {*LABELS, *ROLES, *script.FOOTAGE, *line["shots"][0], "status", "unconfirmed_claims", package.SCHEMA}
    assert [name for name in used if name not in guide] == []
