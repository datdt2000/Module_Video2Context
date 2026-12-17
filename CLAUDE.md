# Video2Context

Phân tích một hoặc nhiều video (chủ yếu là quảng cáo) thành bố cục: mỗi phần là gì, bắt đầu/kết thúc lúc nào, có bao nhiêu đoạn cut. Xuất JSON.

## Pipeline (dự kiến, cập nhật khi làm xong từng bước)
1. Tìm cảnh: PySceneDetect + ffmpeg
2. Lời thoại kèm mốc thời gian: whisper.cpp qua gói `pywhispercpp`, model small
3. Lấy 1-3 ảnh mỗi cảnh: ffmpeg
4. Gán nhãn phần: Claude đọc lời thoại + ảnh
5. Đếm cut và xuất JSON: Python

## Nhãn (bản nháp, chưa chốt)
problem, product_intro, benefits, how_to_use, result, cta, other

## Quy ước
- Đếm cut bằng code, không để LLM đếm.
- Một phần có thể bắt đầu giữa cảnh (video quay một cú máy); không giả định ranh giới phần luôn trùng với cut.
- Lưu kết quả từng bước vào `output/<tên video>/`, có rồi thì không chạy lại.
- Máy Intel i5, RAM 8GB, không GPU rời: không dùng model local nặng.
- Đường dẫn project có dấu cách và tiếng Việt: luôn đặt trong ngoặc kép, dùng `pathlib`.
- Không commit video, model hay API key (`.env`).

## Thư mục
- `src/video2context/`: code; `tests/`: pytest
- `input/`: video đầu vào; `output/`: kết quả; `labels/`: đáp án gán tay
- `models/`: model whisper

## Lệnh
- Kích hoạt môi trường: `source .venv/bin/activate` (Python 3.11)
- Cài lại gói: `pip install -r requirements.txt`
- ffmpeg/ffprobe nằm trong `.venv`, không có trên PATH: lấy đường dẫn bằng `static_ffmpeg.run.get_or_fetch_platform_executables_else_raise()`
- Không cài ffmpeg/whisper bằng Homebrew: máy này phải tự biên dịch, rất lâu
- Chạy test: `pytest` (chạy sau mỗi lần sửa code)
