# Ca kiểm hồi quy sinh từ lỗi thật

Mỗi lỗi thật bị bắt trong vận hành thành MỘT file `.md` ở đây — ghi lỗi là gì,
vết ở đâu, và trỏ tới phép kiểm máy giữ cho lỗi không tái diễn. File ở đây là
SỔ ĐỐI CHIẾU (người đọc, máy soát khớp); phép kiểm chạy được sống trong
`evals/deterministic/` như mọi ca khác.

Khuôn một ca — frontmatter 3 trường bắt buộc:

```markdown
---
id: ten-ca-kebab-case
nguon_vet: "lỗi bắt ở đâu (phiên, lượt, hoặc ca nghiệm thu nào)"
phep_kiem: "evals/deterministic/<file>.py::<tên hàm test>"
---
# Tên ca
**Lỗi thật:** chuyện gì đã xảy ra.
**Luật giữ:** phép kiểm giữ điều gì đứng vững.
```

Bộ đề máy có ca `test_dataset.py` soát MỌI file ở đây: frontmatter đủ 3 trường
và `phep_kiem` trỏ tới hàm test đang tồn tại — ca hồi quy chết là bộ đề đỏ.
