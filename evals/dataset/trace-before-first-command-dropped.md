---
id: trace-before-first-command-dropped
trace_source: "ca nghiệm thu Đợt 3 hạng mục 3 — phiên 66b0099c, tiêm instinct thành công nhưng dashboard không hiện"
checks: "evals/deterministic/test_jobs.py::test_luot_dau_gom_ca_hang_truoc_lenh"
---
# Vết trước câu lệnh đầu tiên bị bỏ rơi

**Lỗi thật:** bộ gom vết cắt lượt từ câu lệnh đầu tiên của người dùng; mọi sự kiện
đứng trước đó trong transcript — hook SessionStart tiêm instinct, nạp tóm tắt phiên —
rơi ra ngoài mọi lượt, dashboard không hiện được nguồn gốc bài học đã tiêm.

**Luật giữ:** lượt ĐẦU của mỗi phiên gom từ đầu file transcript; phép kiểm dựng một
transcript giả có luật nạp lúc mở phiên đứng trước câu lệnh và đòi thấy nó trong lượt đầu
của hồ sơ việc (`llmops/jobs.py`).
