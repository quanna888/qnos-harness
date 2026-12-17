---
name: run-workflow
description: Engine chạy chuỗi skill theo định nghĩa YAML trong workflows/ - mỗi step gọi đúng 1 skill, tuần tự, có luật dừng/tiếp khi lỗi. Trigger khi user nói "chạy workflow <tên>", hoặc khi một trigger phrase đã đăng ký khớp (vd "signal brief" → workflow signal-daily).
type: engine
status: ready
inputs:
  - "tên workflow hoặc trigger phrase user nói"
nap_bat_buoc:
  - "workflows/*.yaml trong skill (định nghĩa chuỗi step)"
---

# Workflow Runner

> Nguyên tắc: **mỗi skill làm 1 việc** — skill không gọi skill khác, không biết bước trước/sau.
> Việc xâu chuỗi là của engine này. Claude là runtime: đọc định nghĩa → chạy từng step
> bằng đúng logic SKILL.md của skill đó → tổng kết.

## Định nghĩa workflow

File YAML trong `.claude/skills/run-workflow/workflows/`. Schema:

```yaml
name: <tên workflow>
description: <1 câu>
triggers: [<cụm từ user nói thì chạy workflow này>]
steps:
  - skill: <tên thư mục skill trong .claude/skills/>
    mode: <tên chế độ khai ở mục modes của skill đó>   # tùy chọn; bỏ trống = chế độ default
    on_error: stop | continue   # stop = dừng cả chuỗi; continue = ghi nhận lỗi, chạy tiếp
```

## Cách chạy

1. Xác định workflow: user gọi tên trực tiếp, hoặc lời nói khớp `triggers` của một workflow
   (trigger workflow THẮNG trigger skill lẻ — vd "signal brief" chạy `signal-daily`,
   không chạy mình skill track-signals).
2. Chạy `steps` **tuần tự**. Mỗi step: đọc SKILL.md của skill đó và thực thi trọn vẹn theo `mode` nếu step có khai (chế độ phải có trong mục modes của skill; không có thì dừng chuỗi và báo) —
   engine không rút gọn, không gộp bước của các skill vào nhau.
3. Step lỗi → theo `on_error`. Dù dừng hay tiếp: lỗi phải xuất hiện trong tổng kết,
   không nuốt im lặng.
4. Kết thúc: tổng kết 1 block ngắn — mỗi step 1 dòng (✅/⚠️/⏭️ + kết quả chính).

## Luật lean

- Workflow mới chỉ tạo khi có ≥2 skill thật sự cần chạy theo chuỗi. Một skill chạy lẻ
  thì gọi thẳng, đừng bọc workflow.
- Workflow chết → xoá file YAML + bỏ trigger, không giữ tombstone (luật tinh gọn của vault).

## Workflow đã đăng ký

| Workflow | Trigger | Chuỗi |
|---|---|---|
| `signal-daily` | "signal brief" · "quét signal" · "brief hôm nay" | track-signals → sync-action-items |
| `talk-with-slides` | "viết tham luận" · "chuẩn bị bài trình bày" · "bài cho hội nghị" · "tham luận có slide" · "làm slide bán hàng" · "deck chào khách" · "proposal trình khách hàng" | write-document (draft-for-chain) → build-deck (locked-content) → revise-from-feedback (artifact-review) → write-document (export-only) |
