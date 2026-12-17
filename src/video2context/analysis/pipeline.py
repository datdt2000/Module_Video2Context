"""Gộp các bước máy làm ở hai phía của bước gán nhãn (skill gan-nhan).

python -m video2context analyze input/<tên>.mp4 [--crop 0.12 0.53 --start 0.1 --end 23.43]
python -m video2context publish <tên> [<tên> ...]
"""

import argparse
from pathlib import Path

from video2context.analysis import labeling, layout, report, scenes, transcribe
from video2context.common import add_folders


def analyze(argv=None) -> int:
    """Bước 1-3. Đã có scenes.json mà không đưa tham số cắt thì dùng lại, để không làm lệch nhãn đã duyệt."""
    parser = argparse.ArgumentParser(description="Tìm cảnh, nghe lời thoại, lấy ảnh để gán nhãn cho một video")
    parser.add_argument("video", type=Path)
    parser.add_argument("--crop", nargs=2, metavar=("TREN", "DUOI"))
    parser.add_argument("--start")
    parser.add_argument("--end")
    add_folders(parser, "output", "labels")
    args = parser.parse_args(argv)
    video, output = str(args.video), ["--output", str(args.output)]

    options = ["--crop", *args.crop] if args.crop else []
    for name in ("start", "end"):
        if (value := getattr(args, name)) is not None:
            options += [f"--{name}", value]
    if options or not (args.output / args.video.stem / "scenes.json").is_file():
        if code := scenes.main([video, *options, *output]):
            return code
    return transcribe.main([video, *output]) or labeling.main(
        ["prepare", args.video.stem, "--input", str(args.video.parent), "--labels", str(args.labels), *output])


def publish(argv=None) -> int:
    """Soát cả hai file nhãn của mọi video trước, có lỗi thì không ghi gì; sau đó chạy bước 5-6."""
    parser = argparse.ArgumentParser(description="Soát nhãn đã duyệt rồi ghi bố cục vào library/")
    parser.add_argument("names", nargs="+", help="tên video, không có đuôi")
    add_folders(parser, "output", "labels", "library")
    args = parser.parse_args(argv)
    folders = ["--output", str(args.output), "--labels", str(args.labels)]

    bad = [labeling.main(["check", name, *folders]) for name in args.names]
    if any(bad) or layout.main(["check", *args.names, *folders]):
        return 1
    return (report.main([*args.names, *folders])
            or layout.main(["build", *args.names, *folders, "--library", str(args.library)]))
