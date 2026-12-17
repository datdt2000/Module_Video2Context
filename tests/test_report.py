import pytest

from video2context.analysis import report, transcribe
from video2context.common import load, save


def sample():
    scenes = {"video": "a.mp4", "scenes": [
        {"id": i, "start": s, "end": e} for i, (s, e) in enumerate([(1, 2), (2, 4), (4, 5), (5, 6), (6, 8)], 1)]}
    tags = ["problem", "problem", "product_intro", "result", "problem"]
    labels = {
        "product_first_scene": 3,
        "notes": dict.fromkeys(("name", "opening", "trust", "people", "ending"), "x"),
        "scenes": [{"id": i, "label": t, "visual": "v"} for i, t in enumerate(tags, 1)],
    }
    transcript = {"segments": [{"start": 1, "end": 2, "text": "một"}, {"start": 3.5, "end": 4.9, "text": "hai"}]}
    return scenes, labels, transcript


def test_structure_counts_and_times_are_relative_to_start():
    result = report.build_structure(*sample())
    assert (result["duration"], result["shot_count"]) == (7, 5)
    assert (result["product_first_seen"], result["first_result"]) == (3, 4)
    assert [s["shots"] for s in result["sections"]] == [[1, 2], [3], [4], [5]]
    assert result["opening_problem"]["end"] == 3
    assert result["totals"]["problem"] == {"shot_count": 3, "seconds": 5.0}
    assert [s["voice"] for s in result["scenes"]] == ["một", "", "hai", "", ""]
    assert "2 đoạn, 3,0s" in report.render([result])


def test_rejects_labels_that_do_not_match_scenes():
    scenes, labels, transcript = sample()
    labels["scenes"].pop()
    with pytest.raises(ValueError):
        report.build_structure(scenes, labels, transcript)


def test_rejects_unknown_label():
    scenes, labels, transcript = sample()
    labels["scenes"][0]["label"] = "abc"
    with pytest.raises(ValueError):
        report.build_structure(scenes, labels, transcript)


def test_removes_invented_ending_even_when_split():
    texts = ["thật", "", "Để không bỏ lỡ những video hấp", "dẫn."]
    assert [s["text"] for s in transcribe.clean_segments([{"text": t} for t in texts])] == ["thật"]


def test_comparison_only_when_several_videos(tmp_path):
    scenes, labels, transcript = sample()
    for name in ("a", "b"):
        save(tmp_path / "output" / name / "scenes.json", scenes)
        save(tmp_path / "output" / name / "transcript.json", transcript)
        save(tmp_path / "labels" / name / "labels.json", labels)
    paths = ["--output", str(tmp_path / "output"), "--labels", str(tmp_path / "labels")]
    assert report.main(["a", *paths]) == 0
    assert load(tmp_path / "output/a/structure.json")["shot_count"] == 5
    assert not (tmp_path / "output/comparison.md").exists()
    assert report.main(["a", "b", *paths]) == 0
    assert (tmp_path / "output/comparison.md").is_file()
