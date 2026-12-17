import pytest
from test_labeling import good_labels
from test_layout import voice
from test_scenes import make_video

from video2context.__main__ import COMMANDS, main
from video2context.analysis import pipeline
from video2context.common import load, save


def folders(root, *names):
    return [x for name in names for x in (f"--{name}", str(root / name))]


@pytest.mark.parametrize("command", COMMANDS)
def test_every_command_opens(command):
    with pytest.raises(SystemExit) as stop:
        main([command, "-h"])
    assert stop.value.code == 0


def test_unknown_command_is_refused(capsys):
    assert main(["la"]) == 2
    assert "analyze" in capsys.readouterr().out


def test_analyze_keeps_old_scenes_when_no_options(tmp_path, monkeypatch):
    video = tmp_path / "input" / "Dầu gội.mp4"
    video.parent.mkdir()
    make_video(video, 3)
    monkeypatch.setattr(pipeline.transcribe, "main", lambda argv: save(
        tmp_path / "output" / video.stem / "transcript.json", {"segments": []}) or 0)
    run = lambda *extra: pipeline.analyze([str(video), *extra, *folders(tmp_path, "output", "labels")])
    path = tmp_path / "output" / video.stem / "scenes.json"
    assert run("--crop", "0", "0.5") == 0
    before = load(path)
    assert run() == 0 and load(path) == before
    assert run("--crop", "0", "0.6") == 0 and load(path) != before


def test_publish_writes_nothing_when_labels_are_wrong(tmp_path):
    save(tmp_path / "output/a/scenes.json", {"video": "a.mp4", "scenes": [{"id": 1, "start": 0.0, "end": 9.0}]})
    save(tmp_path / "output/a/transcript.json", {"segments": []})
    save(tmp_path / "labels/a/labels.json", good_labels(2))
    save(tmp_path / "labels/a/voice_roles.json", voice())
    assert pipeline.publish(["a", *folders(tmp_path, "output", "labels", "library")]) == 1
    assert not (tmp_path / "library").exists() and not (tmp_path / "output/a/structure.json").exists()
