"""Tên nhãn, thư mục và hàm nhỏ dùng chung cho các bước."""

import json
from pathlib import Path

# Nhãn hình của từng cảnh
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

# Vai trò của từng câu thoại
ROLES = {
    "curiosity": "Gây tò mò",
    "problem": "Nêu vấn đề",
    "product_intro": "Giới thiệu sản phẩm",
    "result": "Khẳng định kết quả",
    "skepticism": "Từng hoài nghi",
    "reason_to_buy": "Lý do chọn mua",
    "proof": "Đưa bằng chứng",
    "benefits": "Nêu công dụng, đặc điểm",
    "how_to_use": "Hướng dẫn cách dùng",
    "sensation": "Cảm nhận khi dùng",
    "warning": "Cảnh báo",
    "cta": "Kêu gọi mua",
    "other": "Khác",
}


FOLDERS = ("input", "output", "labels", "library", "products")


def add_folders(parser, *names: str) -> None:
    """Thêm --input, --output... với tên thư mục mặc định của project."""
    for name in names:
        if name not in FOLDERS:
            raise ValueError(f"Thư mục lạ: {name}")
        parser.add_argument(f"--{name}", type=Path, default=Path(name))


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def number(value) -> str:
    return "-" if value is None else f"{value:.1f}".replace(".", ",")


def table(rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(cell.replace("|", "/") for cell in row) + " |" for row in rows]
    return "\n".join([lines[0], "|" + "---|" * len(rows[0]), *lines[1:]])
