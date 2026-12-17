"""Cửa vào duy nhất: python -m video2context <lệnh> ..."""

import sys
from importlib import import_module

COMMANDS = {
    "analyze": ("analysis.pipeline", "analyze", "Luồng 1, trước khi gán nhãn: tìm cảnh, nghe lời thoại, lấy ảnh"),
    "publish": ("analysis.pipeline", "publish", "Luồng 1, sau khi duyệt nhãn: soát, đếm, ghi library/"),
    "scenes": ("analysis.scenes", "main", "Bước 1: tìm cảnh"),
    "transcribe": ("analysis.transcribe", "main", "Bước 2: lời thoại"),
    "labeling": ("analysis.labeling", "main", "Bước 3-4: lấy ảnh, soát và so nhãn hình"),
    "report": ("analysis.report", "main", "Bước 5: đếm và so sánh video"),
    "layout": ("analysis.layout", "main", "Bước 6: soát vai trò lời thoại, ghi library/"),
    "script": ("writing.script", "main", "Luồng 2: soát thông tin sản phẩm, kịch bản và xuất bộ bàn giao"),
}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in COMMANDS:
        print("Cách dùng: python -m video2context <lệnh> [-h]\n")
        print("\n".join(f"  {name:<11}{text}" for name, (_, _, text) in COMMANDS.items()))
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    module, function, _ = COMMANDS[argv[0]]
    sys.argv[0] = f"video2context {argv[0]}"  # tên hiện trong phần trợ giúp
    return getattr(import_module(f"video2context.{module}"), function)(argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
