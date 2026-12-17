import json

from video2context.analysis import transcribe


def test_times_are_shifted_to_source_and_clamped():
    segments = [{"start": 0.0, "end": 1.5, "text": "a"}, {"start": 1.5, "end": 9.0, "text": "b"}]
    moved = transcribe.to_source_time(segments, 1.27, 5.0)
    assert [(s["start"], s["end"]) for s in moved] == [(1.27, 2.77), (2.77, 5.0)]
    assert transcribe.to_source_time(segments, 0.0, None) == segments


def test_range_comes_from_step_one(tmp_path):
    assert transcribe.saved_range(tmp_path) == [0.0, None]
    (tmp_path / "scenes.json").write_text(json.dumps({"params": {"start": 0.37, "end": 25.13}}))
    assert transcribe.saved_range(tmp_path) == [0.37, 25.13]


def test_old_transcript_is_never_overwritten_without_force(tmp_path, capsys):
    folder = tmp_path / "a"
    folder.mkdir()
    (folder / "scenes.json").write_text(json.dumps({"params": {"start": 1.0, "end": 2.0}}))
    (folder / "transcript.json").write_text(json.dumps({"segments": []}))
    assert transcribe.main(["a.mp4", "--output", str(tmp_path)]) == 0
    assert "--force" in capsys.readouterr().out
    assert json.loads((folder / "transcript.json").read_text()) == {"segments": []}
