"""Bước 1: tìm các cảnh (đoạn giữa hai điểm cut) trong video.

Chạy: python -m video2context scenes input/*.mp4 --crop 0.12 0.53
Kết quả: output/<tên video>/scenes.json và scenes_sheet.jpg (ảnh để kiểm tra bằng mắt).
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from scenedetect import ContentDetector, SceneManager, StatsManager, open_video

from video2context.common import add_folders, load, save

FULL_FRAME = (0.0, 1.0)


def crop_rows(height: int, crop: tuple[float, float]) -> tuple[int, int]:
    """Đổi vùng cắt theo tỉ lệ chiều cao thành hàng pixel [đầu, cuối)."""
    top, bottom = crop
    if not 0 <= top < bottom <= 1:
        raise ValueError(f"Vùng cắt không hợp lệ: {crop}, cần 0 <= trên < dưới <= 1")
    return int(height * top), int(height * bottom)


def find_cuts(scores, fps: float, min_score=27.0, min_ratio=2.8, min_scene_sec=0.25) -> list[int]:
    """Tìm frame bắt đầu cảnh mới từ mức khác biệt giữa frame k-1 và k.

    Một cut phải vừa khác biệt nhiều (min_score), vừa nổi bật so với trung vị của
    các frame xung quanh (min_ratio), để chuyển động nhanh không bị tính là cut.
    Các đỉnh cách nhau dưới min_scene_sec (frame loé, hiệu ứng chuyển cảnh) gộp thành một cut.
    """
    scores = np.asarray(scores, dtype=float)
    window = max(2, round(fps * 0.27))
    gap = max(1, round(fps * min_scene_sec))
    cuts, last_peak = [], 0  # đỉnh sát đầu video được gộp vào cảnh đầu tiên
    for k in range(1, len(scores)):
        if scores[k] < min_score:
            continue
        around = np.concatenate([scores[max(1, k - window) : k], scores[k + 1 : k + 1 + window]])
        baseline = max(float(np.median(around)), 1.0) if len(around) else 1.0
        if scores[k] / baseline < min_ratio:
            continue
        if k - last_peak >= gap:
            cuts.append(k)
        last_peak = k
    return cuts


def detect_scenes(video: Path, crop=FULL_FRAME, start=0.0, end=None,
                  min_score=27.0, min_ratio=2.8, min_scene_sec=0.25) -> dict:
    """Trả về danh sách cảnh trong khoảng [start, end) giây, chỉ xét phần hình trong `crop`."""
    if not video.is_file():
        raise FileNotFoundError(f"Không tìm thấy video: {video}")
    stream = open_video(str(video))
    fps = float(stream.frame_rate)
    width, height = stream.frame_size
    top, bottom = crop_rows(height, crop)

    stats = StatsManager()
    manager = SceneManager(stats)
    manager.add_detector(ContentDetector())  # chỉ dùng để tính điểm content_val
    manager.crop = (0, top, width - 1, bottom - 1)
    frame_count = manager.detect_scenes(stream)

    first = round(start * fps)
    last = frame_count if end is None else min(frame_count, round(end * fps))
    if not 0 <= first < last:
        raise ValueError(f"Khoảng thời gian không hợp lệ: {start} - {end} giây")
    scores = [float(stats.get_metrics(k, ["content_val"])[0] or 0) for k in range(first, last)]
    cuts = [first + k for k in find_cuts(scores, fps, min_score, min_ratio, min_scene_sec)]

    edges = [first, *cuts, last]
    scenes = [
        {
            "id": i,
            "start": round(a / fps, 3),
            "end": round(b / fps, 3),
            "start_frame": a,
            "end_frame": b,  # không tính frame này
        }
        for i, (a, b) in enumerate(zip(edges, edges[1:]), 1)
    ]
    return {
        "video": video.name,
        "fps": fps,
        "scene_count": len(scenes),
        "cut_count": len(cuts),
        "scenes": scenes,
    }


def save_image(path: Path, image: np.ndarray) -> None:
    """Thay cho cv2.imwrite: trên Windows hàm đó không ghi được vào đường dẫn có dấu tiếng Việt."""
    ok, data = cv2.imencode(path.suffix, image)
    if not ok:
        raise OSError(f"Không ghi được ảnh: {path}")
    path.write_bytes(data.tobytes())


def save_sheet(video: Path, scenes: list[dict], crop, path: Path, columns=5, cell_width=150) -> None:
    """Ghép ảnh đầu | ảnh cuối của từng cảnh thành một ảnh lớn."""
    wanted = {s["start_frame"] for s in scenes} | {s["end_frame"] - 1 for s in scenes}
    frames, index = {}, 0
    capture = cv2.VideoCapture(str(video))
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if index in wanted:
            top, bottom = crop_rows(frame.shape[0], crop)
            frame = frame[top:bottom]
            frames[index] = cv2.resize(frame, (cell_width, round(frame.shape[0] * cell_width / frame.shape[1])))
        index += 1
    capture.release()
    if not frames:
        return

    blank = np.zeros_like(next(iter(frames.values())))
    cells = []
    for s in scenes:
        pair = np.hstack([frames.get(s["start_frame"], blank), frames.get(s["end_frame"] - 1, blank)])
        label = np.full((24, pair.shape[1], 3), 255, np.uint8)
        text = f"#{s['id']}  {s['start']:.2f}-{s['end']:.2f}s"
        cv2.putText(label, text, (4, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
        cells.append(cv2.copyMakeBorder(np.vstack([label, pair]), 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=(0, 0, 255)))
    while len(cells) % columns:
        cells.append(np.zeros_like(cells[0]))
    rows = [np.hstack(cells[i : i + columns]) for i in range(0, len(cells), columns)]
    save_image(path, np.vstack(rows))


def process(video: Path, output_root: Path, crop=FULL_FRAME, start=0.0, end=None,
            min_score=27.0, min_ratio=2.8, min_scene_sec=0.25, force=False):
    """Trả về (kết quả, có dùng lại kết quả cũ hay không)."""
    if not video.is_file():
        raise FileNotFoundError(f"Không tìm thấy video: {video}")
    stat = video.stat()
    params = {
        "crop": list(crop),
        "start": start,
        "end": end,
        "min_score": min_score,
        "min_ratio": min_ratio,
        "min_scene_sec": min_scene_sec,
        "source_size": stat.st_size,
        "source_mtime": stat.st_mtime,
    }
    folder = output_root / video.stem
    json_path, sheet_path = folder / "scenes.json", folder / "scenes_sheet.jpg"
    if not force and json_path.is_file() and sheet_path.is_file():
        saved = load(json_path)
        if saved.get("params") == params:
            return saved, True

    result = {**detect_scenes(video, crop, start, end, min_score, min_ratio, min_scene_sec), "params": params}
    folder.mkdir(parents=True, exist_ok=True)
    save_sheet(video, result["scenes"], crop, sheet_path)
    save(json_path, result)
    return result, False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Tìm các đoạn cut trong video")
    parser.add_argument("videos", nargs="+", type=Path)
    add_folders(parser, "output")
    parser.add_argument("--crop", nargs=2, type=float, default=FULL_FRAME, metavar=("TREN", "DUOI"),
                        help="vùng hình cần phân tích theo tỉ lệ chiều cao, ví dụ 0.12 0.53")
    parser.add_argument("--start", type=float, default=0.0, help="bỏ phần trước mốc này (giây)")
    parser.add_argument("--end", type=float, default=None, help="bỏ phần sau mốc này (giây)")
    parser.add_argument("--min-score", type=float, default=27.0, help="mức khác biệt tối thiểu, càng thấp càng nhạy")
    parser.add_argument("--min-ratio", type=float, default=2.8, help="mức nổi bật so với xung quanh, càng thấp càng nhạy")
    parser.add_argument("--min-scene", type=float, default=0.25, help="độ dài cảnh ngắn nhất (giây)")
    parser.add_argument("--force", action="store_true", help="chạy lại dù đã có kết quả")
    args = parser.parse_args(argv)

    failed = False
    for video in args.videos:
        try:
            result, cached = process(video, args.output, tuple(args.crop), args.start, args.end,
                                     args.min_score, args.min_ratio, args.min_scene, args.force)
        except Exception as error:  # một video lỗi không làm dừng các video còn lại
            print(f"{video.name}: LỖI - {error}", file=sys.stderr)
            failed = True
            continue
        note = " (dùng lại kết quả cũ)" if cached else ""
        print(f"{video.name}: {result['scene_count']} cảnh, {result['cut_count']} cut{note}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
