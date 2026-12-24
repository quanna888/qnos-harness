# Khối tools — script tiện ích của kho

Thư mục dành cho script sinh tài liệu và tiện ích bảo trì kho, không phải đồ nghề agent dùng lúc làm việc (thứ đó nằm trong `scripts/` của từng skill). 

| Script | Việc | Đầu ra |
|---|---|---|
| `gen_handbook.py` | Sinh cẩm nang: một trang HTML ba mục (tóm lược thiết kế, bản đồ thành phần và cơ chế, hướng dẫn vận hành) cho người vận hành xem hiện trạng | `dashboard/handbook.html`, không vào git |
| `load_skill_graph_to_neo4j.py` | Chiếu một skill dạng đồ thị và các lần chạy của nó vào Neo4j (nhãn `MemorySkill`, `MemorySkillNode`, `MemoryRun`, `MemoryStep`); chạy bằng Python của vault vì cần thư viện `yaml` và `neo4j`; thiết kế ở `docs/three-graphs.md` | Neo4j trên máy, không sinh file |

## Cẩm nang

Cẩm nang là bản hình cho người vận hành, không phải tài liệu để phát triển harness. Tài liệu cho việc đó là `docs/architecture.md` và README của từng khối.

Trang không có nội dung chép tay. `gen_handbook.py` đọc `docs/architecture.md` (thuộc tính, nguyên tắc, bảng khối, sơ đồ một việc chảy qua các khối), `skills/*/SKILL.md` (mô tả, câu gọi, các nút và cạnh), `manifests/hooks.json`, `agents/`, `rules/`, chuỗi skill trong `skills/run-workflow/workflows/` và chú thích `##` của `Makefile`, rồi nhúng thành một khối JSON vào khuôn `handbook_template.html`. Phần vẽ nằm trong khuôn; đổi cách trình bày thì sửa khuôn, đổi nội dung thì sửa nguồn.

Ba quy ước nguồn phải giữ để cẩm nang đọc đúng:

- Câu gọi skill lấy từ các cụm trong ngoặc kép đứng sau "Dùng khi" (hoặc "khi user nói") và trước "KHÔNG dùng" trong `description` của skill.
- Nút là điểm dừng khi mô tả có câu mở bằng "Điểm dừng", "Điểm chờ" hoặc "Hỏi một câu", hoặc tên nút là `approve-*` hay `director-review`. Nút có `script:` là nút script. Còn lại là nút phán đoán.
- Sơ đồ một việc chảy qua các khối đọc từ khối mã đầu tiên của `docs/architecture.md`: mỗi bước mở bằng `→`, tên khối đứng cuối dòng.

`make handbook` sinh lại trang; `make release` sinh lại sau khi vật hóa. Trang cho Giám đốc xem là một artifact riêng tư, Claude cập nhật từ file đầu ra sau mỗi lần phát hành.
