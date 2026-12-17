# Bàn giao Video2Context (cập nhật 17/12/2026)

Dành cho phiên Claude mới. Đọc sau `CLAUDE.md`: file đó có pipeline, quy ước, thư mục và lệnh chạy; file này ghi trạng thái, lý do và những điều chưa xong.

## Người dùng muốn gì
- Phân tích video quảng cáo mẫu thành bố cục, gom thành thư viện (`library/`).
- Khi có sản phẩm mới: chọn 5-6 bố cục, mỗi bố cục viết một kịch bản.
- Sắp tới đưa vào thêm 10-20 video TikTok **quay màn hình**, nhiều ngành hàng và nhiều kiểu bố cục.
- Muốn được chủ động đề xuất cải tiến skill `viet-kich-ban` khi gặp dạng kịch bản hoặc cách viết mới.
- Đang học cách dùng Claude Code và git.

## Trạng thái
| Phần | Trạng thái |
|---|---|
| Tìm cảnh, lời thoại, lấy ảnh, báo cáo, bố cục mẫu | Xong, đã chạy trên 3 video |
| Skill `/gan-nhan` | Đã viết, **chưa chạy trọn trên video mới** |
| Skill `/viet-kich-ban` | Đã viết, mới tự viết thử 1 kịch bản cho sản phẩm giả định, **chưa chạy với sản phẩm thật** |
| Thư viện | 3 bố cục: `daugoidau`, `Vien_xa_bon_cau`, `dao_tia_long_mui`; `performance` còn trống |

59 test đều qua ở lần chạy cuối.

## Những điều người dùng đã chốt
- Nhãn hình gán theo hình; riêng `cta` và `trust` theo lời thoại. 65 cảnh của 3 video không còn cảnh nào chưa chắc.
- Lời thoại gán vai trò theo câu, không theo cut. Câu không nói rõ sản phẩm là gì thì thêm vai trò phụ `curiosity`.
- Viết kịch bản bằng skill, chưa làm tool riêng gọi API.
- Cấu trúc thư mục: thứ đã duyệt thì lưu git, thứ máy tạo lại được thì để ở `output/`.

Claude tự thêm, người dùng chưa nhận xét: nhãn hình `cta` chỉ tính ở phần kết video; `trust` và `proof` cần nguồn cụ thể; các câu đánh dấu `optional`; tên bố cục, `best_for`, `needs`.

## Cách hiểu số liệu
- "Số cut" trong báo cáo và thư viện là số cảnh (`shot_count`), theo cách đếm của người dùng. `cut_count` trong `scenes.json` là số lần chuyển cảnh, ít hơn 1.
- `scenes.json`, `transcript.json`, `voice_roles.json` dùng mốc của file gốc. `structure.json`, `comparison.md` và `library/` tính từ đầu khoảng phân tích; độ lệch là `source_offset`.
- Trong `library/`, mỗi cut thuộc đúng một câu (câu chồng lên nhiều nhất). `shot_count` bằng 0 là câu ngắn, dùng chung hình với câu kề bên.
- Lời thoại trong `voice_roles.json` được chép lại theo nghĩa từ bản máy nghe, có chỗ phải đoán.

## Những điều đã rút ra
- **Vùng cắt 0.12-0.53 chỉ hợp với 3 video này**, vì chúng có khung cam đứng yên ở nửa dưới. Video TikTok khác thường chiếm cả màn hình, phải chọn vùng cắt riêng. Không cắt phần đứng yên thì sót nhiều cut.
- Đầu và cuối bản quay màn hình thường có phần thừa: đoạn phát thử, phát lặp lại, tạm dừng, Control Center. Các mốc `--start/--end` hiện được chọn bằng mắt.
- Đoạn phát lặp ở cuối từng làm whisper ghi trễ câu mời mua gần 3 giây, nên `transcribe.py` chỉ nghe trong khoảng `--start/--end` của bước 1.
- Whisper nghe "chồng em" thành "trồng anh", "em" thành "anh", và hay bịa câu "Hãy subscribe cho kênh La La School..." ở cuối; `clean_segments` lọc câu bịa.
- Không dùng `AdaptiveDetector`: sót cut khi có hai đỉnh sát nhau hoặc tay chuyển động nhanh. `find_cuts` yêu cầu điểm >= 27 và >= 2,8 lần trung vị xung quanh.
- Khung hình loé dưới 0,25 giây ở chỗ cắt được gộp vào cảnh sau, nên ảnh gán nhãn lấy ở 30%, 60%, 90% của cảnh.

## Hạn chế đã biết
- Ngưỡng tìm cut và quy tắc gán nhãn đều dựa trên chính 3 video này.
- Có thể sót 1 cut ở Vien_xa_bon_cau, khoảng giây 6 của file gốc.
- Nhãn gắn với số thứ tự cảnh. Chạy lại bước 1 với tham số khác thì nhãn có thể lệch; code chỉ phát hiện khi số cảnh thay đổi.
- Vùng cắt và mốc đầu/cuối của từng video chỉ lưu ở `output/<tên>/scenes.json` (không có trong git); của 3 video hiện có thì ghi thêm trong `CLAUDE.md`.
- Chưa hỗ trợ bố cục mẫu cho video không có lời thoại.
- `script.py` soát cấu trúc, độ dài, chép lại video mẫu và thông tin còn thiếu; không biết nội dung có đúng sự thật không.

## Hướng đi tiếp
1. Viết phần tự gợi ý vùng cắt và mốc đầu/cuối cho video quay màn hình, thử trên 3 video đã có đáp án, rồi đưa vào `/gan-nhan`. Nên lưu các giá trị này vào `labels/<tên>/` để có trong git. (đã đề xuất, người dùng chưa trả lời)
2. Chạy `/gan-nhan` với 2 video mới, duyệt kỹ, rồi mới làm mỗi phiên 3-5 video.
3. Chạy `/viet-kich-ban` với một sản phẩm thật.
4. Điền `performance` khi có số liệu.

## Git
- Remote: `git@github.com:datdt2000/Module_Video2Context.git`, nhánh `main`, push qua SSH đã chạy được.
- Trên GitHub mới có commit khung `5257fbc`. Các commit sau đó (từ `5ffdcb2`) chỉ có trên máy, chưa push; xem `git log origin/main..main`.
- `library/` và `labels/` có chép lời thoại của video mẫu: cân nhắc nếu repo để công khai.

## Môi trường
- `.venv` dùng Python 3.11 do `uv` cài tại `~/.local/share/uv/python/`; xoá thư mục đó thì `.venv` hỏng. Bản thân `uv` chỉ nằm trong thư mục tạm, nhưng `.venv` có sẵn `pip`.
- `.venv` có cả `opencv-python` và `opencv-python-headless` cùng phiên bản; gói headless là thừa, hiện không gây lỗi.
- Homebrew không cài được ffmpeg và whisper.cpp vì Command Line Tools quá cũ so với macOS 15.
- Cảnh báo của pydub "Couldn't find ffmpeg" khi chạy là vô hại: code tự lấy ffmpeg trong `.venv`.
