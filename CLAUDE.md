# qnos-harness — luật làm việc trong repo

Repo này là BẢN GỐC duy nhất của harness vận hành vault QN OS; vault chỉ nhận bản máy-sinh qua `make release`. Cấm sửa bản trong vault (`QN OS/.claude/` và các file mang `generated_from:`) — sửa ở đây rồi phát hành.

## Bản đồ thư mục

| Thư mục | Vai |
|---|---|
| `agents/` | Hợp đồng 7 mục của đội thợ (frontmatter `tools` + `model` là cưỡng chế cứng) |
| `skills/` | Quy trình từng loại việc — thân cho model, frontmatter cho máy chấm |
| `commands/` | Shim mỏng gọi máy trong phiên (`/learn` …) — ruột ở Makefile/llmops, không chứa logic |
| `rules/` | Bản gốc luật vault — MỌI file bắt buộc có frontmatter `paths:` (luật chung dùng `"**/*"`; rule cấp project không có `paths:` sẽ KHÔNG được nạp) |
| `hooks/` | Script hook Claude Code (exit 2 = chặn; pass phải in marker `[qnos-harness] <id>: …`) |
| `manifests/` | `hooks.json` + `files.json` — danh mục cài; sửa danh mục ở ĐÂY, không hard-code vào install.py |
| `mcp-configs/` | Template MCP với placeholder env — TUYỆT ĐỐI không secret trong repo, không vật hóa |
| `examples/` | Ca mẫu đã nghiệm thu — chỉ đọc tham chiếu, không cài đi đâu |
| `workflows/` | Automation máy chạy: pre-commit chạy bộ đề, chuỗi trace → learn → release |
| `plugins/` | Tài liệu + marketplace đóng gói plugin (manifest chuẩn ở `.claude-plugin/`) |
| `install/` | `install.py` (vật hóa theo manifest) + `release.py` (nghi thức 4 bước) |
| `llmops/` · `evals/` · `gates/` · `instincts/` · `traces/` | Máy chấm, bộ đề, cổng kiểm, kho instinct, vết chạy |

## Luật làm việc

1. **Sửa luật vault** → sửa file trong `rules/` rồi `make release` (bộ đề xanh + Giám đốc duyệt); KHÔNG sửa bản vật hóa trong vault.
2. **Chạy `make eval` trước khi commit** — pre-commit trong `workflows/` tự chặn commit đỏ. Sau đợt đổi tên hay refactor: chạy thêm **`make smoke`** (mọi điểm vào CLI chạy thật) vì bộ đề không phủ hàm `main()`; ca đã trả giá: tên hàm bị biến che khuất, bộ đề xanh mà `make adjacency` chết.
3. **Bài học kỹ thuật mới** (bug thật tìm được khi build) → thành ca hồi quy trong `evals/deterministic/` hoặc `evals/dataset/` ngay trong cùng đợt sửa.
4. **Thêm/bớt hook hay file vật hóa** → sửa `manifests/*.json`; `install.py` chỉ đọc manifest.
5. **SoT thiết kế là ticket trong vault** (`QN OS/03 Projects/Harness vận hành vault/`) — đổi thiết kế thì sửa ticket trước, sửa code sau; `docs/` chỉ chứa tài liệu kỹ thuật nội bộ repo.
6. **Ràng buộc ký tự của tên skill và agent** (dạng ngữ pháp ở điều 8): tên tiếng Anh, chữ thường và gạch ngang, tối đa 64 ký tự, không chứa từ khóa dành riêng `claude` / `anthropic`; trường `name:` phải trùng tên thư mục skill hoặc tên file agent. Từ khóa kích hoạt bằng tiếng Việt nằm ở `description:`, không nằm ở tên. Skill nhập từ GitHub giữ nguyên tên gốc và PHẢI khai `source:` hoặc `upstream:` trong frontmatter để máy phân biệt với skill tự viết.

7. **Tổ chức bên trong một skill** (bám khuôn thư mục của Anthropic, trang `platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices`, mục "Progressive disclosure patterns" và "Runtime environment"): gốc thư mục skill chỉ chứa `SKILL.md` và tài liệu kèm dạng markdown; **script chạy được (`.py` `.js` `.sh`) vào `scripts/`** · tài liệu tham chiếu dài vào `references/` · bộ xương chép-ra-rồi-sửa vào `templates/<tên-việc>/` · định nghĩa chuỗi bước vào `workflows/`. Tên thư mục con phải nói đúng vai của thứ bên trong, cấm tên tự chế theo ẩn dụ (`deck-harness` là ca đã sửa). `SKILL.md` PHẢI khai mọi file kèm và khi nào dùng — file không được nhắc trong `SKILL.md` thì phiên sau coi như không tồn tại. Skill nhập từ ngoài giữ layout của bản gốc. Hai phép kiểm trong `evals/deterministic/test_agents_skills.py` chặn tên thư mục con lạ và script để lạc ở gốc.

8. **Dạng ngữ pháp của tên theo tầng.** Nguyên tắc gốc: dạng của tên do VAI của thứ đó quyết định. Cái được ra lệnh mang hình câu lệnh (động từ trước), cái làm việc mang hình người làm, cái được truy cập mang hình danh từ. Quy ước nghề: hàm và lệnh dùng động từ, lớp và dữ liệu dùng danh từ; riêng skill thì Anthropic cho ba dạng hợp lệ (`processing-pdfs` · `pdf-processing` · `process-pdfs`) nên repo này chọn dạng hành động làm mặc định.

| Tầng | Vai | Dạng tên | Ví dụ trong repo |
|---|---|---|---|
| `skills/` | Giám đốc gõ `/…`, tức đang ra lệnh | động từ + đối tượng; cho phép dạng `<nguồn>-to-<đích>` khi việc là phép chuyển đổi, và dạng cụm danh từ khi tên đã thành nếp gọi (`signal-brief`) | `review-document` · `write-ops-report` · `image-to-slides` |
| `agents/` | Một người thợ được giao việc, đứng làm chủ ngữ | đối tượng + đuôi chỉ người làm (`-er`) | `report-writer` · `researcher` |
| `hooks/` (có trong `manifests/hooks.json`) | Máy tự thi hành khi có sự kiện, để chặn · nhắc · nạp · chấm | **động từ trước, bắt buộc** | `block_generated_file_edit` · `guard_agent_write_zone` · `warn_no_read_zone` · `check_session_end` · `catch_up_night_shift` · `load_instincts` |
| `gates/` | Chạy một phát để chấm một file | **động từ trước, bắt buộc** | `lint_document` · `lint_ea_artifact` |
| `llmops/` | Nơi chứa một khái niệm hoặc sinh ra một sổ; được truy cập chứ không được ra lệnh | danh từ khái niệm | `contract` · `standard_ledger` · `blind_spots` · `wikilink_adjacency` · `rule_matcher` |
| `rules/` | Được nạp theo phạm vi; người đọc cần biết nó nói về cái gì | tiền tố phạm vi + chủ đề dạng danh từ | `vault-c-file-standard` · `area-07-ea-artifacts` |

Luật này áp cả **bên trong mã**: tên hàm, biến, hằng số, cờ dòng lệnh, khóa dữ liệu trong vết và trong sổ, và giá trị enum mà máy đọc (`pass` · `violations` · `not_applicable` · `pending_judge` · `alive` · `off` · `manual` · `trace` · `transcript`) đều bằng tiếng Anh. Bốn thứ CỐ Ý giữ tiếng Việt: **nhãn hiển thị cho người** trong báo cáo và dashboard (`'ĐẠT'`, `'VI PHẠM'`) · **văn xuôi** trong docstring, ghi chú, tài liệu · **field frontmatter của vault** (`loai:`, `objective:`) vì chuẩn văn bản định nghĩa và hàng trăm file `(C)` đang mang · **tên hàm test** (`test_nhap_kho_boi_tin_cay…`) vì tên đó chính là câu mô tả ca kiểm, và các ca hồi quy trong `evals/dataset/` trỏ tới đúng tên đó qua field `checks:`. Một ngoại lệ về dạng: **đích Makefile** theo quy ước GNU (`all` · `install` · `clean` · `check` trộn danh từ với động từ) nên `make night`, `make adjacency`, `make standard` là hợp lệ.

Ba luật phụ: tên nói VIỆC chứ không nói công nghệ (`sync-meeting-notes` chứ không `fireflies-sync`; ngoại lệ là skill nhập từ ngoài giữ tên upstream) · cấm ẩn dụ (`deck-harness` là ca đã sửa) · cấm viết tắt (`write-job-post` chứ không `viet-jd`). Phép kiểm: `evals/deterministic/test_agents_skills.py` soi ký tự, layout, đuôi `-er` của agent, và danh sách động từ mở đầu hợp lệ cho `hooks/` với `gates/`; thêm động từ mới thì thêm vào danh sách đó, không đặt tên ngoài danh sách.

## Bảng lệnh

`make install` vật hóa vào vault · `make trace` gom vết + chấm · `make dashboard` / `make serve` xem khám nghiệm · `make eval` bộ đề máy · `make smoke` chạy thật mọi điểm vào CLI · `make learn` chưng vòng học · `make release` phát hành qua cổng (`YES=1` chỉ khi Giám đốc đã duyệt trước trong chat).
