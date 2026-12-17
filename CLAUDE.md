# Video2Context

Phân tích một hoặc nhiều video (chủ yếu là quảng cáo) thành bố cục: mỗi phần là gì, bắt đầu/kết thúc lúc nào, có bao nhiêu đoạn cut. Xuất JSON.

## Pipeline (dự kiến, cập nhật khi làm xong từng bước)
1. Tìm cảnh (xong, `scenes.py`): điểm khác biệt của PySceneDetect, so với trung vị các frame xung quanh
2. Lời thoại kèm mốc thời gian (xong, `transcribe.py`): whisper.cpp qua gói `pywhispercpp`, model small; chỉ nghe trong khoảng `--start/--end` của bước 1, nên chạy bước 1 trước
3. Lấy 3 ảnh mỗi cảnh (xong, `labeling.py prepare`): OpenCV, ghi `output/<tên>/frames/`
4. Gán nhãn hình từng cảnh và vai trò từng câu thoại: skill `/gan-nhan <tên>`, ghi `labels.json` và `voice_roles.json` trong `labels/<tên>/` (đã có thì ghi `.new.json`); cần mở Claude Code, chưa có bản chạy bằng API
5. Đếm và xuất kết quả (xong, `report.py`): `output/<tên>/structure.json`; chạy với 2-5 video thì thêm `output/comparison.md`
6. Xuất bố cục mẫu (xong, `layout.py`): `library/<tên>.json` và `library/index.md`
7. Viết kịch bản cho sản phẩm mới: skill `/viet-kich-ban <sản phẩm>`, đọc `products/<tên>/info.json` và `library/`, ghi `products/<tên>/kich_ban/`; `script.py` soát và xuất `index.md`

Mục đích cuối: gom thư viện bố cục, khi có sản phẩm mới thì chọn 5-6 bố cục để viết kịch bản.

## Nhãn (bản nháp, chưa chốt)
hook, problem, product_intro, how_to_use, benefits, result, trust, cta, other

Gán theo hình, riêng `cta` và `trust` theo lời thoại. Quy tắc đầy đủ ở `.claude/skills/gan-nhan/SKILL.md`.

## Quy ước
- Gặp dạng kịch bản mới hoặc cách viết mới (từ video, từ góp ý của người dùng) thì đề xuất cải tiến skill `viet-kich-ban`; chỉ sửa khi người dùng đồng ý.
- Kịch bản không được bịa kết quả, con số, bằng chứng, trải nghiệm: chỉ lấy từ `products/`.
- Đếm cut bằng code, không để LLM đếm.
- Một phần có thể bắt đầu giữa cảnh (video quay một cú máy); không giả định ranh giới phần luôn trùng với cut.
- Thứ máy tạo lại được thì để ở `output/<tên video>/`, có rồi thì không chạy lại. Thứ người dùng đã duyệt thì để ở `labels/`, `library/`, `products/` và lưu git.
- Máy Intel i5, RAM 8GB, không GPU rời: không dùng model local nặng.
- Đường dẫn project có dấu cách và tiếng Việt: luôn đặt trong ngoặc kép, dùng `pathlib`.
- Không commit video, model hay API key (`.env`).

## Thư mục
- `src/video2context/`: code, mỗi bước một file, phần dùng chung ở `common.py`; `tests/`: pytest
- `input/`: video đầu vào; `output/`: kết quả máy tạo (cả hai không lưu git)
- `labels/<video>/`: nhãn hình và vai trò lời thoại đã duyệt
- `models/`: model whisper
- `library/`: bố cục mẫu để tái sử dụng, có lưu trong git; chỉ sửa tay trường `performance`
- `products/<sản phẩm>/`: `info.json` (mẫu: `products/_template.json`) và `kich_ban/`

## Lệnh
- Kích hoạt môi trường: `source .venv/bin/activate` (Python 3.11)
- Cài lại gói: `pip install -r requirements.txt`
- ffmpeg/ffprobe nằm trong `.venv`, không có trên PATH: lấy đường dẫn bằng `static_ffmpeg.run.get_or_fetch_platform_executables_else_raise()`
- Không cài ffmpeg/whisper bằng Homebrew: máy này phải tự biên dịch, rất lâu
- Bước 1: `PYTHONPATH=src python -m video2context.scenes input/<tên>.mp4 --crop 0.12 0.53 --start 0.1 --end 23.43`
  - `--crop`: dùng 0.12 0.53 cho video quay màn hình TikTok (bỏ giao diện tĩnh); video gốc thì bỏ tham số này
  - `--start/--end`: bỏ phần thừa của bản quay màn hình (Control Center, đoạn phát lặp lại)
  - Đang dùng: dao_tia_long_mui 0.1-23.43; Vien_xa_bon_cau 0.37-25.13; daugoidau 1.27-36.63
  - Xem `scenes_sheet.jpg` (ảnh đầu | cuối mỗi cảnh) để kiểm tra bằng mắt
- Bước 2: `PYTHONPATH=src python -m video2context.transcribe input/*.mp4`
- Bước 3: `PYTHONPATH=src python -m video2context.labeling prepare <tên>`; `check` để soát file nhãn, `compare` để so `labels.new.json` với `labels.json`
- Bước 5: `PYTHONPATH=src python -m video2context.report daugoidau Vien_xa_bon_cau dao_tia_long_mui`
- Bước 6: `PYTHONPATH=src python -m video2context.layout build <tên> [<tên> ...]`; `check` để soát `voice_roles.json`
- Bước 7: `PYTHONPATH=src python -m video2context.script product|check|build <sản phẩm>`
- Đổi tham số bước 1 làm số cảnh thay đổi thì phải gán nhãn lại
- Chạy test: `pytest` (chạy sau mỗi lần sửa code)
