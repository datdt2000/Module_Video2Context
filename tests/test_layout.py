import json

import pytest

from video2context.analysis import layout
from video2context.common import load, save

# câu 1 nói 8 tiếng, câu 2 nói 2 tiếng, câu 3 nói 5 tiếng; `text` trong voice() ngắn hơn vì đã chép gọn
SEGMENTS = [{"start": 1.0, "end": 4.2, "text": "a b c d e f g h"}, {"start": 4.2, "end": 5.0, "text": "a b c d"},
            {"start": 5.0, "end": 11.0, "text": "a b c d e"}]


def scenes():
    return {"scenes": [{"id": 1, "start": 1.0, "end": 3.0}, {"id": 2, "start": 3.0, "end": 4.0},
                       {"id": 3, "start": 4.0, "end": 11.0}]}


def structure():
    shots = [{"id": s["id"], "start": s["start"] - 1, "end": s["end"] - 1, "label": label, "visual": "v"}
             for s, label in zip(scenes()["scenes"], ("problem", "problem", "cta"))]
    return {"video": "a.mp4", "source_offset": 1.0, "duration": 10.0, "shot_count": 3, "scenes": shots}


def voice():
    info = dict.fromkeys(layout.LAYOUT_KEYS, "x") | {"product": "Dầu gội", "needs": ["y"]}
    return {"layout": info, "utterances": [
        {"id": 1, "start": 1.0, "end": 4.2, "role": "problem", "text": "một hai ba", "cue": "nói vấn đề"},
        {"id": 2, "start": 4.2, "end": 4.6, "role": "reason_to_buy", "text": "rẻ", "cue": "nói giá"},
        {"id": 3, "start": 5.0, "end": 11.0, "role": "cta", "secondary_role": "curiosity", "text": "mua đi", "cue": "rủ"},
    ]}


def test_layout_keeps_every_shot_once_and_uses_relative_time():
    result = layout.build_layout(structure(), voice(), SEGMENTS)
    assert [b["shot_count"] for b in result["beats"]] == [2, 0, 1]
    assert sum(b["shot_count"] for b in result["beats"]) == result["shot_count"]
    assert (result["beats"][0]["start_percent"], result["beats"][0]["percent"]) == (0.0, 32.0)
    assert result["beats"][2]["percent"] == 60.0
    text = layout.render_index([result])
    assert "Kêu gọi mua + gây tò mò" in text and "Nêu vấn đề x2" in text
    assert "Kêu gọi mua (v)" in text


def test_optional_and_narrator_reach_the_library():
    data = voice()
    data["utterances"][1]["optional"] = True
    result = layout.build_layout(structure(), data, SEGMENTS)
    assert [b["optional"] for b in result["beats"]] == [False, True, False]
    assert result["narrator"] == "x"
    assert "2 (bỏ được)" in layout.render_index([result])
    del data["layout"]["narrator"]
    assert layout.find_problems(scenes(), data) == ["layout thiếu 'narrator'"]


def test_novelties_compare_with_rest_of_library():
    old = layout.build_layout(structure(), voice(), SEGMENTS)
    assert layout.novelties(old, [old]) == []
    data = voice()
    data["utterances"][0]["role"] = "warning"
    assert len(layout.novelties(layout.build_layout(structure(), data, SEGMENTS), [old])) == 2


def test_words_come_from_what_was_really_spoken():
    result = layout.build_layout(structure(), voice(), SEGMENTS)
    assert [b["words"] for b in result["beats"]] == [8, 2, 5]
    assert result["words_per_second"] == 1.6


def test_shot_without_speech_goes_to_nearest_line():
    lines = [{"id": 1, "start": 0, "end": 1}, {"id": 2, "start": 5, "end": 6}]
    groups = layout.assign_shots([{"start": 4, "end": 4.8}], lines)
    assert (len(groups[1]), len(groups[2])) == (0, 1)


def test_valid_voice_has_no_problem():
    assert layout.find_problems(scenes(), voice()) == []


@pytest.mark.parametrize("index, change", [
    (0, {"role": "abc"}), (0, {"secondary_role": "problem"}), (0, {"cue": ""}), (0, {"cue": "Khen dầu gội"}),
    (1, {"start": 2.0}), (2, {"end": 20.0}), (2, {"id": 9}), (1, {"start": None}), (1, {"optional": "có"}),
])
def test_bad_utterance_is_reported(index, change):
    data = voice()
    data["utterances"][index] |= change
    assert layout.find_problems(scenes(), data)


def test_build_writes_library_and_keeps_performance(tmp_path, capsys):
    for kind, name, data in (("output", "scenes", scenes()), ("output", "structure", structure()),
                             ("output", "transcript", {"segments": SEGMENTS}),
                             ("labels", "voice_roles", voice())):
        save(tmp_path / kind / "a" / f"{name}.json", data)
    command = ["build", "a", *(x for k in ("output", "labels", "library") for x in (f"--{k}", str(tmp_path / k)))]
    assert layout.main(command) == 0
    path = tmp_path / "library" / "a.json"
    saved = load(path)
    saved["performance"]["views"] = 1000
    path.write_text(json.dumps(saved), encoding="utf-8")
    assert layout.main(command) == 0
    assert load(path)["performance"]["views"] == 1000
    assert (tmp_path / "library" / "index.md").is_file()
    assert layout.main([*command[:1], "missing", *command[2:]]) == 1
