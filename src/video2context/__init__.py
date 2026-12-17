import sys

# Windows mặc định dùng bảng mã cp1252 khi lệnh chạy qua công cụ khác, in tiếng Việt sẽ báo lỗi
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")
