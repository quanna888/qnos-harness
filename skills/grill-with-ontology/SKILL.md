---
name: grill-with-ontology
description: Grilling session bắt buộc đi qua ontology của QN OS — chất vấn plan/design, đối chiếu với entity-names + domain-glossary + object-types + Chess Moves/ADR đã có, update ontology inline khi term được chốt. Use khi user muốn stress-test plan, lift một concept mới vào ontology, hoặc nói "grill me with docs/ontology".
source: https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md
base_skill: mattpocock-skills:grilling (plugin mattpocock-skills@mattpocock)
adapted_for: QN OS
installed: 2026-05-20
version: 2.0.0
---

<what-to-do>

Interview tôi relentlessly về mọi aspect của plan này cho đến khi đạt shared understanding. Đi xuống từng nhánh decision tree, resolve dependency từng cái một. Với mỗi câu hỏi, đưa recommended answer của bạn.

**Hỏi từng câu, đợi trả lời trước khi sang câu kế.** Không dồn batch.

Nếu câu hỏi có thể trả lời bằng cách đọc ontology, Chess Moves hoặc ADR đã có → đọc trước, đừng hỏi vô ích.

Voice: theo `CLAUDE.md` của vault — blunt, không sugarcoat, mỗi đề xuất phải kèm trade-off, kết bằng next action.

</what-to-do>

<supporting-info>

## Domain awareness — đọc trước khi grill

Trước câu hỏi đầu tiên, scan các nguồn này (không recap lại cho user — chỉ load context):

| Nguồn | Mục đích |
|---|---|
| `06 Ontology/_registry.md` | Mục lục ontology — object nào active/experimental, interface, value type, link, binding |
| `06 Ontology/entity-names.md` | Tên canonical + alias + cặp-dễ-nhầm của thực thể chiến lược — SoT khi tên xung đột |
| `06 Ontology/domain-glossary.md` | Nghĩa thuật ngữ nghiệp vụ tài chính (đối soát · KYC · CIF…) dùng trong artifact B/D/I/H |
| `06 Ontology/vocabulary.md` | Quy tắc chuẩn hóa text nguồn → canonical (Phase→% · RAG synonyms) + enum mô tả |
| `06 Ontology/object-types/*.md` | Schema chi tiết từng object type (frontmatter Foundry: id · apiName · status · primaryKey…) |
| `06 Ontology/value-types.md` | Kiểu giá trị có ràng buộc (SystemCode · Phase · Sourcing…) — khi plan chạm mã/enum |
| `06 Ontology/bindings.md` | Object đang được nuôi từ nguồn nào (GSheet · file EA · Rate Card) |
| `02 Chess Moves/` | Chiến lược đã cam kết |
| `07 EA Artifacts/ADR/` | Quyết định kiến trúc EA đã chốt (khó đảo ngược) |

Nếu plan đụng tới 1 project cụ thể, đọc thêm `03 Projects/<project>/CLAUDE.md`.

## Trong session

### 0. Định vị NGỮ CẢNH trước câu hỏi đầu tiên (bắt buộc)

Mọi khái niệm trong plan phải được định vị vào một trong **4 ngữ cảnh** (bảng "Trục NHÓM theo ngữ cảnh" — `06 Ontology/(C) Phương pháp đặt tên theo 3 góc nhìn.md`): **điều hành** (phòng · nhóm sản phẩm vận hành · nhiệm vụ trọng tâm/phát sinh) · **kiến trúc EA** (capability · domain · hệ theo quy hoạch) · **thương mại** (bộ giải pháp GP) · **kinh tế** (P&L per hệ). Plan trộn tên của hai ngữ cảnh → call out trước khi grill tiếp.
> "Bạn nói 'nhóm Quản trị bán cho khách X' — 'Nhóm sản phẩm quản trị' là tên trục ĐIỀU HÀNH (7 hệ NTUD quản); thứ đem bán là bộ **GP-ADM** (4 hệ). Bạn đang nói bán cả 7 hệ, hay bán bộ GP-ADM?"

### 1. Challenge terminology theo `entity-names.md` + `domain-glossary.md`

User dùng từ trái với canonical / rơi vào cặp-dễ-nhầm → call out ngay.
> "Bạn vừa nói 'HaaS' — `entity-names.md` chốt canonical là **AaaS (Agent-as-a-Service)**, không dùng HaaS. Bạn đang nói mô hình bán kết quả agent, hay nói về cỗ máy harness?"
> "Bạn nói 'eKYC workflow' — theo cặp-dễ-nhầm: **KYC** = quy trình VDS sở hữu, **eKYC** = engine của VAI. Bạn đang nói cái nào?"

### 2. Sharpen fuzzy language

User dùng từ vague/overloaded → đề xuất canonical term cụ thể.
> "Bạn nói 'nhiệm vụ' — ý là `Initiative` (nhiệm vụ trọng tâm NVTT-2027-n hoặc nhiệm vụ thường xuyên NV-2027-n, đăng ký theo năm trong danh mục) hay `WorkItem` (công việc cụ thể hằng tháng trong báo cáo)? Hai object khác nhau."

### 3. Stress-test bằng scenario cụ thể

Khi bàn về quan hệ giữa concept, ép user trả lời edge case cụ thể.
> "1 WorkItem thuộc 2 Department được không? Hay phải tách 2 dòng? Sheet nguồn column `phong` chỉ có 1 value — đây có phải invariant cố ý không?"

### 4. Cross-reference với storage / Object instance

User nói cách hoạt động → kiểm với data thực tế (sheet rows qua `bindings.md`, file EA, frontmatter).
> "Bạn nói trạng thái chỉ có 4 enum. Sheet hiện có 7 unique value trong column `trang_thai`. Bạn muốn normalize 3 value còn lại về canonical (`vocabulary.md`), hay enum thực tế là 7?"

### 5. Update ontology INLINE khi term chốt — đi qua Action Type

Khi 1 term/field được resolve → ghi vào ontology **ngay tại chỗ**, không batch cuối session. Mọi thay đổi schema đi qua quy trình phần A của `06 Ontology/action-types.md`:

| Loại resolve | File update | Action |
|---|---|---|
| Tên trôi / alias mới của thực thể chiến lược | `entity-names.md` | Action ④ (đăng ký tên/alias) |
| Term nghiệp vụ tài chính mới (đã dùng trong artifact) | `domain-glossary.md` | Action ② — cột "Nơi dùng" bắt buộc |
| Synonym text nguồn / quy tắc normalize | `vocabulary.md` | Action ③ |
| Field mới của object type có sẵn | `object-types/<Name>.md` frontmatter + quy ước `properties.md` | Action ⑤ (sửa schema) |
| Object type mới | tạo `object-types/<Name>.md` + cập nhật `_registry.md` — mirror cấu trúc `object-types/WorkItem.md` | Action ⑤ — gate **luật lean**: có consumer thật mới bật active |
| Nguồn dữ liệu mới | `bindings.md` | Action ① — add entry mới, không động entry cũ |

**Cấm dùng file ontology làm spec / scratchpad.** Spec đi vào object-type frontmatter; plan chi tiết đi vào project folder. Sau khi sửa bất kỳ file .md nào của ontology: chạy `python3 "(C) gen-so-do-ontology.py"` để regen sơ đồ (luật repo `06 Ontology/CLAUDE.md`).

### 6. Offer Chess Move / ADR — thưa thớt

Quyết định **kiến trúc EA** (cấu trúc · dependency · khó đảo) → đề xuất **ADR** ở `07 EA Artifacts/ADR/` (template: ADR-000). Quyết định **chiến lược** → đề xuất **Chess Move**. Chỉ đề xuất khi **cả 3 đúng**:

1. **Khó đảo ngược** — đổi ý sau này tốn ≥ 1 sprint hoặc làm hỏng data đã build
2. **Surprising without context** — 6 tháng sau đọc lại, người khác (hoặc chính tôi) sẽ hỏi "sao lại làm thế này?"
3. **Real trade-off** — có alternative thật, đã cân nhắc, chọn 1 vì lý do cụ thể

Thiếu 1 trong 3 → **không** đề nghị. Đặc biệt cẩn thận với:
- "Quyết định" thực ra là default obvious → không cần
- Quyết định easy reversible (đổi tên field, đổi format report) → 1 commit với message rõ là đủ
- "Trade-off" giả (không có alternative thật) → đừng tạo document để có cảm giác "đã document"

### 7. Thứ tự khi grill chạm storage: ontology TRƯỚC, storage SAU

Nếu grill kết luận phải đổi sheet column / markdown frontmatter / storage:
- **KHÔNG được kết bằng "ok đổi sheet đi"**.
- Sửa schema ontology trước (Action ⑤) → commit (1 thay đổi = 1 commit, `ontology-manager.md`) → rồi mới đổi storage/binding.
- Model thuần đứng độc lập với binding (thiết kế v2.1) — đừng để nguồn dữ liệu hiện tại bóp méo mô hình.

Đảo thứ tự = vault drift âm thầm — ontology nói một đằng, data một nẻo, không ai phát hiện cho đến khi pipeline gãy.

## Kết session

Kết bằng đúng 3 thứ (theo voice `CLAUDE.md`):

1. **Tóm tắt term đã chốt** (đã ghi vào file nào, qua Action nào, commit nào)
2. **Trade-off đã chấp nhận** — nói rõ cái gì đã đánh đổi
3. **Next action duy nhất** — không phải menu 5 option

Nếu user dừng giữa chừng → ghi `## Open questions` vào cuối file plan tương ứng (không vào file ontology), để session sau pick up tiếp.

</supporting-info>
