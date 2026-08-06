# workflows — automation máy chạy

- `pre-commit` — git hook chạy bộ đề máy trước mỗi commit; đỏ là chặn. Cài bằng `make git-hooks` (chép vào `.git/hooks/pre-commit`).
- Chuỗi vận hành chuẩn hàng ngày: `make trace` → `make learn` → (khi có thay đổi cần phát hành) `make release`.
