"""Bước 3 và phần kiểm tra của bước 4: chuẩn bị ảnh + lời thoại để gán nhãn, rồi soát file nhãn.

Chạy: PYTHONPATH=src python -m video2context.labeling prepare <tên>
      PYTHONPATH=src python -m video2context.labeling check <tên> [--file labels.new.json]
      PYTHONPATH=src python -m video2context.labeling compare <tên>
`prepare` ghi output/<tên>/frames/page_XX.jpg và in lời thoại từng cảnh. Mốc thời gian theo file gốc.
File nhãn nằm ở labels/<tên>/.
Việc gán nhãn do skill .claude/skills/gan-nhan thực hiện.
"""

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

from video2context.common import LABELS, load
from video2context.scenes import FULL_FRAME, crop_rows

# Bỏ đầu cảnh vì khung hình loé ở chỗ cắt được gộp vào cảnh sau
POSITIONS = (0.3, 0.6, 0.9)
NOTE_KEYS = ("name", "opening", "trust", "people", "ending")


def pick_frames(scene: dict) -> list[int]:
    """Ba frame đại diện, luôn nằm trong cảnh (cảnh quá ngắn thì frame bị lặp)."""
    first, length = scene["start_frame"], scene["end_frame"] - scene["start_frame"]
    return [first + int((length - 1) * p) for p in POSITIONS]


def read_frames(video: Path, wanted: set[int], crop, width: int) -> dict[int, np.ndarray]:
    capture = cv2.VideoCapture(str(video))
    frames, index, last = {}, 0, max(wanted)
    while index <= last:
        ok, frame = capture.read()
        if not ok:
            break
        if index in wanted:
            top, bottom = crop_rows(frame.shape[0], crop)
            frame = frame[top:bottom]
            frames[index] = cv2.resize(frame, (width, round(frame.shape[0] * width / frame.shape[1])))
        index += 1
    capture.release()
    if missing := wanted - frames.keys():
        raise ValueError(f"{video.name}: không đọc được frame {sorted(missing)}")
    return frames


def save_pages(video: Path, scenes: dict, folder: Path, width=250, columns=2, max_height=1500) -> list[Path]:
    """Mỗi ô là một cảnh gồm 3 ảnh theo thứ tự thời gian, có ghi số cảnh."""
    crop = scenes.get("params", {}).get("crop", FULL_FRAME)
    picks = {s["id"]: pick_frames(s) for s in scenes["scenes"]}
    frames = read_frames(video, {f for ids in picks.values() for f in ids}, crop, width)
    cells = []
    for s in scenes["scenes"]:
        strip = np.hstack([frames[f] for f in picks[s["id"]]])
        title = np.full((30, strip.shape[1], 3), 255, np.uint8)
        text = f"#{s['id']}  {s['start']:.2f}-{s['end']:.2f}s"
        cv2.putText(title, text, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
        cells.append(cv2.copyMakeBorder(np.vstack([title, strip]), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(0, 0, 255)))

    per_page = columns * max(1, max_height // cells[0].shape[0])
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for start in range(0, len(cells), per_page):
        page = cells[start : start + per_page]
        while len(page) % columns:
            page.append(np.zeros_like(cells[0]))
        rows = [np.hstack(page[i : i + columns]) for i in range(0, len(page), columns)]
        path = folder / f"page_{len(paths) + 1:02d}.jpg"
        if not cv2.imwrite(str(path), np.vstack(rows)):
            raise OSError(f"Không ghi được ảnh: {path}")
        paths.append(path)
    return paths


def spoken_during(scene: dict, segments: list[dict]) -> list[dict]:
    """Mọi câu có phần chồng lên cảnh, kể cả câu vắt qua hai cảnh."""
    return [s for s in segments if s["start"] < scene["end"] and s["end"] > scene["start"]]


def find_problems(scenes: dict, labels: dict) -> list[str]:
    ids = [s["id"] for s in scenes["scenes"]]
    tags = labels.get("scenes", [])
    problems = []
    if [t.get("id") for t in tags] != ids:
        problems.append(f"danh sách cảnh phải đúng thứ tự 1-{len(ids)}, mỗi cảnh một lần")
    for t in tags:
        if t.get("label") not in LABELS:
            problems.append(f"cảnh {t.get('id')}: nhãn lạ '{t.get('label')}'")
        if not t.get("visual"):
            problems.append(f"cảnh {t.get('id')}: thiếu mô tả hình (visual)")
    if labels.get("product_first_scene") not in [*ids, None] or "product_first_scene" not in labels:
        problems.append("product_first_scene phải là số cảnh có thật, hoặc null nếu không thấy sản phẩm")
    problems += [f"notes thiếu '{k}'" for k in NOTE_KEYS if not labels.get("notes", {}).get(k)]
    return problems


def differences(old: dict, new: dict) -> list[tuple[int, str, str]]:
    before = {t["id"]: t["label"] for t in old["scenes"]}
    return [(t["id"], before.get(t["id"], "-"), t["label"]) for t in new["scenes"] if before.get(t["id"]) != t["label"]]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Chuẩn bị và kiểm tra nhãn từng cảnh")
    parser.add_argument("action", choices=("prepare", "check", "compare"))
    parser.add_argument("name", help="tên video, không có đuôi")
    parser.add_argument("--file", default="labels.json", help="file nhãn cần kiểm tra (check)")
    parser.add_argument("--input", type=Path, default=Path("input"))
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--labels", type=Path, default=Path("labels"))
    args = parser.parse_args(argv)
    folder, label_folder = args.output / args.name, args.labels / args.name

    try:
        scenes = load(folder / "scenes.json")
        if args.action == "prepare":
            segments = load(folder / "transcript.json")["segments"]
            for path in save_pages(args.input / scenes["video"], scenes, folder / "frames"):
                print(f"Ảnh: {path}")
            for s in scenes["scenes"]:
                said = " | ".join(f"[{x['start']:.2f}-{x['end']:.2f}] {x['text']}" for x in spoken_during(s, segments))
                print(f"#{s['id']} {s['start']:.2f}-{s['end']:.2f}s: {said or '(không có lời)'}")
            for title, stem in (("nhãn hình", "labels"), ("vai trò lời thoại", "voice_roles")):
                exists = (label_folder / f"{stem}.json").is_file()
                print(f"Ghi {title} vào: {label_folder / (stem + ('.new.json' if exists else '.json'))}")
            return 0
        new_file = args.file if args.action == "check" else "labels.new.json"
        labels = load(label_folder / new_file)
        if problems := find_problems(scenes, labels):
            print("\n".join(f"{new_file}: LỖI - {p}" for p in problems), file=sys.stderr)
            return 1
        if args.action == "check":
            unsure = [t["id"] for t in labels["scenes"] if t.get("uncertain")]
            print(f"{new_file}: hợp lệ, {len(labels['scenes'])} cảnh, chưa chắc: {unsure or 'không có'}")
            return 0
        changed = differences(load(label_folder / "labels.json"), labels)
        print(f"Trùng {len(labels['scenes']) - len(changed)}/{len(labels['scenes'])} cảnh")
        for scene_id, old, new in changed:
            print(f"cảnh {scene_id}: {old} -> {new}")
        return 0
    except (OSError, ValueError) as error:
        print(f"LỖI - {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
