# Bàn giao Video2Context (17/12/2026)

Dành cho phiên Claude mới. Đọc sau `CLAUDE.md`: file đó có pipeline, quy ước và lệnh chạy; file này ghi trạng thái, lý do và những điều chưa xong.

## Người dùng muốn gì
- Đưa vào một hoặc nhiều video quảng cáo, nhận về bố cục: phân cảnh nào nêu vấn đề, giới thiệu sản phẩm, cách dùng, công dụng, kết quả..., mỗi phần có bao nhiêu đoạn cut.
- Kết quả mong muốn gần nhất: bảng so sánh các video với các dòng thời lượng, số cut, mở đầu, phần vấn đề, lúc sản phẩm xuất hiện, kết quả đầu tiên, cách tạo niềm tin, người thật, kết video.
- Người dùng đang học cách dùng Claude Code (CLAUDE.md, skill, agent) và git, đã nhờ hướng dẫn cả phần này.

## Trạng thái
| Bước | Trạng thái |
|---|---|
| 1. Tìm cảnh, `scenes.py` | Xong |
| 2. Lời thoại, `transcribe.py` | Xong, whisper small, khoảng 16-25 giây mỗi video |
| 3. Lấy ảnh mỗi cảnh | Chưa có module; lần trước dùng script tạm (ảnh ở 35% và 85% mỗi cảnh) |
| 4. Gán nhãn | Claude xem ảnh + lời thoại trong phiên chat rồi ghi `labels.json`; chưa tự động |
| 5. Báo cáo, `report.py` | Xong |

Lần chạy cuối: 16 test đều qua.

## Kết quả hiện có
Xem `output/comparison.md`; dữ liệu từng video ở `output/<tên>/`.

| | daugoidau | Vien_xa_bon_cau | dao_tia_long_mui |
|---|---|---|---|
| Khoảng phân tích (giây trong file gốc) | 1.27-36.63 | 0.37-25.13 | 0.1-23.43 |
| Số đoạn cut | 25 | 20 | 20 |
| Cảnh có nhãn chưa chắc (`uncertain`) | 7, 21, 24 | 16, 19 | 10, 18 |

Số liệu khớp sát với bảng mẫu người dùng đưa. Người dùng chưa phản hồi về nhãn và chưa chốt bộ nhãn. `hook` và `trust` do Claude thêm vào.

## Cách hiểu số liệu
- "Số đoạn cut" trong báo cáo là số cảnh (`shot_count`), theo cách đếm của người dùng. `cut_count` trong `scenes.json` là số lần chuyển cảnh, ít hơn 1.
- `scenes.json` và `transcript.json` dùng mốc thời gian của file gốc. `structure.json` và `comparison.md` tính từ đầu khoảng phân tích; độ lệch là `source_offset`.

## Những điều đã rút ra
- 3 video đều là bản quay màn hình TikTok, gần nửa dưới là giao diện đứng yên. Không cắt vùng hình thì sót hơn nửa số cut.
- Đầu và cuối bản quay có phần thừa: đoạn phát lặp lại, video bị tạm dừng, Control Center. Các mốc `--start/--end` được chọn bằng mắt.
- Không dùng `AdaptiveDetector`: nó sót cut khi có hai đỉnh sát nhau hoặc tay chuyển động nhanh. `find_cuts` yêu cầu điểm >= 27 và >= 2,8 lần trung vị xung quanh.
- Khung hình loé dưới 0,25 giây ngay chỗ cắt được gộp vào cảnh sau, nên ảnh đầu của vài cảnh trông khác phần còn lại.
- Whisper tự bịa câu "Hãy subscribe cho kênh La La School..." ở cuối; `clean_segments` đã lọc.

## Hạn chế đã biết
- Có thể sót 1 cut ở Vien_xa_bon_cau, khoảng giây 6 của file gốc: góc quay đổi nhưng màu gần giống nhau.
- Ngưỡng tìm cut được chỉnh trên chính 3 video này, chưa thử video khác.
- Lời thoại sai chính tả nhiều và có thể lệch khoảng nửa giây so với hình.
- `report.py` chỉ phát hiện nhãn cũ khi số cảnh thay đổi; nếu chỉ mốc thời gian đổi thì phải tự kiểm tra lại nhãn.
- `output/` không nằm trong git, nên `labels.json` chỉ có trên máy này.

## Git
- Remote: `git@github.com:datdt2000/Module_Video2Context.git`, nhánh `main`. Push qua SSH đã chạy được.
- Trên GitHub mới có commit khung `5257fbc`.
- Chưa commit: `CLAUDE.md` (đã sửa), `pyproject.toml`, `scenes.py`, `transcribe.py`, `report.py`, `tests/`, và file này. Claude đã hỏi về việc commit và push code nhưng người dùng chưa trả lời.

## Môi trường
- `.venv` dùng Python 3.11 do `uv` cài tại `~/.local/share/uv/python/`; xoá thư mục đó thì `.venv` hỏng. Bản thân `uv` chỉ nằm trong thư mục tạm, nhưng `.venv` có sẵn `pip`.
- `.venv` có cả `opencv-python` và `opencv-python-headless` cùng phiên bản; gói headless là thừa, hiện không gây lỗi.
- Homebrew không cài được ffmpeg và whisper.cpp vì Command Line Tools quá cũ so với macOS 15.
- Cảnh báo của pydub "Couldn't find ffmpeg" khi chạy là vô hại: code tự lấy ffmpeg trong `.venv`.

## Hướng đi tiếp (chưa quyết định)
- Người dùng xem lại 7 cảnh chưa chắc và chốt bộ nhãn.
- Tự động hoá bước 3 và 4 bằng Claude API. Người dùng đã được báo rằng API tính phí riêng, chưa quyết định.
- Thử thêm video mới để kiểm tra ngưỡng tìm cut.
- Tạo skill chạy toàn bộ quy trình khi đã ổn định.
