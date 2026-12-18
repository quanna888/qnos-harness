# Nguồn và lý lẽ biên dịch improve-harness theo AIP

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure (bản v0.3a3), chép nguyên; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `README.md` | File này: ý định và cách chia nút. |

Skill sinh ra từ một phiếu đề xuất của máy dò chuỗi mà Giám đốc duyệt: dựng cách làm mới mà không gỡ cách làm cũ đã bị nó thay. Luật nền là điều 9 trong `CLAUDE.md` của repo.

## Nút script và nút phán đoán

| Nút | Loại | Lý do |
|---|---|---|
| open-run | phán đoán | Nói rõ thay đổi định làm |
| list-components | script | Liệt kê thành phần và nhóm theo hoạt động là luật cố định trên tên và frontmatter |
| map-same-job | phán đoán | Hai tên khác nhau có cùng việc hay không thì phải đọc mô tả |
| approve-table | người duyệt | Gỡ một skill đổi lệnh Giám đốc đang gõ |
| apply-changes | phán đoán | |
| check-applied | script | Dòng gỡ mà thành phần còn là lỗi đếm được |
| report | phán đoán | |

Sổ chạy skill dùng bản `../write-document/scripts/skill_run_log.py` thay vì chép thêm một bản: các bản chép ở từng skill đã lệch nhau.
