---
name: viet-kich-ban
description: Viết kịch bản video quảng cáo cho một sản phẩm mới dựa trên các bố cục trong library/. Dùng khi người dùng muốn kịch bản, lời thoại, ý tưởng quay cho sản phẩm; muốn góp ý, sửa kịch bản đã viết; hoặc muốn thêm cách viết mới, dạng kịch bản mới.
argument-hint: <tên sản phẩm> [số kịch bản]
---

# Viết kịch bản từ thư viện bố cục

Yêu cầu: $ARGUMENTS

Chạy mọi lệnh từ thư mục gốc project, sau `source .venv/bin/activate`. Trước khi viết, đọc [cach-viet.md](cach-viet.md): các quy tắc và cách viết người dùng đã duyệt. Khi file đó khác với file này thì theo file đó, trừ mục "Không bịa".

## 1. Thông tin sản phẩm
File: `products/<ten-khong-dau>/info.json`, các trường theo `products/_template.json`.

| Trường | Nội dung |
|---|---|
| `name`, `category` | Tên người xem sẽ nghe, ngành hàng |
| `audience` | Ai mua, ai dùng |
| `problem` | Điều khó chịu khách đang gặp |
| `features`, `usage` | Đặc điểm, công dụng; cách dùng |
| `results` | Kết quả thật, sau bao lâu |
| `sensation` | Cảm giác khi dùng: mùi, độ mát, êm |
| `price`, `offer`, `popularity` | Giá; ưu đãi; số đã bán hoặc lời khen thật |
| `proof` | Kiểm nghiệm, chứng nhận, chuyên gia có thật |
| `experience` | Ai đã dùng thật, từng thử cách nào, thấy sao |
| `footage` | Quay được gì: người thật, cảnh trước và sau |

Lấy từ lời người dùng, phần còn thiếu thì hỏi **một lần**, gộp hết vào một tin nhắn. Người dùng nói chưa có thì ghi `null`. Chỉ ghi điều người dùng cung cấp. File đã có thì dùng lại, sửa phần người dùng vừa đổi.
```
PYTHONPATH=src python -m video2context.script product "<sản phẩm>"
```

## 2. Chọn bố cục
Đọc `library/index.md`. Loại bố cục khi có câu chính (không ghi "bỏ được") cần thông tin sản phẩm chưa có, hoặc khi `needs` không quay được. Với phần còn lại, ưu tiên theo thứ tự: hợp `best_for`; khác nhau ở câu mở đầu và người nói; `performance` tốt (nếu đã có số liệu).

Mặc định 5-6 kịch bản, mỗi bố cục một kịch bản. Ít bố cục hợp hơn thì **nói rõ thiếu bao nhiêu** và viết số hiện có; chỉ viết biến thể (cùng bố cục, khác câu mở đầu và góc kể) khi người dùng đồng ý, và ghi "(biến thể)" ở `title`.

Cho người dùng xem danh sách bố cục định dùng, lý do từng cái, câu sẽ bỏ. Chờ đồng ý rồi mới viết, trừ khi người dùng đã bảo cứ viết luôn.

## 3. Viết
Đọc `library/<id>.json` của từng bố cục. Với mỗi câu (`beats`):
- Làm đúng việc của `role`, theo kiểu nói của `cue`. Có `secondary_role` là `curiosity` thì giấu tên sản phẩm.
- Giữ giọng của `narrator`, được đổi người nói cho hợp sản phẩm.
- Dài xấp xỉ `words` (tối đa khoảng 1,3 lần). Câu ngắn, dễ đọc thành tiếng, đúng kiểu nói hằng ngày.
- Số cảnh quay bằng `shot_count`. `shots[].label` cho biết loại hình; mỗi cảnh tả cụ thể với sản phẩm mới. Nhãn `cta`, `trust` không nói quay gì: xem `example`. `shot_count` bằng 0 thì để `[]`.
- `example_text` và `example` chỉ để hiểu ý, không chép lại.
- Các câu nối liền thành một lời nói tự nhiên; đọc lại cả bài một lượt trước khi ghi.

**Không bịa.** Kết quả, con số, giá, bằng chứng, lời khen, trải nghiệm chỉ lấy từ file sản phẩm. Thiếu thì bỏ câu "bỏ được" và ghi lý do; thiếu cho câu chính thì không dùng bố cục đó. `experience` là `null` thì không viết như người nói đã tự dùng. Với mỹ phẩm, thực phẩm, đồ sức khoẻ: không nói "chữa khỏi", "dứt điểm", không hứa chắc kết quả; câu nào gần mức đó thì đưa vào `to_confirm`.

Ghi mỗi kịch bản vào `products/<sản phẩm>/kich_ban/<id bố cục>.json`. File đã có thì thêm `-2`, `-3`; không ghi đè, trừ khi người dùng đang nhờ sửa chính kịch bản đó.
```json
{
  "layout_id": "id của bố cục",
  "title": "Tên kịch bản",
  "narrator": "Ai nói, nói với ai, giọng thế nào",
  "lines": [
    {"beat": 1, "text": "Lời thoại", "shots": ["Cảnh quay 1", "Cảnh quay 2"]}
  ],
  "skipped": [{"beat": 7, "reason": "chưa có bằng chứng"}],
  "to_confirm": ["Điều người dùng cần xác nhận là đúng"]
}
```

## 4. Kiểm tra và xuất
```
PYTHONPATH=src python -m video2context.script check "<sản phẩm>"
PYTHONPATH=src python -m video2context.script build "<sản phẩm>"
```
Có lỗi thì sửa kịch bản, không sửa thư viện hay thông tin sản phẩm cho qua. Lệnh chỉ soát được cấu trúc, độ dài, chép lại và thiếu thông tin; **tự đọc lại** xem có ý nào không nằm trong file sản phẩm.

Báo cho người dùng: lời thoại đầy đủ từng kịch bản, câu đã bỏ và lý do, điều cần xác nhận, đường dẫn `products/<sản phẩm>/kich_ban/index.md`.

## 5. Đề xuất cải tiến skill (làm mỗi lần chạy)
Người dùng muốn skill này được bổ sung dần. Cuối mỗi lần chạy, xem có dấu hiệu nào sau đây không:
- Người dùng sửa hoặc chê một câu: cách sửa đó có dùng được cho sản phẩm khác không?
- Một cách viết, cách mở đầu hoặc dạng kịch bản mới xuất hiện, kể cả do người dùng gửi mẫu.
- Thư viện không có bố cục hợp, hoặc phải bỏ nhiều câu.
- Cần một thông tin mà `products/_template.json` chưa có.
- `performance` cho thấy một kiểu tốt hoặc kém hơn hẳn.

Có thì đề xuất tối đa 3 điểm, mỗi điểm gồm: **học được gì**, **sửa file nào, thêm câu nào**, **ảnh hưởng gì**. Không có gì đáng thêm thì nói một câu, không cố tìm. Không đề xuất lại điều đã nằm trong mục "Đã từ chối" của `cach-viet.md`.

**Chỉ sửa khi người dùng đồng ý.** Nơi ghi:
- Cách viết, giọng, câu mẫu: `cach-viet.md`, kèm ngày và lý do.
- Quy trình: file này.
- Bố cục mới từ video: hướng dẫn dùng `/gan-nhan`. Dạng kịch bản không có video mẫu thì ghi vào mục "Dạng kịch bản" của `cach-viet.md`, chưa đưa vào `library/`.
- Vai trò mới hoặc luật cần code soát: `layout.py` hoặc `script.py`, kèm test; vai trò mới thì sửa cả skill `gan-nhan`.

Điều mới trái với quy tắc cũ: nêu cả hai và hỏi giữ cái nào, không để song song.
