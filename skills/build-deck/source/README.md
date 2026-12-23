# Nguồn và lý lẽ biên dịch build-deck theo AIP

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure (bản v0.3a3), chép nguyên; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `README.md` | File này: ý định, cách chia nút, lựa chọn kỹ thuật. |

## Ý định và bốn lớp

`build-deck` nhận nội dung đã duyệt và trả về file PowerPoint sửa được chữ. Nó chạy sau `write-document` trong chuỗi `talk-with-slides`, hoặc chạy thẳng khi Giám đốc chỉ cần làm slide. Lỗi cần chặn phần lớn là hình nói khác nội dung, không phải hình vẽ xấu, nên lớp Điều khiển là phần quan trọng nhất.

| Lớp | Câu hỏi lớp này trả lời | Thứ phải có |
|---|---|---|
| Ngữ cảnh | Slide đẹp và đúng ý trông thế nào? | Thư viện cách bày tra theo câu hỏi, bộ nhận diện, bài học về slide |
| Điều khiển | Slide này phải cho người xem thấy vật gì? | Bản phác sáu ý cho từng slide, Giám đốc duyệt trước khi vẽ |
| Hành động | Vẽ vật đó bằng gì? | Hàm vẽ riêng của từng slide, dùng khối chung |
| Quan sát | Người nghe nhìn slide có hiểu đúng ý không? | Máy soát hình học; người xem chỉ nhìn ảnh trả lời câu hỏi của từng slide |

Bốn lỗi mà đồ thị biến thành nút kiểm:

| Lỗi | Lớp chặn |
|---|---|
| Sơ đồ gồm các khối trống, không nhãn | Quan sát |
| Hình chính không vẽ chủ ngữ của tiêu đề | Điều khiển |
| Dùng hình liệt kê cho một quan hệ ghép cặp | Điều khiển |
| Dựng slide như trang văn bản đọc: nhiều chữ, không hình | Điều khiển, Quan sát |

## Chỗ đứng trong chuỗi bài có slide

Skill không gọi skill khác. Bài có slide chạy chuỗi `talk-with-slides` của `run-workflow`:

| Bước | Skill | Chế độ chạy |
|---|---|---|
| 1 | `write-document`, chặng 1 tới hết chặng 4 | Dừng trước bước Giám đốc duyệt, vì bước 3 của chuỗi thay nó |
| 2 | `build-deck` | Nhận nội dung đã khóa: lấy câu chốt từ tiêu đề từng slide, bỏ `approve-sketch-table` và `director-review` |
| 3 | `revise-from-feedback`, chế độ artifact-review | Phát hành trang mỗi slide một ảnh kèm lời nói, đọc comment, kiểm phiên bản đang chạy trước mỗi lần sửa |
| 4 | `write-document` chỉ xuất, rồi `build-deck` ghi kết quả | Xuất DOCX và PPTX, nhận bản gửi đi, ghi mẫu được duyệt |

Comment trên trang duyệt xử lý theo loại:

| Loại comment | Sửa ở đâu | Chạy lại từ đâu |
|---|---|---|
| Đổi số hoặc ý | `evidence.json`, lời nói, câu chốt của slide | Chấm số, rồi dựng lại slide đó |
| Cần số hoặc nguồn mới | Agent `researcher` tìm nguồn, ghi dòng mới vào `evidence.json` | Chấm số, rồi dựng lại slide đó |
| Đổi cách bày hình | Bản phác và hàm vẽ của slide | Vẽ, rồi soát lại slide đó |
| Bỏ hoặc gộp slide | Danh sách slide và lời nói | Chấm mục đích, rồi dựng lại cả bộ |

Từ lúc phát hành, trang duyệt là bản gốc. Khi Giám đốc nhận file PPTX về sửa tay thì file đó thành bản gốc và không dựng đè.

## Cái giá

- Mỗi bộ slide có thêm một lần Giám đốc duyệt bảng phác hình.
- Mỗi slide vẽ riêng nên tốn công hơn đổ chữ vào khuôn, và kiểu dáng dễ lệch giữa các slide. Bộ nhận diện và khối dùng chung giảm phần lệch này.
- Máy phải có Node và macOS (Quick Look để xuất ảnh).
- Người xem chỉ nhìn ảnh tốn thêm lượt gọi model cho mỗi slide.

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
