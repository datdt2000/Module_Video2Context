"""Bước 6: ghép nhãn hình + vai trò lời thoại thành bố cục mẫu để tái sử dụng cho sản phẩm khác.

Chạy: PYTHONPATH=src python -m video2context.layout check <tên> [--file voice_roles.new.json]
      PYTHONPATH=src python -m video2context.layout build <tên> [<tên> ...]
Cần có output/<tên>/structure.json (bước 5), transcript.json (bước 2) và labels/<tên>/voice_roles.json (skill gan-nhan).
Kết quả: library/<tên>.json và library/index.md. Trường `performance` do người dùng điền, chạy lại vẫn được giữ.
"""

import argparse
import sys
from pathlib import Path

from video2context.common import LABELS, ROLES, load, number, save, table

LAYOUT_KEYS = ("name", "summary", "product", "category", "narrator", "best_for", "needs")
NO_PERFORMANCE = {"views": None, "likes": None, "orders": None, "note": ""}


def find_problems(scenes: dict, voice: dict) -> list[str]:
    """Soát file voice_roles; mốc thời gian trong file tính theo file gốc."""
    first, last = scenes["scenes"][0]["start"], scenes["scenes"][-1]["end"]
    info, lines = voice.get("layout", {}), voice.get("utterances", [])
    problems = [f"layout thiếu '{k}'" for k in LAYOUT_KEYS if not info.get(k)]
    if not lines:
        problems.append("không có câu nào; chưa hỗ trợ bố cục cho video không lời")
    if [u.get("id") for u in lines] != list(range(1, len(lines) + 1)):
        problems.append("id câu phải là 1, 2, 3...")
    previous = first
    product = str(info.get("product") or "").lower()
    for u in lines:
        where = f"câu {u.get('id')}"
        if u.get("role") not in ROLES:
            problems.append(f"{where}: vai trò lạ '{u.get('role')}'")
        if "secondary_role" in u and (u["secondary_role"] not in ROLES or u["secondary_role"] == u.get("role")):
            problems.append(f"{where}: vai trò phụ không hợp lệ '{u['secondary_role']}'")
        problems += [f"{where}: thiếu '{k}'" for k in ("text", "cue") if not u.get(k)]
        if not isinstance(u.get("optional", False), bool):
            problems.append(f"{where}: optional phải là true hoặc false")
        if product and product in str(u.get("cue", "")).lower():
            problems.append(f"{where}: cue nhắc tên sản phẩm '{info['product']}', không dùng lại được")
        start, end = u.get("start"), u.get("end")
        if not all(isinstance(v, (int, float)) for v in (start, end)):
            problems.append(f"{where}: thiếu mốc thời gian")
            continue
        if not previous - 0.05 <= start < end <= last + 0.05:
            problems.append(f"{where}: mốc {start}-{end} chồng câu trước hoặc ra ngoài {first}-{last}")
        previous = end
    return problems


def assign_shots(shots: list[dict], lines: list[dict]) -> dict[int, list[dict]]:
    """Mỗi cut thuộc đúng một câu (câu chồng lên nhiều nhất; không có thì câu gần nhất) để tổng số cut không đổi."""
    def score(shot, line):
        return min(shot["end"], line["end"]) - max(shot["start"], line["start"])

    groups = {line["id"]: [] for line in lines}
    for shot in shots:
        groups[max(lines, key=lambda line: score(shot, line))["id"]].append(shot)
    return groups


def spoken_words(line: dict, segments: list[dict]) -> int:
    """Số tiếng thật sự được nói trong câu, đếm từ bản máy nghe vì `text` đã được chép gọn lại.

    Mẩu lời thoại vắt qua hai câu thì chia số tiếng theo phần thời gian chồng lên.
    """
    total = 0.0
    for s in segments:
        overlap = min(s["end"], line["end"]) - max(s["start"], line["start"])
        if overlap > 0:
            total += len(s["text"].split()) * overlap / (s["end"] - s["start"])
    return max(1, round(total))


def build_layout(structure: dict, voice: dict, segments: list[dict], performance: dict | None = None) -> dict:
    origin, duration, info = structure["source_offset"], structure["duration"], voice["layout"]
    lines = [{**u, "start": max(0.0, u["start"] - origin), "end": min(duration, u["end"] - origin)}
             for u in voice["utterances"]]
    counts = {u["id"]: spoken_words(u, segments) for u in voice["utterances"]}
    groups = assign_shots(structure["scenes"], lines)
    beats = []
    for u in lines:
        seconds = u["end"] - u["start"]
        beat = {"order": u["id"], "role": u["role"]}
        if "secondary_role" in u:
            beat["secondary_role"] = u["secondary_role"]
        beat |= {
            "cue": u["cue"],
            "optional": u.get("optional", False),  # true: bỏ được khi sản phẩm thiếu thông tin cho câu này
            "start_percent": round(u["start"] / duration * 100, 1),
            "percent": round(seconds / duration * 100, 1),
            "seconds": round(seconds, 1),
            "words": counts[u["id"]],
            "shot_count": len(groups[u["id"]]),  # 0: câu ngắn, nói tiếp trên hình của câu kề bên
            "shots": [{"label": s["label"], "seconds": round(s["end"] - s["start"], 1), "example": s["visual"]}
                      for s in groups[u["id"]]],
            "example_text": u["text"],
        }
        if u.get("uncertain"):
            beat["uncertain"] = True
        beats.append(beat)
    return {
        "id": Path(structure["video"]).stem,
        "name": info["name"],
        "summary": info["summary"],
        "narrator": info["narrator"],
        "best_for": info["best_for"],
        "needs": info["needs"],
        "opening_role": beats[0]["role"],
        "duration": round(duration, 1),
        "shot_count": structure["shot_count"],
        "words_per_second": round(sum(counts.values()) / sum(u["end"] - u["start"] for u in lines), 1),
        "beats": beats,
        "source": {"video": structure["video"], "product": info["product"], "category": info["category"]},
        "performance": performance or dict(NO_PERFORMANCE),
    }


def role_text(beat: dict) -> str:
    extra = f" + {ROLES[beat['secondary_role']].lower()}" if "secondary_role" in beat else ""
    return ROLES[beat["role"]] + extra + (" (?)" if beat.get("uncertain") else "")


def shot_text(beat: dict) -> str:
    """Gộp các cut liền nhau cùng nhãn: 'Cách sử dụng x3'.

    `cta` và `trust` được gán theo lời thoại, không cho biết cần quay gì, nên kèm mô tả hình của video mẫu.
    """
    runs, examples = [], []
    for shot in beat["shots"]:
        if runs and runs[-1][0] == shot["label"]:
            runs[-1][1] += 1
        else:
            runs.append([shot["label"], 1])
            examples.append(f" ({shot['example']})" if shot["label"] in ("cta", "trust") else "")
    return " → ".join(LABELS[label] + (f" x{n}" if n > 1 else "") + example
                      for (label, n), example in zip(runs, examples)) or "(chung cut với câu kề bên)"


def novelties(layout: dict, others: list[dict]) -> list[str]:
    """Điểm mới so với thư viện, để đề xuất cải tiến skill viet-kich-ban."""
    def pairs(x):
        return {(b["role"], b.get("secondary_role")) for b in x["beats"]}

    found = []
    if layout["opening_role"] not in {x["opening_role"] for x in others}:
        found.append(f"mở đầu bằng '{ROLES[layout['opening_role']]}'")
    known = set().union(*(pairs(x) for x in others))
    for role, extra in sorted(pairs(layout) - known, key=str):
        found.append(f"vai trò '{ROLES[role]}'" + (f" kèm '{ROLES[extra]}'" if extra else ""))
    if any(b["role"] == "other" for b in layout["beats"]):
        found.append("có câu 'Khác', cân nhắc thêm vai trò")
    return found


def render_index(layouts: list[dict]) -> str:
    parts = ["# Thư viện bố cục video", table(
        [["Bố cục", "Mở đầu bằng", "Thời lượng", "Số câu", "Số cut", "Hợp với", "Cần có", "Lấy từ"]]
        + [[f"{x['name']} (`{x['id']}`)", role_text(x["beats"][0]), f"{number(x['duration'])}s", str(len(x["beats"])),
            str(x["shot_count"]), x["best_for"], "; ".join(x["needs"]), x["source"]["product"]] for x in layouts]
    )]
    for x in layouts:
        parts += [f"## {x['name']}", x["summary"], f"Người nói: {x['narrator']}",
                  f"Tốc độ nói: khoảng {number(x['words_per_second'])} tiếng mỗi giây.", table(
            [["Câu", "% video", "Số tiếng", "Vai trò lời thoại", "Cách nói", "Số cut", "Hình cần quay"]]
            + [[str(b["order"]) + (" (bỏ được)" if b["optional"] else ""), number(b["percent"]), str(b["words"]), role_text(b), b["cue"],
                str(b["shot_count"]), shot_text(b)] for b in x["beats"]]
        )]
    parts.append("File này do `video2context.layout` tạo từ các file JSON cùng thư mục, đừng sửa tay. "
                 "Số liệu hiệu quả điền vào trường `performance` trong file JSON.")
    return "\n\n".join(parts) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Soát vai trò lời thoại và xuất bố cục mẫu")
    parser.add_argument("action", choices=("check", "build"))
    parser.add_argument("names", nargs="+", help="tên video, không có đuôi")
    parser.add_argument("--file", default="voice_roles.json", help="file cần soát (check)")
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--labels", type=Path, default=Path("labels"))
    parser.add_argument("--library", type=Path, default=Path("library"))
    args = parser.parse_args(argv)
    source = args.file if args.action == "check" else "voice_roles.json"

    failed, ready = False, []
    for name in args.names:
        folder = args.output / name
        try:
            voice, scenes = load(args.labels / name / source), load(folder / "scenes.json")
            problems = find_problems(scenes, voice)
            building = args.action == "build" and not problems
            structure = load(folder / "structure.json") if building else None
            segments = load(folder / "transcript.json")["segments"] if building else []
            if structure and structure["shot_count"] != len(scenes["scenes"]):
                problems = ["structure.json đã cũ, chạy lại bước 5"]
        except (OSError, ValueError) as error:
            problems = [str(error)]
        if problems:
            print("\n".join(f"{name}/{source}: LỖI - {p}" for p in problems), file=sys.stderr)
            failed = True
        elif args.action == "check":
            unsure = [u["id"] for u in voice["utterances"] if u.get("uncertain")]
            print(f"{name}/{source}: hợp lệ, {len(voice['utterances'])} câu, chưa chắc: {unsure or 'không có'}")
        else:
            ready.append((name, structure, voice, segments))
    if args.action == "check" or not ready:
        return int(failed)

    for name, structure, voice, segments in ready:
        path = args.library / f"{name}.json"
        is_new = not path.is_file()
        kept = None if is_new else load(path).get("performance")
        layout = build_layout(structure, voice, segments, kept)
        save(path, layout)
        print(f"Đã ghi {path}: {len(layout['beats'])} câu, {layout['shot_count']} cut")
        if is_new:
            others = [load(p) for p in sorted(args.library.glob("*.json")) if p != path]
            for item in novelties(layout, others) if others else []:
                print(f"  Điểm mới: {item}")
    layouts = [load(p) for p in sorted(args.library.glob("*.json"))]
    (args.library / "index.md").write_text(render_index(layouts), encoding="utf-8")
    print(f"Đã ghi {args.library / 'index.md'}: {len(layouts)} bố cục")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
