# Nguồn và lý lẽ biên dịch solve-problem theo AIP

Skill đóng khuôn phương pháp suy luận từ nguyên lý gốc (first principles) thành đồ thị của phần đầu hoạt động Hỗ trợ quyết định: từ một vấn đề chưa có lời giải tới các phương án đã trình. Đồ thị tự nối sang `grill-with-ontology` và `present-options`, nên không có luồng riêng trong `skills/run-workflow/workflows/`.

## Nguồn của phương pháp

Tài liệu tám trang "Elon Musk on How to Solve Any Problem: First Principles Thinking" Giám đốc đưa vào. Tài liệu là bản tóm lại các lần Musk kể về cách làm của mình; skill chỉ lấy phương pháp, không lấy số liệu trong các ví dụ.

| Nút | Mục của tài liệu |
|---|---|
| size-problem | Section 12 "When Not to Use It" |
| state-goal | Section 07 "Find the Real Goal" |
| list-beliefs | Section 13 "How to Break Down Any Problem on One Page" |
| sort-facts | Section 03 "Facts vs. Assumptions"; Section 14 "Five Questions That Find an Assumption" |
| trace-limits | Section 08 "Real Limits vs. Inherited Limits" |
| rebuild-answer | Section 09 "Rebuild From the Ground Up" |
| trim-answer | Section 10 "The Algorithm: Five Steps"; Section 11 "Why the Order Matters" |
| plan-small-test | Section 15 "The Whole Method on One Page", bước 6 |

Một chỗ diễn giải: tài liệu gọi giới hạn thật là định luật vật lý. Với việc của Trung tâm, nút `trace-limits` coi giới hạn thật là pháp luật, quy định của Tập đoàn, hợp đồng đã ký, ngân sách đã duyệt và số đo đã có.

## Nút script và nút phán đoán

| Nút | Loại | Lý do |
|---|---|---|
| open-run | script | Mở vết và tra sổ bài học |
| size-problem | phán đoán | Cỡ của vấn đề phải đọc ngữ cảnh mới biết |
| state-goal | người duyệt | Sai mục tiêu thì mọi nút sau cho đáp án đúng cho câu hỏi sai |
| list-beliefs, sort-facts, trace-limits | phán đoán | Một dòng là sự thật hay giả định phải đối chiếu nguồn |
| rebuild-answer, trim-answer, plan-small-test | phán đoán | |
| check-sheet | script | Dòng chưa đánh dấu, dòng đã kiểm thiếu nguồn, phương án dựng trên dòng chưa kiểm đều đếm được |
| grill-answer | skill khác | `grill-with-ontology` đã làm việc chất vấn |
| present | người duyệt | Chọn phương án là quyết định của Giám đốc; `present-options` đã làm việc trình |

## Tờ phân tích

Một file JSON là nguồn duy nhất; bản markdown một trang do `scripts/check_problem_sheet.py render` sinh ra, không viết tay, để hai bản không lệch nhau. Giá trị máy đọc bằng tiếng Anh (`checked`, `inherited`, `real`), nhãn hiển thị cho người bằng tiếng Việt. Ca kiểm: `evals/deterministic/test_solve_problem_scripts.py`.

Sổ chạy skill dùng bản `../write-document/scripts/skill_run_log.py`, sổ bài học dùng bản `../revise-from-feedback/scripts/lessons_ledger.py`.
