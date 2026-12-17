import json

import pytest
from test_scenes import make_video

from video2context.analysis import labeling, scenes
from video2context.common import load


def good_labels(count):
    return {
        "product_first_scene": 1,
        "notes": dict.fromkeys(labeling.NOTE_KEYS, "x"),
        "scenes": [{"id": i, "label": "problem", "visual": "v"} for i in range(1, count + 1)],
    }


@pytest.fixture
def project(tmp_path):
    (tmp_path / "input").mkdir()
    video = make_video(tmp_path / "input" / "Dầu gội.mp4", 3)
    scenes.process(video, tmp_path / "output", crop=(0, 0.5))
    folder = tmp_path / "output" / "Dầu gội"
    segments = [{"start": 0.5, "end": 1.5, "text": "vắt hai cảnh"}]
    (folder / "transcript.json").write_text(json.dumps({"segments": segments}), encoding="utf-8")
    return folder


def run(project, action, *extra):
    root = project.parent.parent
    paths = [x for k in ("input", "output", "labels") for x in (f"--{k}", str(root / k))]
    return labeling.main([action, project.name, *paths, *extra])


def labels_of(project):
    folder = project.parent.parent / "labels" / project.name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


@pytest.mark.parametrize("length", [1, 2, 8, 100])
def test_picked_frames_stay_inside_scene(length):
    picks = labeling.pick_frames({"start_frame": 10, "end_frame": 10 + length})
    assert len(picks) == 3 and picks == sorted(picks)
    assert all(10 <= p < 10 + length for p in picks)


def test_prepare_writes_pages_and_speech_for_each_scene(project, capsys):
    assert run(project, "prepare") == 0
    out = capsys.readouterr().out
    assert (project / "frames" / "page_01.jpg").stat().st_size > 0
    assert out.count("vắt hai cảnh") == 2 and "(không có lời)" in out
    assert "labels.json" in out and "voice_roles.json" in out


def test_prepare_never_points_at_existing_labels(project, capsys):
    (labels_of(project) / "labels.json").write_text("{}", encoding="utf-8")
    run(project, "prepare")
    out = capsys.readouterr().out
    assert "labels.new.json" in out and "voice_roles.json" in out


def test_pages_split_when_too_tall(project):
    data = load(project / "scenes.json")
    video = project.parent.parent / "input" / "Dầu gội.mp4"
    assert len(labeling.save_pages(video, data, project / "frames", max_height=1)) == 2


def test_find_problems():
    data = {"scenes": [{"id": 1}, {"id": 2}]}
    assert labeling.find_problems(data, good_labels(2)) == []
    assert labeling.find_problems(data, good_labels(1))
    bad = good_labels(2)
    bad["scenes"][0]["label"] = "abc"
    bad["scenes"][1]["visual"] = ""
    bad["product_first_scene"] = 9
    del bad["notes"]["trust"]
    assert len(labeling.find_problems(data, bad)) == 4


def test_compare_lists_changed_scenes(project, capsys):
    old, new = good_labels(3), good_labels(3)
    new["scenes"][1]["label"] = "result"
    for name, data in (("labels.json", old), ("labels.new.json", new)):
        (labels_of(project) / name).write_text(json.dumps(data), encoding="utf-8")
    assert run(project, "compare") == 0
    out = capsys.readouterr().out
    assert "Trùng 2/3" in out and "cảnh 2: problem -> result" in out


def test_missing_file_is_reported(project, capsys):
    assert run(project, "check") == 1
    assert "LỖI" in capsys.readouterr().err
