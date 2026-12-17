# Video2Context

Phân tích một hoặc nhiều video (chủ yếu là quảng cáo) thành bố cục: mỗi phần là gì, bắt đầu/kết thúc lúc nào, có bao nhiêu đoạn cut. Xuất JSON.

## Kiến trúc
Hai luồng, nối với nhau bằng `library/`. Máy lo phần tách, đếm, soát; Claude lo phần hiểu nội dung qua skill; người dùng duyệt.

**Luồng 1, `analysis/`: video → thư viện bố cục**
1. `scenes.py`: tìm cảnh, bằng điểm khác biệt của PySceneDetect so với trung vị các frame xung quanh → `output/<tên>/scenes.json`
2. `transcribe.py`: lời thoại kèm mốc thời gian, whisper.cpp qua gói `pywhispercpp`, model small; chỉ nghe trong khoảng `--start/--end` của bước 1, nên chạy bước 1 trước → `transcript.json`
3. `labeling.py prepare`: 3 ảnh mỗi cảnh → `frames/`
4. Skill `/gan-nhan <tên>`: nhãn hình từng cảnh, ghép mẩu lời thoại thành câu và gán vai trò → `labels/<tên>/labels.json`, `voice_roles.json` (đã có thì ghi `.new.json`); cần mở Claude Code, chưa có bản chạy bằng API
5. `report.py`: đếm → `output/<tên>/structure.json`; 2-5 video thì thêm `output/comparison.md`
6. `layout.py`: ghép nhãn với số liệu → `library/<tên>.json`, `library/index.md`

**Luồng 2, `writing/`: thư viện + sản phẩm → bộ bàn giao**

7. Skill `/viet-kich-ban <sản phẩm>`: đọc `products/<sản phẩm>/info.json` và `library/` → `kich_ban/<bố cục>.json`
8. `script.py` soát kịch bản, `package.py` đóng gói → `kich_ban/index.md` để đọc, `ban_giao/<kịch bản>/` (`kich_ban.json` + `HUONG_DAN.md`) để mang sang module tìm video

Khuôn chung của mỗi bước, giữ khi thêm code mới:
- Mỗi bước một file: hàm tính toán không đụng tới file, `find_problems`/`*_problems` trả về danh sách lỗi, `main(argv)` lo đọc, ghi, in và trả mã lỗi.
- Bước sau chỉ đọc file bước trước ghi ra. `writing/` không dùng code của `analysis/`, chỉ đọc `library/`.
- Nhãn, vai trò, đọc/ghi JSON, tham số thư mục: lấy từ `common.py`. Lệnh mới thì khai báo trong `__main__.py`.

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
- `src/video2context/`: code, chia `analysis/` và `writing/`, phần dùng chung ở `common.py`; `tests/`: pytest
- `input/`: video đầu vào; `output/`: kết quả máy tạo (cả hai không lưu git)
- `labels/<video>/`: nhãn hình và vai trò lời thoại đã duyệt
- `models/`: model whisper
- `library/`: bố cục mẫu để tái sử dụng, có lưu trong git; chỉ sửa tay trường `performance`
- `products/<sản phẩm>/`: `info.json` (mẫu: `products/_template.json`), `kich_ban/` và `ban_giao/` (do lệnh `script build` ghi, đừng sửa tay)
- `products/_huong_dan.md`: bản gốc của `HUONG_DAN.md`; đổi trường trong `package.py` thì sửa file này và tăng `SCHEMA_VERSION`

## Lệnh
Chạy từ thư mục gốc project.
- Kích hoạt môi trường (Python 3.11): Mac `source .venv/bin/activate`; Windows Git Bash `source .venv/Scripts/activate`; Windows PowerShell thì không kích hoạt (máy chặn `Activate.ps1`), dùng `.venv\Scripts\python` thay cho `python`
- Cài gói: `pip install -r requirements.txt` (cài luôn project, không cần `PYTHONPATH`)
- Trước khi gán nhãn: `python -m video2context analyze input/<tên>.mp4 --crop 0.12 0.53 --start 0.1 --end 23.43` (bước 1-3). Đã có `scenes.json` mà không đưa tham số thì dùng lại bản cũ
  - `--crop`: dùng 0.12 0.53 cho video quay màn hình TikTok có khung cam đứng yên ở nửa dưới; video khác chọn vùng riêng; video gốc thì bỏ tham số này
  - `--start/--end`: bỏ phần thừa của bản quay màn hình (Control Center, đoạn phát lặp lại)
  - Đang dùng: dao_tia_long_mui 0.1-23.43; Vien_xa_bon_cau 0.37-25.13; daugoidau 1.27-36.63
  - Xem `scenes_sheet.jpg` (ảnh đầu | cuối mỗi cảnh) để kiểm tra bằng mắt
  - Đổi tham số làm số cảnh thay đổi thì phải gán nhãn lại
- Sau khi duyệt nhãn: `python -m video2context publish <tên> [<tên> ...]` (soát nhãn, bước 5-6)
- Viết kịch bản: `python -m video2context script product|check|build <sản phẩm>`
- Chạy riêng một bước: `scenes`, `transcribe`, `labeling prepare|check|compare`, `report`, `layout check|build`; thêm `-h` để xem tham số
- Chạy test: `python -m pytest` (chạy sau mỗi lần sửa code)
- Ghi ảnh bằng `save_image` trong `scenes.py`, không dùng `cv2.imwrite` (lỗi với đường dẫn có dấu trên Windows)
- ffmpeg/ffprobe nằm trong `.venv`, không có trên PATH: lấy đường dẫn bằng `static_ffmpeg.run.get_or_fetch_platform_executables_else_raise()`
- Không cài ffmpeg/whisper bằng Homebrew: máy Mac phải tự biên dịch, rất lâu
