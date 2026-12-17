"""Bước 7: soát và xuất kịch bản viết từ bố cục trong library/.

Chạy: python -m video2context script product <sản phẩm>   # soát file thông tin sản phẩm
      python -m video2context script check <sản phẩm>     # soát mọi kịch bản của sản phẩm
      python -m video2context script build <sản phẩm>     # soát rồi ghi index.md và bộ bàn giao
Đầu vào: products/<sản phẩm>/info.json và products/<sản phẩm>/kich_ban/*.json. Phần viết do skill viet-kich-ban thực hiện.
Kết quả: kich_ban/index.md để đọc, ban_giao/<kịch bản>/ để mang sang module tìm video (package.py).
"""

import argparse
import re
import sys
from pathlib import Path

from video2context.common import ROLES, add_folders, load, number, table
from video2context.writing.package import build_package, line_seconds, write_package

REQUIRED = ("name", "category", "problem", "features", "usage")
PRODUCT_KEYS = (*REQUIRED, "audience", "results", "sensation", "price", "offer", "popularity", "proof",
                "experience", "footage")
# Câu có vai trò này chỉ được viết khi sản phẩm có ít nhất một trong các thông tin tương ứng
ROLE_FACTS = {
    "result": ("results",),
    "proof": ("proof",),
    "reason_to_buy": ("price", "offer", "popularity"),
    "sensation": ("sensation",),
    "skepticism": ("experience",),
}
MAX_LENGTH = 1.3  # lời thoại dài hơn câu mẫu quá mức này thì không đọc kịp
COPY_WORDS = 6
# any: dùng được video nguồn khác; own_product: phải quay đúng sản phẩm đang bán
FOOTAGE = ("any", "own_product")


def words_of(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def product_problems(product: dict) -> list[str]:
    problems = [f"thiếu thông tin bắt buộc '{k}'" for k in REQUIRED if not product.get(k)]
    return problems + [f"chưa ghi '{k}' (chưa có thì ghi null)" for k in PRODUCT_KEYS if k not in product]


def copied(text: str, example: str) -> str | None:
    """Cụm COPY_WORDS tiếng liền nhau trùng với câu của video mẫu."""
    mine, theirs = words_of(text), words_of(example)
    runs = {tuple(theirs[i : i + COPY_WORDS]) for i in range(len(theirs) - COPY_WORDS + 1)}
    for i in range(len(mine) - COPY_WORDS + 1):
        if tuple(mine[i : i + COPY_WORDS]) in runs:
            return " ".join(mine[i : i + COPY_WORDS])
    return None


def shot_problems(shot) -> list[str]:
    if not isinstance(shot, dict):
        return ["phải là một object, xem mẫu trong skill viet-kich-ban"]
    problems = [] if shot.get("description") else ["thiếu 'description'"]
    if shot.get("footage") not in FOOTAGE:
        problems.append(f"footage phải là một trong {FOOTAGE}")
    for key in ("must_show", "queries_vi", "queries_en", "avoid"):
        value = shot.get(key, [])
        if not isinstance(value, list) or (not value and key != "avoid"):
            problems.append(f"'{key}' phải là danh sách" + ("" if key == "avoid" else " không rỗng"))
    return problems


def script_problems(script: dict, layout: dict, product: dict) -> list[str]:
    beats = {b["order"]: b for b in layout["beats"]}
    lines, skipped = script.get("lines", []), script.get("skipped", [])
    used, dropped = [x.get("beat") for x in lines], [x.get("beat") for x in skipped]
    problems = [f"thiếu '{k}'" for k in ("title", "narrator") if not script.get(k)]
    in_order = [k for k in beats if k in used]
    if used != in_order or sorted([*in_order, *dropped], key=str) != sorted(beats, key=str):
        problems.append(f"mỗi câu 1-{len(beats)} của bố cục phải nằm trong lines (đúng thứ tự) hoặc skipped, một lần")
    for x in skipped:
        beat = beats.get(x.get("beat"))
        if beat and not beat["optional"]:
            problems.append(f"câu {x['beat']}: không được bỏ, đây là câu chính của bố cục")
        if not x.get("reason"):
            problems.append(f"câu {x.get('beat')}: bỏ mà chưa ghi lý do")
    for x in lines:
        beat, text = beats.get(x.get("beat")), x.get("text") or ""
        if not beat:
            continue
        where, count = f"câu {x['beat']}", len(text.split())
        if not text or re.search(r"[{}\[\]]", text):
            problems.append(f"{where}: lời thoại trống hoặc còn chỗ chưa điền")
        limit = int(beat["words"] * MAX_LENGTH) + 1
        if count > limit:
            problems.append(f"{where}: {count} tiếng, tối đa {limit}")
        if len(x.get("shots", [])) != beat["shot_count"]:
            problems.append(f"{where}: có {len(x.get('shots', []))} cảnh quay, bố cục cần {beat['shot_count']}")
        for k, shot in enumerate(x.get("shots", []), 1):
            problems += [f"{where}, cảnh {k}: {p}" for p in shot_problems(shot)]
        facts = ROLE_FACTS.get(beat["role"])
        if facts and not any(product.get(k) for k in facts):
            problems.append(f"{where}: vai trò '{ROLES[beat['role']]}' cần thông tin {' hoặc '.join(facts)}, sản phẩm chưa có")
        if beat.get("secondary_role") == "curiosity" and product.get("name", "").lower() in text.lower():
            problems.append(f"{where}: câu gây tò mò không được nói tên sản phẩm")
        if phrase := copied(text, beat["example_text"]):
            problems.append(f"{where}: chép lại video mẫu: '{phrase}'")
    for x in script.get("to_confirm", []):
        if not isinstance(x, dict) or x.get("beat") not in used or not x.get("claim"):
            problems.append("mỗi mục to_confirm cần 'beat' (số câu có trong lines) và 'claim'")
    return problems


def render(product: dict, items: list[tuple[str, dict, dict]]) -> str:
    parts = [f"# Kịch bản: {product['name']}", table(
        [["#", "Kịch bản", "Bố cục gốc", "Dài khoảng", "Số câu", "Số cut"]]
        + [[str(i), s["title"], x["name"], number(length(s, x)) + "s", str(len(s["lines"])),
            str(sum(len(line["shots"]) for line in s["lines"]))] for i, (_, s, x) in enumerate(items, 1)]
    )]
    for i, (file, script, layout) in enumerate(items, 1):
        beats, rows, clock = {b["order"]: b for b in layout["beats"]}, [], 0.0
        for line in script["lines"]:
            end = clock + line_seconds(line, layout)
            rows.append([f"{number(clock)} - {number(end)}", ROLES[beats[line["beat"]]["role"]], line["text"],
                         "<br>".join(shot["description"] for shot in line["shots"]) or "(giữ hình câu kề bên)"])
            clock = end
        parts += [f"## {i}. {script['title']}", f"Người nói: {script['narrator']}",
                  table([["Thời gian (s)", "Vai trò", "Lời thoại", "Cảnh quay"], *rows])]
        if script.get("skipped"):
            parts.append("Câu đã bỏ: " + "; ".join(
                f"{x['beat']} ({ROLES[beats[x['beat']]['role']]}): {x['reason']}" for x in script["skipped"]) + ".")
        if script.get("to_confirm"):
            parts.append("Cần bạn xác nhận: " + "; ".join(f"câu {x['beat']}: {x['claim']}" for x in script["to_confirm"]) + ".")
        parts.append(f"File: `{file}`")
    parts.append("Thời gian là ước lượng theo tốc độ nói của video mẫu.")
    return "\n\n".join(parts) + "\n"


def length(script: dict, layout: dict) -> float:
    return sum(line_seconds(line, layout) for line in script["lines"])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Soát và xuất kịch bản")
    parser.add_argument("action", choices=("product", "check", "build"))
    parser.add_argument("name", help="tên thư mục sản phẩm trong products/")
    add_folders(parser, "products", "library")
    args = parser.parse_args(argv)
    folder, items = args.products / args.name / "kich_ban", []

    try:
        product = load(args.products / args.name / "info.json")
        problems = [f"info.json: {p}" for p in product_problems(product)]
        if args.action != "product":
            paths = sorted(folder.glob("*.json"))
            if not paths:
                problems.append(f"{folder}: chưa có kịch bản nào")
            for path in paths:
                script = load(path)
                source = args.library / f"{script.get('layout_id')}.json"
                if not source.is_file():
                    problems.append(f"{path.name}: không có bố cục '{script.get('layout_id')}' trong thư viện")
                    continue
                layout = load(source)
                problems += [f"{path.name}: {p}" for p in script_problems(script, layout, product)]
                items.append((path.name, script, layout))
    except (OSError, ValueError) as error:
        problems = [str(error)]
    if problems:
        print("\n".join(f"LỖI - {p}" for p in problems), file=sys.stderr)
        return 1
    if args.action == "product":
        print(f"{args.name}/info.json: hợp lệ, chưa có: {[k for k in PRODUCT_KEYS if not product[k]] or 'không thiếu gì'}")
        return 0
    for file, script, layout in items:
        print(f"{file}: hợp lệ, {len(script['lines'])} câu, khoảng {number(length(script, layout))}s")
    if args.action == "build":
        (folder / "index.md").write_text(render(product, items), encoding="utf-8")
        print(f"Đã ghi {folder / 'index.md'}")
        for file, script, layout in items:
            stem = Path(file).stem
            target = args.products / args.name / "ban_giao" / stem
            write_package(target, build_package(f"{args.name}__{stem}", product, script, layout),
                          args.products / "_huong_dan.md")
            print(f"Đã ghi {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
