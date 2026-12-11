# Nguồn và lý lẽ biên dịch revise-from-feedback theo AIP

Thư mục này giữ lược đồ mà thân YAML của `SKILL.md` khớp, cùng lý lẽ dựng skill, theo quy ước AIP (Agent Instruction Protocol, bản v0.3a3).

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure, chép nguyên từ kho AIP; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `README.md` | File này: ý định, cách chia nút, nguồn của trình tự. |

## Ý định

Skill này là đồ thị của hoạt động "Sửa theo góp ý" trong kiến trúc harness tổ chức theo ba mặt (Hoạt động chọn đồ thị, Sản phẩm chọn khuôn, Lĩnh vực chọn ngữ cảnh). Thiết kế và quyết định nằm ở effort `QN OS/tasks/to-chuc-harness-sau-tang/` trong vault. Đồ thị dùng chung cho mọi loại sản phẩm; khuôn và máy kiểm riêng của sản phẩm nạp từ skill đã tạo ra sản phẩm đó.

## Nguồn của trình tự

Trình tự chuyển từ quy trình Bug fix của pstack (Lauren Tan, bản 0.15.51, file `skills/poteto-mode/playbooks/bug-fix.md`), khóa `pstack-bug-fix-playbook` trong kho căn cứ của vault.

| Bước của Bug fix | Nút tương ứng | Điều chỉnh cho việc văn bản |
|---|---|---|
| Tái hiện trên đúng bề mặt | restate-feedback | Tái hiện là trích đoạn bị góp ý kèm vị trí và nói lại vì sao người đọc vướng |
| Khoanh nguyên nhân bằng loại trừ giả thuyết | find-root-cause | Năm loại nguyên nhân thay cho giả thuyết về mã; chuỗi hỏi tại sao theo khóa `five-whys` |
| Lên kế hoạch sửa, gọi `architect` khi vượt ranh giới | find-same-error, find-past-lessons | Ranh giới là file: chỗ cùng lỗi ở file khác chỉ báo, không sửa |
| Kiểm lại trên đúng bề mặt | compare-claims, recheck-location | Thêm phép so số trước và sau, vì văn bản không có bài kiểm tra chạy được |
| Xếp commit có bản tái hiện trước | bỏ | Vault không tự commit |
| Khuôn báo kết quả | report | Sáu phần, thêm bài học đã ghi |

## Nút script và nút phán đoán, phép thử đã áp

Phép thử: logic của bước có phải là luật cố định trên dữ liệu có cấu trúc không. Có thì là nút script.

| Nút | Loại | Lý do |
|---|---|---|
| restate-feedback | phán đoán, điểm dừng có điều kiện | Hiểu góp ý; mở vết bằng `skill_run_log.py` |
| classify-feedback | phán đoán | Xếp góp ý bằng lời vào bốn loại |
| snapshot-claims | script `snapshot_claims.py take` | Bóc số và đề mục bằng biểu thức chính quy |
| find-root-cause | phán đoán, điểm dừng có điều kiện | Truy nguyên nhân cần hiểu nội dung |
| find-same-error | phán đoán cộng grep | Dạng lỗi theo chữ thì grep, dạng lỗi theo nghĩa thì đọc |
| find-past-lessons | script `lessons_ledger.py find` | So từ khóa nguyên từ trên sổ có cấu trúc |
| apply-fix | phán đoán | Viết |
| compare-claims | script `snapshot_claims.py compare` | So bội số từng số và đề mục |
| recheck-location | phán đoán | Đọc lại với câu hỏi của góp ý |
| lint-product | gate có sẵn | `lint_document.py` và máy kiểm của skill tạo sản phẩm |
| record-lesson | phán đoán | Viết bài học |
| check-lesson-entry | script `lessons_ledger.py check` | Soát đủ nhãn mà máy chưng `llmops/learning_loop.py` bóc |
| report | phán đoán; đóng vết | Báo theo khuôn sáu phần |

`lessons_ledger.py` chép cách bóc nhãn của `llmops/learning_loop.py` thay vì import, vì script còn chạy từ bản vật hóa trong vault, nơi không import được `llmops`. Đổi nhãn sổ thì sửa cả hai chỗ; bộ đề `evals/deterministic/test_revise_from_feedback_scripts.py` giữ khuôn nhãn.

## Kiểm thử

- Bộ đề máy: `evals/deterministic/test_revise_from_feedback_scripts.py`, dữ liệu tổng hợp.
- Ca thật đầu tiên: lần Giám đốc góp ý kế tiếp cho một sản phẩm; chỗ vướng ghi ở effort trong vault.
