import json

import pytest

from video2context import script


def beat(order, role, **extra):
    return {"order": order, "role": role, "cue": "c", "optional": False, "words": 6, "shot_count": 1,
            "shots": [], "example_text": "một hai ba bốn năm sáu bảy tám"} | extra


def layout():
    return {"id": "mau", "name": "Mẫu", "words_per_second": 4.0, "beats": [
        beat(1, "problem"), beat(2, "proof", optional=True), beat(3, "cta", secondary_role="curiosity")]}


def product(**extra):
    base = dict.fromkeys(script.PRODUCT_KEYS) | dict.fromkeys(script.REQUIRED, "x")
    return base | {"name": "Kem Gót"} | extra


def good():
    return {"layout_id": "mau", "title": "t", "narrator": "n",
            "lines": [{"beat": 1, "text": "gót chân nứt đau", "shots": ["cận gót"]},
                      {"beat": 3, "text": "lấy cái này đi", "shots": ["hộp"]}],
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
    data["lines"].insert(1, {"beat": 2, "text": "đã kiểm nghiệm", "shots": ["giấy"]})
    assert any("cần thông tin proof" in p for p in script.script_problems(data, layout(), product()))
    assert script.script_problems(data, layout(), product(proof="giấy kiểm nghiệm")) == []


def test_product_must_state_unknowns():
    data = product()
    del data["price"]
    data["usage"] = None
    assert len(script.product_problems(data)) == 2


def test_build_writes_readable_file(tmp_path, capsys):
    for folder, name, data in (("products", "kem", product()), ("library", "mau", layout()), ("scripts/kem", "mau", good())):
        (tmp_path / folder).mkdir(parents=True)
        (tmp_path / folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    paths = [x for k in ("products", "scripts", "library") for x in (f"--{k}", str(tmp_path / k))]
    assert script.main(["product", "kem", *paths]) == 0
    assert script.main(["build", "kem", *paths]) == 0
    text = (tmp_path / "scripts/kem/index.md").read_text(encoding="utf-8")
    assert "gót chân nứt đau" in text and "Câu đã bỏ: 2 (Đưa bằng chứng): chưa có bằng chứng." in text
    assert script.main(["check", "missing", *paths]) == 1
