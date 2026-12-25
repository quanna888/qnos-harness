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
5. **Thiết kế sống trong kho này, cạnh phần mã nó mô tả.** Cả sản phẩm: `docs/architecture.md`. Cơ chế chạy qua nhiều thư mục: `docs/<tên cơ chế>.md`. Một thư mục: `README.md` của thư mục đó. Một skill: `skills/<tên>/source/`. Đổi thiết kế thì sửa tài liệu trong cùng commit với mã. Ticket nằm ở `QN OS/tasks/<effort>/tickets/` của vault và chỉ giao việc; tài liệu và mã trong kho không trỏ sang ticket; ticket xong thì xóa.
6. **Ràng buộc ký tự của tên skill và agent** (dạng ngữ pháp ở điều 8): tên tiếng Anh, chữ thường và gạch ngang, tối đa 64 ký tự, không chứa từ khóa dành riêng `claude` / `anthropic`; trường `name:` phải trùng tên thư mục skill hoặc tên file agent. Từ khóa kích hoạt bằng tiếng Việt nằm ở `description:`, không nằm ở tên. Skill nhập từ GitHub giữ nguyên tên gốc và PHẢI khai `source:` hoặc `upstream:` trong frontmatter để máy phân biệt với skill tự viết.

7. **Tổ chức bên trong một skill** (bám khuôn thư mục của Anthropic, trang `platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices`, mục "Progressive disclosure patterns" và "Runtime environment"): gốc thư mục skill chỉ chứa `SKILL.md` và tài liệu kèm dạng markdown; **script chạy được (`.py` `.js` `.sh`) vào `scripts/`** · tài liệu tham chiếu dài vào `references/` · bộ xương chép-ra-rồi-sửa vào `templates/<tên-việc>/` · định nghĩa chuỗi bước vào `workflows/` · mẫu đã làm sạch (không số, không tên nội bộ) vào `samples/` · mẫu thật học được từ văn bản của Giám đốc (cặp câu Claude viết và Giám đốc sửa, bài học riêng của loại) vào `learned/`, thư mục này bị `.gitignore` chặn nên không bao giờ lên GitHub, nhưng vẫn được `make release` chép vào vault. Tên thư mục con phải nói đúng vai của thứ bên trong, cấm tên tự chế theo ẩn dụ (`deck-harness` là ca đã sửa). `SKILL.md` PHẢI khai mọi file kèm và khi nào dùng — file không được nhắc trong `SKILL.md` thì phiên sau coi như không tồn tại. Skill nhập từ ngoài giữ layout của bản gốc. Hai phép kiểm trong `evals/deterministic/test_agents_skills.py` chặn tên thư mục con lạ và script để lạc ở gốc.

8. **Dạng ngữ pháp của tên theo tầng.** Nguyên tắc gốc: dạng của tên do VAI của thứ đó quyết định. Cái được ra lệnh mang hình câu lệnh (động từ trước), cái làm việc mang hình người làm, cái được truy cập mang hình danh từ. Quy ước nghề: hàm và lệnh dùng động từ, lớp và dữ liệu dùng danh từ; riêng skill thì Anthropic cho ba dạng hợp lệ (`processing-pdfs` · `pdf-processing` · `process-pdfs`) nên repo này chọn dạng hành động làm mặc định.

| Tầng | Vai | Dạng tên | Ví dụ trong repo |
|---|---|---|---|
| `skills/` | Giám đốc gõ `/…`, tức đang ra lệnh | động từ + đối tượng, thêm `from-<nguồn>` khi cần nói đầu vào; động từ và đối tượng theo mục "Chọn động từ và đối tượng cho tên skill" ngay dưới bảng | `review-c-file` · `write-ops-report` · `build-slide-from-image` |
| `agents/` | Một người thợ được giao việc, đứng làm chủ ngữ | đối tượng + đuôi chỉ người làm (`-er`) | `report-writer` · `researcher` |
| `hooks/` (có trong `manifests/hooks.json`) | Máy tự thi hành khi có sự kiện, để chặn · nhắc · nạp · chấm | **động từ trước, bắt buộc** | `block_generated_file_edit` · `guard_agent_write_zone` · `warn_no_read_zone` · `check_session_end` · `catch_up_night_shift` · `load_instincts` |
| `gates/` | Chạy một phát để chấm một file | **động từ trước, bắt buộc** | `lint_document` · `lint_ea_artifact` |
| `llmops/` | Nơi chứa một khái niệm hoặc sinh ra một sổ; được truy cập chứ không được ra lệnh | danh từ khái niệm | `contract` · `standard_ledger` · `blind_spots` · `wikilink_adjacency` · `rule_matcher` |
| `rules/` | Được nạp theo phạm vi; người đọc cần biết nó nói về cái gì | tiền tố phạm vi + chủ đề dạng danh từ | `vault-c-file-standard` · `area-07-ea-artifacts` |

**Chọn động từ và đối tượng cho tên skill.** Căn cứ: phân loại theo mặt (khóa `faceted-classification` trong `06 Ontology/foundations.md` của vault) áp lên ba mặt tổ chức mọi việc của harness (Hoạt động chọn đồ thị, Sản phẩm chọn khuôn, Lĩnh vực chọn ngữ cảnh; định nghĩa ở `QN OS/tasks/to-chuc-harness-sau-tang/assets/thiet-ke-sau-tang.md`, mục "Ba mặt tổ chức mọi việc"). Tên skill tự viết không có ngoại lệ; skill nhập từ ngoài giữ tên gốc theo điều 6 và máy nhận ra chúng qua trường `source:` hoặc `upstream:`.

1. Động từ nói hoạt động. Mỗi hoạt động có một bộ động từ đóng, một động từ chỉ thuộc một hoạt động. Thêm động từ thì thêm vào bảng dưới và vào `DONG_TU_SKILL` của phép kiểm, không đặt tên ngoài bảng.
2. Đối tượng đặt đúng tầng mà đồ thị phục vụ. Đồ thị chạy mọi loại của một sản phẩm thì đối tượng gọi theo sản phẩm; đồ thị chỉ chạy một loại thì gọi theo loại. Khi một loại được nhập vào đồ thị chung thành khuôn, skill riêng của loại đó bị bỏ, không giữ song song.
3. Mỗi chữ đối tượng chỉ đúng một thứ. Nghĩa của từng chữ ghi ở bảng đối tượng dưới đây; dùng chữ mới thì thêm dòng trước.

| Hoạt động | Động từ | Skill đang dùng |
|---|---|---|
| Tạo mới | `write` (văn bản), `build` (slide và bộ slide) | `write-document` · `write-ea-artifact` · `write-repo-docs` · `write-agent-rules` · `build-deck` · `build-slide-from-image` |
| Sửa theo góp ý | `revise` | `revise-from-feedback` |
| Soát và kiểm | `review` | `review-c-file` |
| Nghiên cứu | `research` | `research-technology` |
| Lấy nguồn | `fetch` | `fetch-web-page` |
| Theo dõi định kỳ | `track` | `track-work-progress` · `track-signals` |
| Tìm hiểu | `explain` | `explain-concept` |
| Hỗ trợ quyết định | `solve`, `grill`, `present` | `solve-problem` · `present-options` |
| Đồng bộ dữ liệu | `sync` | `sync-action-items` · `sync-meeting-notes` |
| Cải tiến bộ công cụ | `improve` | `improve-harness` |
| Điều phối (hạ tầng nối các đồ thị, không phải một hoạt động) | `run`, `route` | `run-workflow` |

| Chữ đối tượng | Chỉ thứ gì |
|---|---|
| `document` | Văn bản gửi người đọc, một sản phẩm gồm nhiều loại (tờ trình, báo cáo…) |
| `c-file` | File mang tiền tố `(C)` của vault, chịu chuẩn ở `vault-c-file-standard` |
| `ea-artifact` | Một artifact kiến trúc doanh nghiệp trong `07 EA Artifacts/` |
| `deck`, `slide` | Bộ slide nhiều trang; một trang slide |
| `work-progress` | Tiến độ nhiệm vụ và công việc của Trung tâm |
| `signals` | Tín hiệu từ email, chat, meeting note cần Giám đốc biết |
| `technology` | Một sản phẩm hoặc một công nghệ được nghiên cứu |
| `web-page` | Một trang web có đường link, lấy về thành file Markdown |
| `concept` | Một khái niệm, cơ chế, khung hay đoạn tài liệu Giám đốc đang tìm hiểu, đáp án đã có sẵn trong nguồn |
| `problem` | Một vấn đề công việc khó, mới hoặc đang kẹt, chưa có lời giải |
| `options` | Các phương án đã có, cần trình để Giám đốc chọn |
| `action-items` | Danh sách việc cần làm rút từ tín hiệu, đồng bộ hai chiều với vault |
| `meeting-notes` | Biên bản họp do công cụ ghi họp sinh ra |
| `workflow` | Một chuỗi skill khai bằng YAML trong `workflows/` |
| `harness` | Bộ công cụ trong repo này: skill, luật, hook, cổng kiểm, máy chấm |
| Tên một loại văn bản chưa nhập vào `write-document` (`repo-docs`, `agent-rules`) | Đúng loại đó, khi skill chỉ chạy một loại. Loại đã nhập vào `write-document` thành gói khuôn thì không có skill riêng |

Luật này áp cả **bên trong mã**: tên hàm, biến, hằng số, cờ dòng lệnh, khóa dữ liệu trong vết và trong sổ, và giá trị enum mà máy đọc (`pass` · `violations` · `not_applicable` · `pending_judge` · `alive` · `off` · `manual` · `trace` · `transcript`) đều bằng tiếng Anh. Bốn thứ CỐ Ý giữ tiếng Việt: **nhãn hiển thị cho người** trong báo cáo và dashboard (`'ĐẠT'`, `'VI PHẠM'`) · **văn xuôi** trong docstring, ghi chú, tài liệu · **field frontmatter của vault** (`loai:`, `objective:`) vì chuẩn văn bản định nghĩa và hàng trăm file `(C)` đang mang · **tên hàm test** (`test_nhap_kho_boi_tin_cay…`) vì tên đó chính là câu mô tả ca kiểm, và các ca hồi quy trong `evals/dataset/` trỏ tới đúng tên đó qua field `checks:`. Một ngoại lệ về dạng: **đích Makefile** theo quy ước GNU (`all` · `install` · `clean` · `check` trộn danh từ với động từ) nên `make night`, `make adjacency`, `make standard` là hợp lệ.

Ba luật phụ: tên nói VIỆC chứ không nói công nghệ (`sync-meeting-notes` chứ không `fireflies-sync`; ngoại lệ là skill nhập từ ngoài giữ tên upstream) · cấm ẩn dụ (`deck-harness` là ca đã sửa) · cấm viết tắt (`write-repo-docs` chứ không `viet-readme`). Phép kiểm: `evals/deterministic/test_agents_skills.py` soi ký tự, layout, đuôi `-er` của agent, và danh sách động từ mở đầu hợp lệ cho `hooks/` với `gates/`; thêm động từ mới thì thêm vào danh sách đó, không đặt tên ngoài danh sách.

9. **Một việc, một cách làm.** Một hoạt động trên một sản phẩm chỉ có một cách làm. Trước khi tạo skill, chế độ, script hay luồng mới, chạy skill `improve-harness`: lập bảng mọi thứ đang làm cùng việc, mỗi dòng ghi gỡ, nhập vào cách mới, hoặc giữ kèm lý do là việc khác; Giám đốc duyệt bảng rồi mới sửa, và chưa xử lý hết bảng thì chưa báo xong. Muốn làm thêm một loại hay một đầu vào cho hoạt động đã có skill thì mở rộng skill đó bằng chế độ hoặc gói khuôn. Phép kiểm `test_skill_tu_viet_khong_trung_viec` trong `evals/deterministic/test_agents_skills.py` chặn hai ca lộ: đối tượng chưa đăng ký ở bảng đối tượng, và skill thứ hai cho một hoạt động đã có skill phủ mọi sản phẩm. Trùng việc dưới hai tên khác nhau thì máy không bắt được; bảng của `improve-harness` là lớp chặn chính.

10. **Tên của sản phẩm này là "QN OS Harness".** Cách gọi dài trong văn bản là "harness vận hành vault QN OS"; tên kỹ thuật của kho là `qnos-harness`. Khi nhắc nó trong tài liệu của vault, luôn kèm định ngữ "của vault", vì ontology của vault đã đăng ký các thực thể khác cùng mang chữ harness. Không đăng ký QN OS Harness vào `06 Ontology/entity-names.md` của vault: nó là công cụ của vault, và luật bốn cửa của file đó đòi phải có vết nhầm thật. Mở lại việc đăng ký khi tìm được vết: một file trong vault dùng sai tên, hoặc một phiên bị sửa vì nhầm hai vật.

11. **Đổi hành vi harness thì sửa kho này rồi phát hành.** Luật, hook, agent, skill sửa ở đây và đi vào vault qua `make release`. Sửa tay bản trong `QN OS/.claude/` sẽ bị hook chặn vì file mang `generated_from:`.

## Bảng lệnh

`make install` vật hóa vào vault · `make jobs` gom hồ sơ việc và kết luận · `make sheet` dựng trang phiếu tuần · `make tables` in năm bảng chạy khi cần · `make eval` bộ đề máy · `make smoke` chạy thật mọi điểm vào CLI · `make learn` chưng vòng học · `make handbook` sinh cẩm nang từ mã · `make release` phát hành qua cổng (`YES=1` chỉ khi Giám đốc đã duyệt trước trong chat).
