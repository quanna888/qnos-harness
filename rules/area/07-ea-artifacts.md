---
paths:
  - "07 EA Artifacts/**"
objective: "Luật delta vùng 07 EA Artifacts — bản gốc ở qnos-harness, gate nạp theo paths"
---

# EA Artifacts — TTCN · Context & Governance

Bộ Enterprise Architecture (EA) của **TTCN (Trung tâm Công nghệ)**. File này = **nguyên tắc + ranh giới + quy trình** để xây / thiết kế / quản lý EA nhất quán. **Đọc trước khi sửa bất kỳ artifact nào.** Mục lục nội dung chi tiết: [[(C) 00 — EA Artifacts Index]].

## 1. Chủ thể & bối cảnh

- **Chủ thể EA = TTCN** — profit-center thuộc **VDS** (Tổng Công ty Dịch vụ Tài chính số Viettel), **chưa hạch toán độc lập** → mọi sản phẩm/dịch vụ bán ra ngoài **đi qua VDS** (VDS đứng tên pháp nhân; TTCN ăn P&L qua giá chuyển giao nội bộ).
- **Khách hàng = mọi thị trường ngang hàng:** VDS / Việt Nam (khách nội bộ đầu tiên, nơi xây nhiều nhất) · công ty thị trường nước ngoài · tổ chức tài chính khác. Không thị trường nào là "nền tham chiếu" đặc biệt.
- **KHÔNG dùng mô hình hai lớp** (Nền Việt Nam / Go-Global / nhãn 🌍). Năng lực đa-thị-trường (đa-khách-thuê · đa tiền tệ · local rails · localization) = **năng lực bình thường trong roadmap chung**, gắn màu theo mức đã xây — không tách lớp.

## 2. Phong cách viết (BẮT BUỘC) — "no time-sensitive info"

- KHÔNG ngày tháng · audit / lịch sử / changelog · "đã sửa" / "trước là X nay Y" / "re-based" / "duyệt ngày…" · lý-do-lỗi.
- Chỉ phát biểu kiến trúc **ĐANG đúng**, sạch. Lịch sử & lý do quyết định → **ADR** (mục 9); việc-phải-làm → **`_Backlog.md`**.
- Artifact KHÔNG chứa "Việc cần làm" / `TODO` / ghi chú "cần verify" / trạng thái làm việc — mọi việc dồn về `_Backlog.md`.
- KHÔNG số liệu vận hành trôi nhanh trong capability map (headcount · số sản phẩm · man-month · mục tiêu quý) — capability phát biểu điều ổn định; con số sống ở dashboard / báo cáo tháng của project.
- Dùng **"Bank"** (generic), KHÔNG viết tên riêng của một ngân hàng khách hàng cụ thể.
- Trạng thái màu (current-state — được phép, không phải time-sensitive): 🟢 đang chạy · 🟨 đang xây / còn phần · 🟥 chưa có. **Màu CHỈ dành cho build-status này** — các trục phân loại khác ghi bằng **CHỮ**, không dùng màu: ownership (own / partner / ref) · tenancy (Core / Configurable / Market-local) · residency (in-country / config / aggregate).

## 3. Business capability (B) vs IT capability (C) — ranh giới cốt lõi

- **B = business capability** = "tổ chức **LÀM ĐƯỢC GÌ**" (ổn định, độc lập công nghệ).
- **C = IT capability** = "IT làm **BẰNG CÁCH NÀO**" (nền tảng / tooling kỹ thuật).
- **Quy tắc phân loại:** outcome là **dịch vụ / quản trị nghiệp vụ** → B; outcome là **xây / vận hành nền tảng kỹ thuật** → C.
- Các ca đã chốt (rationale ở ADR): moat tách hai tầng — tri thức = B Trụ 4.1, Nhà máy AI/knowledge-graph = C ([[ADR/ADR-006 — Moat tách hai tầng business và IT|ADR-006]]) · rev-share = business model B Trụ 1.1, metering engine = C #11 ([[ADR/ADR-010 — Rev-share outcome-based, metering là IT hỗ trợ|ADR-010]]) · ITSM (quản trị dịch vụ IT) = B Trụ 4.1, nền tảng kỹ thuật = C #14/#15.
- **C gắn nhãn vai** cho từng L0 (chữ, không màu): `Nội bộ` (TTCN tự vận hành) · `Sản phẩm` (TTCN xây trong giải pháp bán) · `Target-bank` (đích theo khung Bank, chưa có sản phẩm — [[ADR/ADR-003 — Giữ full banking capability map làm target|ADR-003]]).

## 4. Cấu trúc B — 4 trụ (bám khung Bank · L0 → L1 → L2 → L3)

- **Trụ 1 — Định hướng tổ chức:** quản trị · tài chính · rủi ro & tuân thủ của chính TTCN.
- **Trụ 2 — Kênh bán hàng & trải nghiệm khách hàng:** TTCN tự tiếp cận · bán · giao · chăm khách của mình (bán qua VDS).
- **Trụ 3 — Sản phẩm & dịch vụ lõi = Năng lực domain của TTCN** (*domain giỏi → sản phẩm tốt*). 6 khối: 3.1 Core products & services · 3.2 Product management · 3.3 Cross products & services · 3.4 Party management · 3.5 Sales and marketing · 3.6 Distribution channel. **L2 = NĂNG LỰC (capability)** — phát biểu "làm được gì", KHÔNG liệt kê hệ thống; hệ thống hiện thực hóa chỉ **tham chiếu qua ID của D**. **KHÔNG bóc L3 trong B** — điểm khác biệt (Key) của sản phẩm ghi ở artifact **I** ([[ADR/ADR-011 — Tách bản đồ Sản phẩm ↔ Năng lực khách hàng|ADR-011]]).
- **Trụ 4 — Chức năng hỗ trợ:** 4.1 Enterprise support (bám Bank) + bổ sung TTCN: 4.2 HCM · 4.3 Quản trị sản phẩm `(năng lực)` · 4.4 Quản lý đối tượng `(năng lực)`.

## 5. Cấu trúc C — 15 L0 → ~70 L1

Bám khung Bank IT capability map (15 L0). L2 bóc **on-demand**. Nguồn cung mỗi năng lực: **🔨 Build** (differentiator) · **🛒 Buy** (commoditized) · **🤝 Partner** (đấu nối / tuân thủ).

## 6. Quy ước quan trọng (hay nhầm)

- **Capability ≠ Function:** capability map KHÔNG tách chức năng (nạp / rút / QR…) thành capability riêng — chức năng thuộc **A (Process Map)** / **D (Applications Map)**. Nêu chuỗi chức năng làm **phạm vi** bên trong MỘT phát biểu năng lực (vd "Xử lý thanh toán & chuyển tiền: nạp · rút · chuyển…") là **hợp lệ**.
- **Năng lực khác biệt (differentiator)** của sản phẩm (Prahalad–Hamel core competence): ghi ở cột **Key** của artifact **I — Bản đồ Sản phẩm ↔ Năng lực khách hàng**, KHÔNG bóc thành L3 trong B — key là thuộc tính của *sản phẩm trong quan hệ với khách*, không phải của capability map nội bộ.
- **Trùng tên khác nghĩa:** `(sản phẩm)` ở Trụ 3 (hệ phần mềm) vs `(năng lực)` ở Trụ 4 (năng lực quản trị) — vd Product management, Party management.
- **Nhãn `VDS→TTCN`:** năng lực VDS đang làm, về TTCN khi tách độc lập (vd General accounting, Treasury). *(Chủ thể — [[ADR/ADR-001 — Chủ thể EA là TTCN|ADR-001]].)*
- **Moat tách tầng:** tri thức tài chính (nội dung) = B Trụ 4.1 · nhà máy AI / MLOps / tooling (kỹ thuật) = C. *([[ADR/ADR-006 — Moat tách hai tầng business và IT|ADR-006]])*
- **Liên kết chéo:** D → C → B → A. Giữ tên capability nhất quán giữa các file.
- **Trục / thang chiến lược: tra tầng chiến lược TRƯỚC khi định nghĩa.** Trước khi đặt bất kỳ trục hay thang nào trong artifact (phase · tier · phân loại khách · nấc trưởng thành…), grep tầng chiến lược tìm mô hình đã chốt: `02 Chess Moves (Long-Term Planning)/`, các file tham luận trong `00 Notes/01 Working/Chiến lược 5 năm TTCN 2026–2030/`, file mẹ chiến lược. Chỉ tự đặt khi chắc chắn chưa tồn tại. Khi tầng chiến lược và EA lệch nhau thì **tầng chiến lược thắng** — sửa EA theo, không sửa ngược.

## 7. Nguồn dữ liệu (source of truth)

- **SoT hệ thống + danh mục Bộ giải pháp (canonical) = [[(C) D — Applications Map]]** — D giữ danh sách hệ thống (= sản phẩm hiện hữu), danh mục Bộ giải pháp (mã `GP-XXX`) và là nơi **cấp mã ID** theo quy tắc cấp mã ghi trong D ([[ADR/ADR-017 — Mã định danh và danh mục Bộ giải pháp sống ở D|ADR-017]]). Mọi bảng khác (Product Master P&L, danh mục theo domain, artifact I) follow D, join qua cột ID / mã GP. Lăng kính P&L: [[(C) Product master + phân loại]].
- **Artifact I** follow D (danh mục sản phẩm) + follow H (tên slot năng lực khách); cột Key & Phase do Giám đốc chốt từng dòng.
- Tên thực thể (canonical + alias): `QN OS/06 Ontology/entity-names.md`.
- **SoT định nghĩa slot to-be Bank = [[(C) H — To-be Bank System Landscape]]** (mục "Định nghĩa hệ thống (glossary)"). Gap Map và mọi bản chiếu theo slot KHÔNG chép cột định nghĩa — chỉ trỏ về H.
- **Bộ `TTCN To-be/` = danh mục sản phẩm TTCN ở trạng thái ĐÍCH** ([[ADR/ADR-028 — Danh mục sản phẩm to-be tách khỏi as-is|ADR-028]]): bốn bản đồ as-is (B · C · D · I) giữ nguyên vai hiện trạng — **CẤM sửa as-is theo to-be**; file to-be chỉ ghi delta và trỏ nguồn, không chép nội dung as-is. Trình tự làm việc của bộ: **to-be → phân tích gap → mục tiêu → action**; nâng một phát biểu as-is theo to-be là quyết định của Giám đốc ở bước mục tiêu, không xảy ra tự động.
- **Nội dung sống một nơi** ([[ADR/ADR-016 — Nội dung sống một nơi, Index live bằng Dataview|ADR-016]]): objective mỗi artifact sống ở frontmatter `objective:` của chính file đó — Index render bảng bằng Dataview query, KHÔNG chép tay. Thân file KHÔNG dùng `= this.objective` — mở đầu bằng 3 câu cho người theo chuẩn văn bản (luật `vault-c-file-standard.md` trong `QN OS/.claude/rules/`); câu "File này là gì" trùng nội dung với `objective:`, sửa một nơi thì sửa nơi kia. Định nghĩa khái niệm (năng lực, sản phẩm…) sống duy nhất ở `QN OS/06 Ontology/` — nơi khác wikilink sang, không chép văn bản.

- **Bộ ba file của repo** (chuẩn vault — luật `vault-source-of-truth-roles.md`): Index = `(C) 00 — EA Artifacts Index.md` (truy vấn frontmatter `objective:`) · README.md = định hướng · CLAUDE.md = file này. Frontmatter contract của artifact: `objective:` + `status:` + `loai:` (chuẩn văn bản).

## 8. Quy trình xây / sửa EA

- **Bám khung Bank** làm frame, dùng **đúng tên gốc EA**. Khi cần cấu trúc chuẩn mà chưa chắc → xin **ảnh Bank reference**, KHÔNG bịa tên. *([[ADR/ADR-002 — Bám khung Bank 7 artifact|ADR-002]])*
- Làm việc với Giám đốc: **đi từng dòng để chốt khung trước**, rồi mới bóc chi tiết.
- File `(C)` do Claude sinh; mapping đơn vị / phòng cần Giám đốc duyệt.
- Chi tiết thiết kế/kỹ thuật thay đổi nhanh (vd RAG vs Agentic Search, format skill.md) → **để sau**, không nhét vào EA core.

**Tra trước khi viết** (máy chấm đọc khối này — quy ước ở luật `vault-c-file-standard.md` trong `QN OS/.claude/rules/`):

<!-- tra-truoc-viet:start -->
| Ghi vào | Phải tra trước trong cùng lượt |
|---|---|
| `07 EA Artifacts/` | `07 EA Artifacts/(C) D — Applications Map.md` + `06 Ontology/entity-names.md` |
<!-- tra-truoc-viet:end -->


## 9. ADR & Backlog — lịch sử và việc-phải-làm sống ở đâu

- **`ADR/`** = sổ quyết định kiến trúc. Quyết định vào ADR khi đạt **cả 2 tiêu chí**: (1) architecturally significant — ảnh hưởng cấu trúc / đặc tính phi chức năng / dependency / interface / kỹ thuật xây dựng; (2) khó đảo ngược. Template + luật bất biến/supersede: [[ADR/ADR-000 — Template & tiêu chí]].
- **ADR được phép có ngày tháng & status** — ngoại lệ chủ đích của luật phong-cách-sạch (mục 2); luật đó áp cho artifact trạng-thái.
- Artifact cần nêu rationale → **trỏ số ADR**, không chép lại quyết định (tránh trùng lặp, tránh lệch). Chiều ngược cũng cấm: artifact không viện ADR làm **luật** — quyết định trong ADR muốn điều khiển cách viết/sửa EA thì phần luật phải nằm trong mục tương ứng của file này (luật vault số 4 trong `vault-source-of-truth-roles.md`).
- **`_Backlog.md`** = nơi duy nhất chứa việc-phải-làm của bộ EA. Artifact không chứa TODO.
