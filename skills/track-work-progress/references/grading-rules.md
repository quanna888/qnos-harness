# Luật cho ba nút phán đoán của track-work-progress

Đọc file này khi tới các nút grade-plan-vs-result, map-track-signals và write-summary. Đầu ra của mỗi nút phải đúng khuôn JSON hoặc markdown khai dưới đây, vì nút script sau kiểm khuôn và dừng khi lệch.

## grade-plan-vs-result

Đầu vào là mảng `pairs` trong `step2_raw.json`. Mỗi cặp gồm kế hoạch kỳ trước (`plan_prev`) và kết quả kỳ này (`result`) của cùng một dòng việc. Chấm MỌI cặp, mỗi cặp đúng một nhãn:

| Nhãn | Khi nào | Ví dụ từ kỳ 2026-10 |
|---|---|---|
| `dat` | Kết quả cho thấy đầu ra kế hoạch đã có, hoặc vượt | Kế hoạch "hoàn thành SIT", kết quả "hoàn thành SIT, UAT từ 02/11" |
| `mot_phan` | Có đầu ra nhưng chưa đủ phần kế hoạch đã nêu | Kế hoạch "SIT/UAT và triển khai", kết quả "mới xong SIT" |
| `khong_dat` | Kết quả không có đầu ra kế hoạch, bỏ trống, hoặc ghi chưa làm hay pending | Kế hoạch "hoàn thành phát triển", kết quả "đang phát triển" |
| `khong_so_duoc` | Kế hoạch không có đích kiểm được, hoặc kết quả chép nguyên văn kế hoạch | Kế hoạch "đợi BRD final"; kết quả trùng từng chữ với kế hoạch |

Ghi `grades.json` cạnh `period.json`: `{"<ref>": {"label": "<nhãn>", "reason": "<một câu>"}}`. Không chấm theo trạng thái phòng tự báo: dòng báo Done mà kết quả ghi "chưa thực hiện" là `khong_dat`. Nhãn là take của máy chấm; bản tổng lược phải ghi rõ điều đó.

## map-track-signals

Đầu vào: các mục `status: open` trong state của Signal Brief (đường dẫn ở `signal_state` của config), và `issues`, `hidden`, `units` trong `step3_raw.json`. Chỉ giữ mục Signal Brief là vướng mắc của một DÒNG VIỆC của một phòng trên sheet. Bỏ mục là việc riêng của Giám đốc (nhân sự, đảng, lịch họp) và mục ngoài kỳ rà soát.

Ghép theo NỘI DUNG, không khớp theo chữ của tên sản phẩm: khớp theo chữ đã sinh khớp nhầm ở lần chạy thử (chữ "Đa nguồn tiền" nằm trong ghi chú một nghị quyết). Với mỗi mục giữ lại:

- `unit`: tên phòng chép đúng như trong `units`;
- `issue`: một câu nói vướng mắc là gì và mở từ ngày nào;
- `on_sheet`: true khi cột Khó khăn của phòng đó đã ghi cùng vướng mắc;
- `refs`: các ref dòng việc liên quan, có thể rỗng.

Ghi `signal_map.json`: `{"items": [...]}`. Hai việc cùng chủ đề mà chưa có fact về quan hệ nhân quả thì ghi đúng như vậy trong `issue`, không suy diễn.

## write-summary

Viết theo `templates/summary-template.md` từ `step1.json`, `step2.json`, `step3.json`. Luật:

- Kết luận lên đầu. Chỉ nói điều có trong kết quả ba bước, không thêm phát hiện mới.
- Mỗi việc nêu tên ngắn kèm link GSheet lấy từ trường `link` của dòng; KHÔNG viết mã dòng dạng `dept:347`.
- Ý là số đếm, không trỏ được một dòng, thì ghi cụm "theo kết quả bước N".
- Tách "Cần Giám đốc quyết" khỏi "Cần phòng trả lời". Đề xuất BGĐ ghi "Không" thì bỏ.
- Văn theo luật giao tiếp của Giám đốc: câu ngắn, không gạch ngang dài trong câu, không bơm tầm quan trọng.

Ghi `draft.md` cạnh `period.json` rồi chạy check-summary. Trượt thì sửa đúng các lỗi máy báo và chạy lại, tối đa hai lần viết lại; lần thứ ba vẫn trượt thì dừng, báo lỗi cho Giám đốc.
