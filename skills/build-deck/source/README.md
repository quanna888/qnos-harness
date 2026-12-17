# Nguồn và lý lẽ biên dịch build-deck theo AIP

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure (bản v0.3a3), chép nguyên; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `README.md` | File này: ý định, cách chia nút, lựa chọn kỹ thuật. |

Thiết kế và quyết định nằm ở effort `QN OS/tasks/presentation-harness/` trong vault.

## Nút script và nút phán đoán

Phép thử: logic của bước có phải là luật cố định trên dữ liệu có cấu trúc không. Có thì là nút script.

| Nút | Loại | Lý do |
|---|---|---|
| state-slide-message | phán đoán | Rút câu chốt từ nội dung |
| sketch-figure | phán đoán | Chọn vật cần thấy, nghĩa đường nối, thứ phải nổi nhất và câu hỏi người xem phải trả lời được |
| check-sketch-table | script | Bản phác đủ sáu ý, số trên slide và bằng chứng của mẫu cách bày đều có nguyên văn trong nguồn |
| approve-sketch-table | người duyệt | Đổi bản phác trước khi vẽ rẻ hơn sau khi vẽ |
| draw-figure | phán đoán | Vẽ chính vật của từng slide bằng khối dùng chung |
| assemble-deck | script | Cùng deck.json và figures.js thì ra cùng slide |
| check-geometry | script | Đo toạ độ và cỡ chữ |
| cold-view-review | phán đoán, agent riêng | Người dựng slide đã biết đáp án nên không tự chấm được |
| director-review | người duyệt | |
| record-result | phán đoán | Cập nhật thư viện cách bày theo lời duyệt hoặc bác của Giám đốc |

## Lựa chọn kỹ thuật

- Không dùng kho khuôn dựng sẵn. Phép so ngày 15/12/2026 trên một slide thật: khuôn con đường của AntV làm người xem đọc ba thay đổi thành ba chặng (sai 3 trên 3 lượt), hình vẽ chính chuỗi công việc được đọc đúng 3 trên 3 lượt. Đổ nội dung thật vào sáu khuôn AntV gần nhất thì đa số bị chữ chồng hoặc bị cắt phần nội dung riêng.
- Hình của từng bộ slide là mã (figures.js) chứ không phải dữ liệu toạ độ, vì mỗi hình vẽ một vật khác nhau; phần lặp lại được gom thành khối trong deck_kit.js khi có slide thật cần.
- Bài kiểm người xem đặt câu hỏi riêng cho từng slide thay vì câu hỏi chung, vì câu hỏi chung không bắt được hình nói khác nội dung.
- Thư viện cách bày (references/patterns.json) giữ mô tả bằng lời chung, không giữ file, ảnh hay khuôn vẽ sẵn. Giữ cả file thì lần sau nội dung cũ lẫn vào bài mới, và mỗi mẫu chỉ khớp một bài.
- Thư viện xếp theo câu hỏi slide phải trả lời, không theo tên hình. Agent phác trước rồi mới đối chiếu, và mỗi mẫu đòi bằng chứng chép từ nội dung. Phép đo ngày 16/12/2026 bằng Sonnet trên nội dung giả định, một model khác chấm mù (số lượt đúng quan hệ trên tổng số lượt):

| Vòng | Không thư viện | Đưa cả thư viện vào lời giao | Chọn mẫu trước khi phác | Phác trước rồi đối chiếu |
|---|---|---|---|---|
| 14 đoạn ngắn | 28/28 | 26/28 | 28/28 | chưa có |
| 8 đoạn dài, có chi tiết gây nhiễu | 31/32 | 28/32 | 29/32 | chưa có |
| 8 đoạn dài mới | 29/32 | không chạy | 32/32 | 32/32 |
| 8 đoạn của vòng trên, chạy lại sau khi đổi khuôn evidence | 28/32 | không chạy | không chạy | 32/32 |

  Đọc kết quả: model tự phác đúng phần lớn ca, nên thư viện không phải nguồn chính của độ đúng. Mọi lượt sai của cột "Không thư viện" ở hai vòng cuối nằm ở một đoạn (chuỗi việc không kịp hạn), và mẫu chữa ca đó được thêm sau vòng hai. Đưa cả thư viện vào lời giao không tốt hơn không có thư viện.
- evidence là khối có khóa là tên từng thứ cần có, không phải danh sách theo vị trí: cùng phép đo, khai đúng ngay lượt đầu tăng từ 6/32 lên 32/32.
- Mỗi mẫu có một tới ba câu kiểm (checks) người xem trả lời được chỉ bằng ảnh. Câu kiểm gửi sau khi người xem đã trả lời câu hỏi chung, vì nó nói trước thứ phải nổi. Thử ngày 16/12/2026 với mười mẫu rút từ bộ đã duyệt, Sonnet xem ảnh, ba lượt mỗi ảnh: bản câu kiểm đầu đánh trượt cả slide đã duyệt ở sáu mẫu. Sau khi sửa lời và bắt ghi thứ thấy trước khi kết luận, 28/30 lượt trên slide đã duyệt đạt hết, và 12/12 lượt trên bốn ảnh làm hỏng có chủ ý bị bắt. Câu kiểm được sửa trên chính các slide này, và 41 mẫu còn lại chưa thử trên ảnh nào.
- Biểu tượng Tabler đổi sang PNG bằng resvg trong máy, không gọi mạng.
- Gói Node cài ở `~/Tools/build-deck`, ngoài repo, vì bản vật hóa trong vault bị thay sau mỗi lần phát hành.
- Ảnh soát xuất bằng Quick Look, không qua Keynote hay PowerPoint, để không đụng tài liệu người dùng đang mở. Quick Look vẽ gần giống PowerPoint nhưng không phải là PowerPoint.

Bộ đề: `evals/deterministic/test_build_deck_scripts.py`.
