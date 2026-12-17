# Bàn giao Video2Context (cập nhật 18/12/2026)

Dành cho phiên Claude mới. Đọc sau `CLAUDE.md`: file đó có pipeline, quy ước, thư mục và lệnh chạy; file này ghi trạng thái, lý do và những điều chưa xong.

## Bắt đầu lại trên MacBook (viết ngày 18/12/2026)
Phiên trước làm trên máy Windows. Trên Mac, chạy từ thư mục gốc project:
```
git status
git pull
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
python -m video2context -h
```
- `git status` còn thay đổi chưa commit thì hỏi người dùng trước khi `git pull`.
- Kết quả mong đợi: 78 test qua. Code mới **chưa từng chạy trên Mac**.
- `pip install` lỗi ở dòng `-e .`: chạy tạm bằng `PYTHONPATH=src python -m video2context <lệnh>`.
- Lệnh kiểu cũ (`python -m video2context.scenes`...) không còn; bảng lệnh mới ở `CLAUDE.md`.
- Mở Claude Code ngay trong thư mục project thì mới có `/gan-nhan` và `/viet-kich-ban`.
- `input/`, `output/`, `models/` không có trong git. Mac là máy đã chạy 3 video cũ, kiểm tra xem các thư mục này còn không trước khi chạy lại.

**Việc đang chờ người dùng**
1. Thông tin thật về áo giữ nhiệt: chất vải, size, màu, giá, khách mua, kết quả mặc thật, kiểm nghiệm, quay được gì. Có rồi thì viết `info.json` → `kich_ban/` → `script build`.
2. Video mới để thêm bố cục, nên khác kênh và khác kiểu mở đầu.
3. Cảnh 19 của `Vien_xa_bon_cau` (22,2-24,4 giây, xoay viên tẩy, lời "ngon, bổ, rẻ, mấy vợ thử liền nha"): giữ `product_intro` hay đổi sang `cta`. Claude nghiêng về giữ. Đây là chỗ duy nhất khác về nhãn hình khi gán lại 2 video ngày 18/12; các file `.new.json` chỉ có trên máy Windows, không cần chép sang.
4. "Cụm câu thoại": hiện mẩu máy nghe được ghép thành câu trọn ý, mỗi câu một vai trò. Người dùng chưa nói có cần thêm tầng gom nhiều câu (mở đầu / thân / chốt) không.
5. Người dùng là người bán hay affiliate, và video sản phẩm lấy từ đâu (xem mục Lấy thông tin sản phẩm).
6. Module tìm video tìm ở đâu, có định dạng đầu vào riêng không.

## Người dùng muốn gì
- Mục tiêu chung (chốt 18/12/2026): video mẫu → cut và câu thoại có nhãn → `library/` → kịch bản cho sản phẩm được chỉ định → bộ `kich_ban.json` + `HUONG_DAN.md` mang sang module tìm video.
- Dự tính làm 20-30 sản phẩm mỗi ngày, nên muốn tự động hoá dần.
- Phân tích video quảng cáo mẫu thành bố cục, gom thành thư viện (`library/`).
- Khi có sản phẩm mới: chọn 5-6 bố cục, mỗi bố cục viết một kịch bản.
- **Ưu tiên hiện tại: làm giàu thư viện.** Sắp tới đưa vào thêm 10-20 video TikTok **quay màn hình**, nhiều ngành hàng và nhiều kiểu bố cục. Video gắn giỏ hàng không mở được trên web và không có nút tải, nên đã thống nhất cứ quay màn hình. Chỉ dùng nội bộ để xây kịch bản, không đăng lại.
- Muốn được chủ động đề xuất cải tiến skill `viet-kich-ban` khi gặp dạng kịch bản hoặc cách viết mới.
- Đang học cách dùng Claude Code và git.

## Trạng thái
| Phần | Trạng thái |
|---|---|
| Tìm cảnh, lời thoại, lấy ảnh, báo cáo, bố cục mẫu | Xong, đã chạy trên 3 video |
| Skill `/gan-nhan` | Đã viết, **chưa chạy trọn trên video mới** |
| Skill `/viet-kich-ban` | Đã viết, đã chạy thử với "áo giữ nhiệt" (chưa có thông tin sản phẩm, xem mục Bản nháp), **chưa có kịch bản chính thức nào** |
| Thư viện | 3 bố cục: `daugoidau`, `Vien_xa_bon_cau`, `dao_tia_long_mui`; `performance` còn trống |
| Đóng gói cho module tìm video | Xong (`script build`), chưa thử với module thật |

Ngày 18/12/2026 chia code thành `analysis/` và `writing/`, gộp lệnh về `python -m video2context`. 78 test đều qua. Máy Mac cần chạy lại `pip install -r requirements.txt` sau khi lấy code mới.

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
- Lời thoại trong `voice_roles.json` được chép gọn theo nghĩa từ bản máy nghe, có chỗ phải đoán. Vì vậy `words` và `words_per_second` trong `library/` được đếm từ `transcript.json`, không đếm từ `text`. Tốc độ nói thật khoảng 5,1-5,4 tiếng mỗi giây.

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
1. **Việc nên làm đầu tiên:** viết phần tự gợi ý vùng cắt và mốc đầu/cuối cho video quay màn hình, thử trên 3 video đã có đáp án, rồi đưa vào `/gan-nhan`. Nên lưu các giá trị này vào `labels/<tên>/` để có trong git. (đã đề xuất vài lần, người dùng chưa trả lời; hỏi lại trước khi làm)
2. Chạy `/gan-nhan` với 2 video mới, duyệt kỹ, rồi mới làm mỗi phiên 3-5 video. Nên lấy từ nhiều kênh và nhiều kiểu mở đầu: 3 video hiện có đều của một kênh. Nguồn gợi ý thêm: mục Top Ads của TikTok Creative Center, có xếp hạng CTR.
3. Chạy `/viet-kich-ban` với một sản phẩm thật.
4. Điền `performance` khi có số liệu.

## Lấy thông tin sản phẩm (mới bàn, chưa làm)
Người dùng hỏi về tool lấy thông tin từ Shopee, TikTok. Hướng đã đề xuất, người dùng chưa chốt:
- Không cào tự động: điều khoản affiliate của Shopee Singapore cấm robot và cào dữ liệu (chưa tìm được bản Việt Nam), và không viết phần lách chặn bot.
- Chụp màn hình từng trang là quá thủ công với 20-30 sản phẩm. Nên đọc theo lô: người bán xuất Excel từ trang quản lý shop; affiliate xin bảng thông tin từ shop hoặc xin API chính thức. Cần một file thật để thiết kế.
- Nên chạy trọn quy trình với 3-5 sản phẩm trước. Chỗ nghẽn có thể là hình quay: kịch bản áo giữ nhiệt có 13/19 cảnh phải quay đúng sản phẩm.

## Đề xuất cải tiến đang để lại
Người dùng trả lời "chưa cần" ngày 17/12/2026, vì đang ưu tiên thêm video. Có thể nhắc lại sau, đừng tự làm:
- `script.py` báo lỗi khi câu quá ngắn: giữ mỗi câu trong khoảng 0,85-1,2 lần số tiếng của mẫu (hiện chỉ chặn dài hơn 1,3 lần).
- Thêm trường `variants` (size, màu, đối tượng mặc) vào thông tin sản phẩm.
- Chế độ bản nháp cho `/viet-kich-ban`: viết luôn và đánh dấu chỗ giả định.

## Bản nháp: áo giữ nhiệt
Người dùng thấy "tạm được". Bố cục `dao_tia_long_mui`, khoảng 23 giây. Chưa lưu vào `products/` vì đặc điểm áo là giả định. Cần hỏi: chất vải, size, màu, giá, người đã mặc thật, kiểm nghiệm, quay được gì.
1. Mùa lạnh có hai kiểu người: một là người mặc ba bốn lớp, tròn như cục bông mà vẫn run, hai là người mặc đúng hai lớp mà vẫn tỉnh bơ
2. Khác nhau ở cái áo giữ nhiệt này nè, mặc sát người ở trong cùng, rồi khoác áo ngoài như bình thường là xong
3. Vải mỏng, co giãn, ôm người, nên mặc trong áo sơ mi hay áo len đều gọn gàng, không bị cộm
4. Ai hay lạnh lưng lúc chạy xe sáng sớm thì thử đi
5. Áo mỏng nhẹ, gấp nhỏ xíu, đi du lịch cũng tiện
6. Đi học, đi làm, đi chơi đều mặc được
7. (bỏ câu giá vì chưa có giá)
8. Cả nhà bấm vào giỏ hàng, chọn đúng size rồi đặt nha

Ngày 18/12/2026 đã đóng gói bản nháp này (có sửa câu 5) vào `products/ao_giu_nhiet/ban_giao/dao_tia_long_mui/`, làm tay vì chưa có `info.json`. Có thông tin thật thì ghi `info.json`, `kich_ban/`, rồi `script build` sẽ ghi đè gói này.

## Git
- Remote: `git@github.com:datdt2000/Module_Video2Context.git`, nhánh `main`. Mac push qua SSH, Windows push qua HTTPS, cả hai đã chạy được.
- Code đến cuối ngày 18/12/2026 đã được push; kiểm tra bằng `git status` và `git log origin/main..main`.
- `library/` và `labels/` có chép lời thoại của video mẫu: cân nhắc nếu repo để công khai.

## Môi trường
Máy Windows (từ 18/12/2026, i5-9300H, RAM 16GB):
- Python 3.11.9 cài bằng winget.
- Bước 1-6 đã chạy với 2 video trên: số cut khớp thư viện, số tiếng lệch 1 ở vài câu do khác bản whisper, nên chưa ghi đè `library/`.
- `pywhispercpp` dùng 1.3.0 trên Windows vì bản 1.2.0 thiếu `whisper.dll`; Mac vẫn 1.2.0, nên lời thoại máy nghe có thể khác nhau chút ít.
- Đã có video và `output/` của `dao_tia_long_mui`, `Vien_xa_bon_cau`; chưa có `daugoidau`.

Máy Mac:
- `.venv` dùng Python 3.11 do `uv` cài tại `~/.local/share/uv/python/`; xoá thư mục đó thì `.venv` hỏng. Bản thân `uv` chỉ nằm trong thư mục tạm, nhưng `.venv` có sẵn `pip`.
- `.venv` có cả `opencv-python` và `opencv-python-headless` cùng phiên bản; gói headless là thừa, hiện không gây lỗi.
- Homebrew không cài được ffmpeg và whisper.cpp vì Command Line Tools quá cũ so với macOS 15.
- Cảnh báo của pydub "Couldn't find ffmpeg" khi chạy là vô hại: code tự lấy ffmpeg trong `.venv`.
