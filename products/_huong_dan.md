# Tìm video cho từng cảnh của kịch bản

Bạn nhận một kịch bản video quảng cáo dọc (9:16) trong `kich_ban.json`. Nhiệm vụ: với **mỗi cảnh** (`shot`), tìm các đoạn video khớp với mô tả, rồi ghi kết quả vào `ket_qua_tim.json` cạnh file kịch bản. Không cần tài liệu nào khác ngoài hai file này.

Việc ghép video, lồng tiếng và sửa lời thoại không thuộc nhiệm vụ này.

## Các bước
1. Đọc `kich_ban.json`. Kiểm tra `schema` là `video2context.script_package` và `schema_version` bắt đầu bằng `1.`; khác thì dừng và báo.
2. Duyệt `lines[].shots[]` theo thứ tự. Tìm bằng `queries_vi` và `queries_en`; chưa đủ kết quả thì tự đặt từ khoá mới từ `description`.
3. Loại đoạn thiếu bất kỳ điều nào trong `must_show`, hoặc có điều nằm trong `avoid`.
4. Chấm điểm đoạn còn lại, giữ tối đa 3 đoạn tốt nhất cho mỗi cảnh.
5. Ghi `ket_qua_tim.json`, đủ mọi `shot_id`, kể cả cảnh không tìm được.
6. Báo cáo: bao nhiêu cảnh có video dùng được, cảnh nào phải tự quay, cảnh nào chưa tìm thấy.

## Quy tắc
- **`footage` quyết định được dùng video nào:**
  - `any`: cảnh không cho thấy rõ sản phẩm, dùng được video từ nguồn khác.
  - `own_product`: cảnh cho thấy chính sản phẩm đang bán. Chỉ video quay đúng sản phẩm này mới có `usable: true`. Video sản phẩm tương tự chỉ để tham khảo góc quay, ghi `usable: false`. Dùng hàng khác sẽ làm người mua hiểu sai về hàng.
- **Khớp theo hình, không theo lời thoại.** `text` chỉ giúp hiểu ngữ cảnh.
- **Đủ dài:** đoạn chọn phải dài ít nhất bằng `duration` của cảnh, nên dư thêm khoảng 0,5 giây ở mỗi đầu. Thời gian trong kịch bản là ước lượng, sẽ đổi khi có giọng đọc thật.
- **Khung dọc:** ưu tiên 9:16. Video ngang chỉ dùng khi cắt dọc mà chủ thể còn nguyên.
- **Cùng người:** các cảnh có cùng `person` (A, B...) nên là cùng một người. Không tìm được thì vẫn nhận, ghi vào `missing`. `null` là không yêu cầu.
- **Không trùng:** không dùng một đoạn cho hai cảnh.
- **Tránh** video có chữ chèn, logo hoặc watermark.
- **Bản quyền:** ghi nguồn và giấy phép. Không rõ giấy phép thì để `"license": "unknown"` và `usable: false`.
- Không bịa đường dẫn, mốc thời gian hay giấy phép. Không tìm được thì để danh sách rỗng.

## Cách đọc `kich_ban.json`
| Trường | Ý nghĩa |
|---|---|
| `status` | `draft`: còn điều chưa xác nhận, được tìm video nhưng chưa được dựng bản đăng. `ready`: không còn điều nào chờ xác nhận |
| `product` | Thông tin sản phẩm, để hiểu đang bán gì |
| `unconfirmed_claims` | Đặc điểm sản phẩm chưa được xác nhận. Câu thoại nào dính thì ghi mã ở trường cùng tên trong `lines[]` |
| `lines[].text` | Lời thoại của câu |
| `lines[].role`, `secondary_role` | Câu đó làm việc gì: `curiosity` gây tò mò, `problem` nêu vấn đề, `product_intro` giới thiệu sản phẩm, `result` khẳng định kết quả, `skepticism` từng hoài nghi, `reason_to_buy` lý do mua, `proof` bằng chứng, `benefits` công dụng, `how_to_use` cách dùng, `sensation` cảm nhận khi dùng, `warning` cảnh báo, `cta` kêu gọi mua, `other` khác |
| `shots[].shot_id` | Mã cảnh, dùng làm khoá khi trả kết quả. `L03S02` là câu 3, cảnh 2 |
| `shots[].start`, `end`, `duration` | Giây, tính từ đầu video thành phẩm |
| `shots[].label` | Loại hình: `hook` mở đầu bắt mắt, `problem` vấn đề, `product_intro` sản phẩm, `how_to_use` đang dùng, `benefits` đặc điểm nhìn thấy được, `result` sau khi dùng, `trust` hình tạo niềm tin, `cta` hình nền cho lời mời mua, `other` khác |
| `shots[].description` | Điều phải nhìn thấy, là tiêu chí chính |
| `shots[].must_show`, `avoid` | Điều bắt buộc có, điều không được có |
| `shots[].footage`, `person` | Xem mục Quy tắc |

Trường có giá trị `null` là chưa có thông tin; đừng tự điền.

## Cách chấm điểm (0-100)
| Tiêu chí | Điểm tối đa |
|---|---|
| Đúng nội dung `description` | 50 |
| Đúng bối cảnh: thời tiết, người và nơi chốn theo mô tả, hợp với Việt Nam | 20 |
| Khung dọc hoặc cắt dọc được | 15 |
| Hình rõ, không rung, không chữ chèn | 15 |

Dưới 60 điểm thì không đưa vào kết quả.

## Định dạng `ket_qua_tim.json`
Ví dụ dưới đây chỉ minh hoạ cấu trúc, không phải video có thật.
```json
{
  "schema": "video2context.footage_result",
  "schema_version": "1.0",
  "script_id": "chép từ kich_ban.json",
  "shots": [
    {
      "shot_id": "L01S01",
      "status": "found",
      "candidates": [
        {
          "source": "đường dẫn file hoặc URL",
          "clip_start": 4.2,
          "clip_end": 7.0,
          "score": 82,
          "usable": true,
          "license": "tên giấy phép",
          "reason": "Người mặc nhiều lớp áo, đi chậm trên phố",
          "missing": []
        }
      ]
    },
    {"shot_id": "L02S01", "status": "need_filming", "candidates": []},
    {"shot_id": "L04S02", "status": "not_found", "candidates": []}
  ]
}
```
- `found`: có ít nhất một đoạn `usable: true`.
- `need_filming`: cảnh `own_product` chưa có video quay đúng sản phẩm. Có thể kèm video tham khảo `usable: false`.
- `not_found`: cảnh `any` không có đoạn nào `usable: true`.
- `clip_start`, `clip_end`: giây trong video nguồn.

## Prompt để bắt đầu
Đặt `HUONG_DAN.md` và `kich_ban.json` vào cùng một thư mục, rồi gửi:

> Đọc HUONG_DAN.md và kich_ban.json trong thư mục này. Trước khi tìm, cho tôi biết bạn có thể tìm video ở những nguồn nào (thư mục trên máy, web, API). Sau khi tôi đồng ý nguồn, tìm video cho từng cảnh theo đúng hướng dẫn và ghi ket_qua_tim.json. Cuối cùng báo cho tôi cảnh nào đã có video dùng được, cảnh nào tôi phải tự quay, cảnh nào chưa tìm thấy.
