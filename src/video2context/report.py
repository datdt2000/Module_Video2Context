"""Bước 5: ghép cảnh + nhãn + lời thoại thành bố cục và bảng so sánh.

Chạy: PYTHONPATH=src python -m video2context.report daugoidau Vien_xa_bon_cau dao_tia_long_mui
Cần có output/<tên>/scenes.json, transcript.json và labels.json (nhãn từng cảnh).
Kết quả: output/<tên>/structure.json và output/comparison.md

Mọi mốc thời gian trong kết quả tính từ đầu đoạn được phân tích, không phải đầu file gốc.
"""

import argparse
import json
from pathlib import Path

LABELS = {
    "hook": "Mở đầu gây chú ý",
    "problem": "Nêu vấn đề",
    "product_intro": "Giới thiệu sản phẩm",
    "how_to_use": "Cách sử dụng",
    "benefits": "Công dụng, ưu điểm",
    "result": "Kết quả",
    "trust": "Tạo niềm tin",
    "cta": "Kêu gọi mua",
    "other": "Khác",
}


def voice_for(start: float, end: float, segments: list[dict]) -> str:
    """Lời thoại có điểm giữa nằm trong cảnh."""
    return " ".join(s["text"] for s in segments if start <= (s["start"] + s["end"]) / 2 < end)


def build_structure(scenes: dict, labels: dict, transcript: dict) -> dict:
    ids = [s["id"] for s in scenes["scenes"]]
    by_id = {item["id"]: item for item in labels["scenes"]}
    if sorted(by_id) != ids or len(labels["scenes"]) != len(ids):
        raise ValueError(f"{scenes['video']}: nhãn không khớp danh sách cảnh, cần gán nhãn lại")

    origin = scenes["scenes"][0]["start"]
    items, sections = [], []
    for s in scenes["scenes"]:
        tag = by_id[s["id"]]
        if tag["label"] not in LABELS:
            raise ValueError(f"{scenes['video']}: nhãn lạ '{tag['label']}' ở cảnh {s['id']}")
        item = {
            "id": s["id"],
            "start": round(s["start"] - origin, 2),
            "end": round(s["end"] - origin, 2),
            "label": tag["label"],
            "visual": tag["visual"],
            "voice": voice_for(s["start"], s["end"], transcript["segments"]),
            "uncertain": tag.get("uncertain", False),
        }
        items.append(item)
        if sections and sections[-1]["label"] == item["label"]:
            sections[-1]["end"] = item["end"]
            sections[-1]["shots"].append(item["id"])
        else:
            sections.append({k: item[k] for k in ("label", "start", "end")} | {"shots": [item["id"]]})
    for section in sections:
        section["shot_count"] = len(section["shots"])

    totals = {}
    for item in items:
        total = totals.setdefault(item["label"], {"shot_count": 0, "seconds": 0.0})
        total["shot_count"] += 1
        total["seconds"] = round(total["seconds"] + item["end"] - item["start"], 2)

    def first(match):
        return next((i["start"] for i in items if match(i)), None)

    return {
        "video": scenes["video"],
        "source_offset": origin,
        "duration": items[-1]["end"],
        "shot_count": len(items),
        "product_first_seen": first(lambda i: i["id"] == labels["product_first_scene"]),
        "first_result": first(lambda i: i["label"] == "result"),
        "opening_problem": next((s for s in sections if s["label"] == "problem"), None),
        "notes": labels["notes"],
        "totals": totals,
        "sections": sections,
        "scenes": items,
    }


def number(value) -> str:
    return "-" if value is None else f"{value:.1f}".replace(".", ",")


def table(rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(cell.replace("|", "/") for cell in row) + " |" for row in rows]
    return "\n".join([lines[0], "|" + "---|" * len(rows[0]), *lines[1:]])


def render(structures: list[dict]) -> str:
    def row(title, value):
        return [title, *(value(s) for s in structures)]

    def section_text(section):
        return f"{section['shot_count']} đoạn, {number(section['end'] - section['start'])}s" if section else "-"

    def total_text(label):
        def value(s):
            total = s["totals"].get(label)
            return f"{total['shot_count']} đoạn, {number(total['seconds'])}s" if total else "-"
        return value

    parts = [f"# So sánh {len(structures)} video", table([
        row("", lambda s: s["notes"]["name"]),
        row("Thời lượng", lambda s: number(s["duration"]) + "s"),
        row("Số đoạn cut", lambda s: str(s["shot_count"])),
        row("Mở đầu", lambda s: s["notes"]["opening"]),
        row("Phần vấn đề đầu video", lambda s: section_text(s["opening_problem"])),
        row("Sản phẩm xuất hiện", lambda s: "Giây " + number(s["product_first_seen"])),
        row("Kết quả đầu tiên", lambda s: "Giây " + number(s["first_result"])),
        row("Cách tạo niềm tin", lambda s: s["notes"]["trust"]),
        row("Người thật", lambda s: s["notes"]["people"]),
        row("Kết video", lambda s: s["notes"]["ending"]),
    ]), "## Tổng thời lượng theo loại phân cảnh", table(
        [row("", lambda s: s["notes"]["name"])]
        + [row(title, total_text(label)) for label, title in LABELS.items()
           if any(label in s["totals"] for s in structures)]
    )]
    for s in structures:
        parts += [f"## {s['notes']['name']}: từng đoạn cut", table(
            [["#", "Thời gian (s)", "Phân cảnh", "Hình ảnh", "Lời thoại (máy nghe)"]]
            + [[str(i["id"]), f"{number(i['start'])} - {number(i['end'])}",
                LABELS[i["label"]] + (" (?)" if i["uncertain"] else ""), i["visual"], i["voice"] or "-"]
               for i in s["scenes"]]
        )]
    parts.append("Dấu (?): cảnh có thể xếp vào hơn một loại, nên xem lại.")
    return "\n\n".join(parts) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Xuất bố cục video và bảng so sánh")
    parser.add_argument("names", nargs="+", help="tên video, không có đuôi")
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args(argv)

    structures = []
    for name in args.names:
        folder = args.output / name
        data = [json.loads((folder / f"{part}.json").read_text(encoding="utf-8"))
                for part in ("scenes", "labels", "transcript")]
        structure = build_structure(*data)
        (folder / "structure.json").write_text(json.dumps(structure, ensure_ascii=False, indent=2), encoding="utf-8")
        structures.append(structure)
    (args.output / "comparison.md").write_text(render(structures), encoding="utf-8")
    print(f"Đã ghi {args.output / 'comparison.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
