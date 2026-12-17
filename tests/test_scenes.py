import cv2
import numpy as np
import pytest

from video2context.analysis import scenes

FPS = 25
SIZE = (160, 240)  # rộng, cao


def make_video(path, scene_count, frames_per_scene=25, moving_rows=(0, 240)):
    """Mỗi cảnh là một hoạ tiết khác nhau; ngoài moving_rows là giao diện đứng yên."""
    rng = np.random.default_rng(0)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, SIZE)
    assert writer.isOpened()
    top, bottom = moving_rows
    for _ in range(scene_count):
        frame = np.full((SIZE[1], SIZE[0], 3), (0, 90, 255), np.uint8)
        pattern = rng.integers(0, 256, (6, 4, 3), np.uint8)
        frame[top:bottom] = cv2.resize(pattern, (SIZE[0], bottom - top), interpolation=cv2.INTER_NEAREST)
        for _ in range(frames_per_scene):
            writer.write(frame)
    writer.release()
    return path


def test_finds_cuts_at_right_time(tmp_path):
    result = scenes.detect_scenes(make_video(tmp_path / "a.mp4", 3))
    assert result["cut_count"] == 2
    assert [s["start_frame"] for s in result["scenes"]] == [0, 25, 50]
    assert result["scenes"][1]["start"] == pytest.approx(1.0, abs=0.01)
    assert result["scenes"][-1]["end_frame"] == 75


def test_video_without_cut_is_one_scene(tmp_path):
    result = scenes.detect_scenes(make_video(tmp_path / "a.mp4", 1, 50))
    assert (result["scene_count"], result["cut_count"]) == (1, 0)


def test_crop_selects_region(tmp_path):
    video = make_video(tmp_path / "a.mp4", 3, moving_rows=(0, 120))
    assert scenes.detect_scenes(video, crop=(0, 0.5))["cut_count"] == 2
    assert scenes.detect_scenes(video, crop=(0.6, 1))["cut_count"] == 0


@pytest.mark.parametrize("crop", [(0.5, 0.5), (0.8, 0.2), (-0.1, 1), (0, 1.1)])
def test_rejects_bad_crop(crop):
    with pytest.raises(ValueError):
        scenes.crop_rows(100, crop)


def test_process_caches_until_params_change(tmp_path):
    video = make_video(tmp_path / "Dầu gội.mp4", 2)
    out = tmp_path / "kết quả"
    assert scenes.process(video, out)[1] is False
    assert (out / "Dầu gội" / "scenes_sheet.jpg").stat().st_size > 0
    assert scenes.process(video, out)[1] is True
    assert scenes.process(video, out, crop=(0, 0.5))[1] is False


def test_bad_video_does_not_stop_others(tmp_path, capsys):
    good = make_video(tmp_path / "good.mp4", 2)
    code = scenes.main([str(tmp_path / "missing.mp4"), str(good), "--output", str(tmp_path / "out")])
    captured = capsys.readouterr()
    assert code == 1
    assert "missing.mp4: LỖI" in captured.err
    assert "good.mp4: 2 cảnh, 1 cut" in captured.out


def test_flash_frames_count_as_one_cut():
    values = [2.0] * 60
    values[30] = values[33] = 50.0  # cảnh cũ loé lại 3 frame ngay chỗ cắt
    assert scenes.find_cuts(values, fps=30) == [30]


def test_fast_motion_is_not_a_cut():
    values = [20.0] * 60
    values[30] = 45.0  # tay chuyển động nhanh: điểm cao nhưng xung quanh cũng cao
    assert scenes.find_cuts(values, fps=30) == []
    values[30] = 60.0
    assert scenes.find_cuts(values, fps=30) == [30]


def test_start_end_exclude_extra_parts(tmp_path):
    video = make_video(tmp_path / "a.mp4", 4)
    result = scenes.detect_scenes(video, start=1.0, end=3.0)
    assert [(s["start_frame"], s["end_frame"]) for s in result["scenes"]] == [(25, 50), (50, 75)]
    with pytest.raises(ValueError):
        scenes.detect_scenes(video, start=3.0, end=1.0)
