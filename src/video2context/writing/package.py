"""Đóng gói một kịch bản đã soát thành bộ file mang sang module tìm video.

Kết quả: products/<sản phẩm>/ban_giao/<kịch bản>/kich_ban.json và HUONG_DAN.md (chép từ products/_huong_dan.md).
Đổi tên hoặc ý nghĩa trường trong kich_ban.json thì phải sửa _huong_dan.md và tăng SCHEMA_VERSION.
"""

import shutil
from pathlib import Path

from video2context.common import save

SCHEMA, SCHEMA_VERSION = "video2context.script_package", "1.0"
MIN_SHOT = 0.6  # giây; cảnh ngắn hơn thì khó tìm và khó nhìn kịp


def line_seconds(line: dict, layout: dict) -> float:
    return len(line["text"].split()) / layout["words_per_second"]


def split_time(total: float, weights: list[float]) -> list[float]:
    """Chia thời gian của câu cho các cảnh theo tỉ lệ của video mẫu, cảnh quá ngắn thì kéo lên MIN_SHOT."""
    if total <= MIN_SHOT * len(weights):
        return [total / len(weights)] * len(weights)
    parts = [w * total / sum(weights) for w in weights]
    lack = sum(MIN_SHOT - p for p in parts if p < MIN_SHOT)
    free = sum(p for p in parts if p >= MIN_SHOT)
    return [MIN_SHOT if p < MIN_SHOT else p - lack * p / free for p in parts]


def build_package(script_id: str, product: dict, script: dict, layout: dict) -> dict:
    beats = {b["order"]: b for b in layout["beats"]}
    claims = [{"id": f"c{i}", "beat": x["beat"], "text": x["claim"]}
              for i, x in enumerate(script.get("to_confirm", []), 1)]
    clock, lines, shots = 0.0, [], []
    for number, line in enumerate(script["lines"], 1):
        beat, length = beats[line["beat"]], line_seconds(line, layout)
        item = {
            "line_id": f"L{number:02d}",
            "layout_beat": line["beat"],
            "start": round(clock, 2),
            "end": round(clock + length, 2),
            "role": beat["role"],
            "secondary_role": beat.get("secondary_role"),
            "text": line["text"],
            "unconfirmed_claims": [c["id"] for c in claims if c["beat"] == line["beat"]],
            "shots": [],
        }
        moment = clock
        times = split_time(length, [s["seconds"] for s in beat["shots"]]) if line["shots"] else []
        for k, (shot, sample, seconds) in enumerate(zip(line["shots"], beat["shots"], times), 1):
            item["shots"].append({
                "shot_id": f"{item['line_id']}S{k:02d}",
                "start": round(moment, 2),
                "end": 0.0,
                "duration": 0.0,
                "label": sample["label"],
                "description": shot["description"],
                "footage": shot["footage"],
                "person": shot.get("person"),
                "must_show": shot["must_show"],
                "avoid": shot.get("avoid", []),
                "queries_vi": shot["queries_vi"],
                "queries_en": shot["queries_en"],
            })
            moment += seconds
        shots += item["shots"]
        lines.append(item)
        clock += length
    # Câu không có cảnh riêng dùng chung hình với câu kề bên, nên mỗi cảnh kéo dài đến khi cảnh sau bắt đầu
    if shots:
        shots[0]["start"] = 0.0
    for i, shot in enumerate(shots):
        shot["end"] = shots[i + 1]["start"] if i + 1 < len(shots) else round(clock, 2)
        shot["duration"] = round(shot["end"] - shot["start"], 2)
    return {
        "schema": SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "script_id": script_id,
        "title": script["title"],
        "status": "draft" if claims else "ready",
        "language": "vi",
        "product": product,
        "narrator": script["narrator"],
        "layout": {"id": layout["id"], "name": layout["name"]},
        "video": {"aspect_ratio": "9:16", "duration": round(clock, 2), "words_per_second": layout["words_per_second"],
                  "timing": "estimated", "line_count": len(lines), "shot_count": len(shots)},
        "unconfirmed_claims": [{"id": c["id"], "text": c["text"]} for c in claims],
        "lines": lines,
    }


def write_package(folder: Path, package: dict, guide: Path) -> None:
    save(folder / "kich_ban.json", package)
    shutil.copyfile(guide, folder / "HUONG_DAN.md")
