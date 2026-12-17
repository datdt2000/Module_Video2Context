"""Bước 2: lấy lời thoại kèm mốc thời gian bằng whisper.cpp.

Chạy: PYTHONPATH=src python -m video2context.transcribe input/*.mp4
Kết quả: output/<tên video>/transcript.json
Nếu đã chạy bước 1 thì chỉ nghe trong khoảng --start/--end của bước đó, vì đoạn phát lặp lại ở cuối
bản quay màn hình làm whisper ghi lệch mốc. Mốc thời gian trong kết quả vẫn tính theo file gốc.
"""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path


# Câu whisper hay tự bịa khi gặp khoảng lặng hoặc nhạc nền
HALLUCINATIONS = ("hãy subscribe cho kênh", "để không bỏ lỡ những video")


def clean_segments(segments: list[dict]) -> list[dict]:
    """Bỏ đoạn rỗng, và bỏ mọi thứ từ câu bịa đầu tiên trở đi (câu bịa luôn nằm ở cuối, có thể bị chia nhỏ)."""
    kept = []
    for segment in segments:
        if any(h in segment["text"].lower() for h in HALLUCINATIONS):
            break
        if segment["text"]:
            kept.append(segment)
    return kept


def saved_range(folder: Path) -> list:
    """Khoảng [start, end] đã dùng ở bước 1; chưa có thì lấy cả video."""
    path = folder / "scenes.json"
    params = json.loads(path.read_text(encoding="utf-8")).get("params", {}) if path.is_file() else {}
    return [params.get("start", 0.0), params.get("end")]


def to_source_time(segments: list[dict], start: float, end: float | None) -> list[dict]:
    """Đổi mốc tính từ đầu đoạn cắt sang mốc của file gốc, không vượt quá `end`."""
    limit = float("inf") if end is None else end
    return [{**s, "start": round(min(s["start"] + start, limit), 2), "end": round(min(s["end"] + start, limit), 2)}
            for s in segments]


def extract_audio(video: Path, wav: Path, start=0.0, end=None) -> None:
    """Xuất âm thanh 16kHz mono trong khoảng [start, end), định dạng whisper.cpp yêu cầu."""
    from static_ffmpeg import run

    ffmpeg, _ = run.get_or_fetch_platform_executables_else_raise()
    cut = ["-ss", str(start)] + ([] if end is None else ["-to", str(end)])
    command = [ffmpeg, "-y", "-loglevel", "error", *cut, "-i", str(video),
               "-vn", "-ac", "1", "-ar", "16000", str(wav)]
    subprocess.run(command, check=True)


def transcribe(video: Path, model, language="vi", start=0.0, end=None) -> list[dict]:
    with tempfile.TemporaryDirectory() as folder:
        wav = Path(folder) / "audio.wav"
        extract_audio(video, wav, start, end)
        segments = model.transcribe(
            str(wav), language=language, token_timestamps=True, max_len=40, split_on_word=True
        )
    # whisper.cpp trả mốc thời gian theo đơn vị 10ms
    segments = [{"start": s.t0 / 100, "end": s.t1 / 100, "text": s.text.strip()} for s in segments]
    return clean_segments(to_source_time(segments, start, end))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Lấy lời thoại của video")
    parser.add_argument("videos", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--model", default="small")
    parser.add_argument("--language", default="vi")
    parser.add_argument("--force", action="store_true", help="chạy lại dù đã có kết quả")
    args = parser.parse_args(argv)

    model = None
    for video in args.videos:
        path = args.output / video.stem / "transcript.json"
        span = saved_range(path.parent)
        if path.is_file() and not args.force:
            if json.loads(path.read_text(encoding="utf-8")).get("range", [0.0, None]) == span:
                print(f"{video.name}: dùng lại kết quả cũ")
            else:
                print(f"{video.name}: khoảng --start/--end đã đổi, thêm --force để nghe lại (sẽ ghi đè bản cũ)")
            continue
        if model is None:
            from pywhispercpp.model import Model

            Path("models").mkdir(exist_ok=True)
            model = Model(args.model, models_dir="models", print_progress=False, print_realtime=False)
        segments = transcribe(video, model, args.language, *span)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {"video": video.name, "model": args.model, "language": args.language, "range": span, "segments": segments}
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{video.name}: {len(segments)} đoạn lời thoại")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
