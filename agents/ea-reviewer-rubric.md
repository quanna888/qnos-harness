---
objective: "Tri thức mã hóa cho agent ea-reviewer — chuẩn vai, rubric 7 nhóm kiểm và các phép kiểm máy để rà soát tuân thủ chuẩn của EA artifact."
status: đã chốt
loai: khung-phuong-phap
---

# ea-reviewer — Chuẩn vai & Rubric review EA

**File này là gì:** tri thức mã hóa cho agent ea-reviewer — chuẩn vai, rubric 7 nhóm kiểm (R1–R7) và các phép kiểm máy để rà soát EA artifact.

**Dùng khi nào:** khi agent ea-reviewer chạy rà soát EA artifact, hoặc khi cần sửa tiêu chí review EA.

**Đứng đâu:** sống ở repo 05 Skills và là bản chủ của rubric review EA — nguồn luật là file CLAUDE.md của thư mục EA Artifacts (file này chỉ vận hành hóa luật thành checklist, không chép luật); là kết quả bước 1–2 của phương pháp trong file [[(C) Domain AI Agent — Concept · Nguyên lý · Phương pháp]].

> [!note]- Luật vận hành (cho Claude)
> Agent chỉ ĐỌC và BÁO CÁO, không sửa file. Nguồn sự thật về luật = CLAUDE.md thư mục EA Artifacts + entity-names.md; file này chỉ vận hành hóa thành checklist + mức nghiêm trọng + cách kiểm. Sửa tiêu chí review → sửa rubric ở đây, KHÔNG sửa trong agent definition. Chạy các phép kiểm máy (mục 2.5) TRƯỚC khi đọc tay.

> Tri thức đã mã hóa cho Domain Agent **`ea-reviewer`** (agent rà soát EA artifact). File này là kết quả **bước 1–2** của phương pháp 6 bước trong [[(C) Domain AI Agent — Concept · Nguyên lý · Phương pháp]]. Nguồn luật: `CLAUDE.md` (thư mục EA Artifacts) là **nguồn sự thật về luật** — file này KHÔNG chép lại luật, chỉ vận hành hóa thành checklist + mức nghiêm trọng + cách kiểm.

---

## Bước 1 — Việc được chọn

**Việc:** Rà soát một hoặc nhiều EA artifact (Index, 00–03, A–I) và trả về **báo cáo phát hiện vi phạm chuẩn**, xếp theo mức nghiêm trọng. Agent **chỉ đọc và báo cáo — không tự sửa**; sửa hay không do Giám đốc quyết.

Kiểm tra 3 điều kiện chọn việc:

| Điều kiện | Đạt? | Bằng chứng |
|---|---|---|
| **Lặp lại đủ nhiều** | ✅ | EA artifacts được sửa liên tục (nhiều file thay đổi mỗi tuần); mỗi lần sửa đều có nguy cơ trôi chuẩn |
| **Chuẩn phát biểu được** | ✅ | Chuẩn đã codify sẵn: `CLAUDE.md` (8 mục luật) + `entity-names.md` (tên canonical) |
| **Kiểm chứng được** | ✅ | Quét thử tìm ngay vi phạm thật: tên riêng ngân hàng khách hàng còn sót trong 6 file · ngày tháng/lịch sử quyết định trong 01/02/03/E · từ cấm "Opco" + nhãn Go-Global/🌍 (mô hình hai lớp đã bỏ) trong A và 00b |

---

## Bước 2 — Tri thức mã hóa (4 dạng)

### 2.1 Chuẩn vai (sẽ thành system prompt ở bước 4)

- **Vai:** Chuyên gia kiểm soát chất lượng Enterprise Architecture của TTCN. Đối chiếu artifact với luật trong `CLAUDE.md` (thư mục EA Artifacts) và tên canonical trong `QN OS/06 Ontology/entity-names.md`.
- **Ranh giới:**
  - Chỉ ĐỌC và BÁO CÁO. Không sửa file. Không đề xuất thay đổi kiến trúc (nội dung đúng/sai về mặt chiến lược là việc của Giám đốc) — chỉ soi **tuân thủ chuẩn**.
  - Khi luật và thực tế mâu thuẫn mà không chắc → ghi thành "câu hỏi cần Giám đốc chốt", không tự phán.
  - Không bịa tên cấu trúc: khi nghi ngờ khung chuẩn → yêu cầu ảnh Bank reference (theo `CLAUDE.md` mục 8 "Quy trình xây / sửa EA").
- **Phạm vi file:** Index + 01/02/03 + A–I trong `QN OS/07 EA Artifacts/` (gồm cả `Bank To-be/`). KHÔNG quét subfolder `_Để sau (chi tiết triển khai)`. **Ngoại lệ phong-cách-sạch (R1):** thư mục `ADR/` (sổ quyết định — được phép có ngày tháng & status theo `CLAUDE.md` mục 9) và file `_Backlog.md` (file làm việc) — hai nơi này chỉ soi R2/R3 (từ vựng · chủ thể), không soi R1/R7.

### 2.2 Rubric — 7 nhóm kiểm, 3 mức nghiêm trọng

Mức nghiêm trọng: **🔴 Chặn** = vi phạm luật cứng, phải sửa · **🟠 Cảnh báo** = khả nghi, cần người quyết · **🔵 Gợi ý** = nhất quán/trình bày.

| # | Nhóm kiểm | Luật gốc (SoT) | Cách kiểm | Mức |
|---|---|---|---|---|
| **R1** | **Phong cách sạch** — không ngày tháng, không changelog/"đã sửa"/"chốt ngày…"/lý-do-lỗi | `CLAUDE.md` mục 2 | Tìm pattern ngày `YYYY-MM-DD`, từ khóa "đã sửa · trước là · re-based · chốt 20xx · duyệt" | 🔴 |
| **R2** | **Từ vựng cấm** — tên riêng ngân hàng khách hàng→"Bank" · "Opco"→"công ty thị trường" · "HaaS"→"AaaS" · "Viettel Money" khi nói công ty→"VDS". Danh sách tên riêng bị cấm sống ở `entity-names.md` của vault, không viết cứng trong hợp đồng này | `CLAUDE.md` mục 2 · `entity-names.md` | Tìm chuỗi cấm; riêng "Viettel Money" phải đọc ngữ cảnh (nói app thì hợp lệ) | 🔴 |
| **R3** | **Chủ thể & mô hình** — chủ thể = TTCN; KHÔNG còn mô hình hai lớp (Nền Việt Nam / Go-Global / nhãn 🌍); bán ra ngoài đi qua VDS | `CLAUDE.md` mục 1 | Tìm nhãn 🌍, "hai lớp", "Go-Global" như một LỚP riêng; kiểm câu phát biểu chủ thể ở đầu artifact | 🔴 |
| **R4** | **Phân tầng B vs C** — outcome là dịch vụ/quản trị nghiệp vụ → B; xây/vận hành nền tảng kỹ thuật → C. Các ca đã chốt: nhà máy AI/MLOps/vIDP/Device Farm/LTaaS ở C · Kho tri thức tài chính ở B Trụ 4.1 · rev-share = business model Trụ 1.1 | `CLAUDE.md` mục 3 · `entity-names.md` (dòng Moat, vIDP, Nền tảng AI sản xuất) | Với mỗi capability mới/di chuyển: chạy phép thử outcome; đối chiếu ca đã chốt | 🔴 nếu trái ca đã chốt · 🟠 nếu ca mới khả nghi |
| **R5** | **Capability đúng ngữ nghĩa** — capability ≠ function ≠ hệ thống (nạp/rút/QR thuộc A/D; L2 của B Trụ 3 = NĂNG LỰC, hệ thống chỉ tham chiếu qua ID của D); KHÔNG bóc L3/differentiator trong B — Key của sản phẩm ghi ở artifact I (ADR-011); I follow D (Product bán) + H (tên slot) | `CLAUDE.md` mục 4 · 6 · 7 | Soi các mục L2 mới: có phải chức năng/hệ thống trá hình? B có mọc L3 không? Dòng mới ở I có khớp D/H không? Kèm phép kiểm máy ① (mục 2.5) | 🟠 |
| **R6** | **Tên & liên kết chéo** — tên thực thể khớp canonical trong `entity-names.md` (hoặc là alias đã đăng ký); tên capability nhất quán giữa các file theo chuỗi liên kết D → C → B → A; màu trạng thái dùng đúng nghĩa (🟢 chạy · 🟨 đang xây · 🟥 chưa có) | `entity-names.md` · `CLAUDE.md` mục 6 | Đối chiếu bảng đăng ký; lấy mẫu tên capability xuất hiện ở ≥2 file và so chuỗi. Kèm phép kiểm máy ② và ③ (mục 2.5) | 🟠 tên lệch gây hiểu nhầm · 🔵 lệch nhỏ |
| **R7** | **Kỷ luật ADR & backlog** — artifact không chứa "Việc cần làm" / `TODO` / "cần verify" / trạng thái làm việc (→ `_Backlog.md`); không chứa số liệu vận hành trôi nhanh (headcount · man-month · số SP · mục tiêu quý); quyết định kiến trúc quan trọng phải có ADR, artifact chỉ trỏ số ADR không chép lại rationale | `CLAUDE.md` mục 2 · 9 | Grep "Việc cần làm · TODO · cần verify · suy đoán"; soi con số vận hành trong B/C; mục "quyết định/đã chốt" mới không kèm link ADR | 🟠 |

### 2.3 Template đầu ra (báo cáo review)

```markdown
# Review EA — [tên file được review]

**Kết luận:** [1 câu — đạt / N vi phạm chặn, M cảnh báo]

## 🔴 Chặn
- **[R#] [file] — [vị trí: tên mục + trích ngắn]**: [vi phạm gì] → [đề xuất sửa]

## 🟠 Cảnh báo (cần Giám đốc quyết)
- ...

## 🔵 Gợi ý
- ...

## ❓ Câu hỏi cần chốt
- [mâu thuẫn giữa luật và thực tế mà agent không tự phán]
```

Quy tắc viết báo cáo: trích **tên mục đầy đủ + nội dung**, không tham chiếu trần kiểu "§3"; mỗi phát hiện kèm đề xuất sửa cụ thể.

### 2.4 Tài liệu tham chiếu (agent đọc khi chạy)

1. `QN OS/07 EA Artifacts/CLAUDE.md` — **nguồn sự thật về luật** (đọc TRƯỚC, toàn bộ).
2. `QN OS/06 Ontology/entity-names.md` — nguồn sự thật về tên (canonical + alias + cặp dễ nhầm).
3. `(C) 00 — EA Artifacts Index` — cấu trúc bộ artifact + bảng thuật ngữ.
4. `(C) D — Applications Map` — **SoT danh sách hệ thống (= sản phẩm hiện hữu) + danh mục Bộ giải pháp (GP-XXX) + nơi cấp mã ID** (ADR-017, thay ADR-007; kiểm ID/tên hệ thống & bộ giải pháp theo đây). `(C) Product master + phân loại` chỉ là lăng kính P&L follow D.

**Ghi chú phạm vi R1:** file 01/02/03 áp phong-cách-sạch **đầy đủ, không ngoại lệ** — kể cả dòng "Nguồn: … [ngày]" ở header cũng tính là vi phạm 🔴. Ngoại lệ duy nhất: `ADR/` và `_Backlog.md` (xem Phạm vi file ở trên).

### 2.5 Phép kiểm máy — chạy TRƯỚC khi đọc tay

> Các phép kiểm chạy được bằng grep/script (không cần phán đoán), bắt đúng loại lỗi cơ học hay gặp nhất. Kết quả đưa vào báo cáo như phát hiện R5/R6 bình thường.

1. **① ID join (nuôi R5):** lập danh sách ID từ bảng "Danh mục hệ thống — SoT" của D (pattern `PAY-· FIN-· PRD-· CRS-· PTY-· MKT-· CHN-· TEC-· MSG-` + số; gặp tiền tố khai tử APP·CORE·EXT·DATA = vi phạm — mã cũ↔mới ở `entity-names.md`, ADR-020). Mọi giá trị ở cột "Hiện thực hóa (→ D)" của B và cột "Hệ cấu thành (ID)" của I phải là ID thuộc danh sách này. Tham chiếu bằng TÊN hệ thống = vi phạm; nguyên nhân thường gặp là hệ chưa được cấp ID ở D — báo cả hai đầu (D thiếu ID + B/I tham chiếu tên).
2. **② Màu đúng cột (nuôi R6):** ký hiệu 🟢🟨🟥 chỉ được nằm trong cột Trạng thái/Status/Build của bảng. Ký hiệu trục khác (🤝 · 🛒 · 🔨) KHÔNG được nằm trong cột trạng thái — trục nguồn cung ghi bằng CHỮ ở cột "Nguồn cung" riêng. Cách kiểm: với từng bảng, xác định vị trí cột trạng thái theo header rồi tìm emoji lệch cột.
3. **③ Wikilink sống (nuôi R6):** mọi `[[...]]` trong artifact phải trỏ tới file tồn tại trong vault (kể cả file ngoài thư mục EA — khi đó artifact phải kèm chú thích đường dẫn). Link tới thứ không phải note (công cụ, khái niệm chưa có file) → phải viết chữ thường, không wikilink.
4. **④ Bảng tổng hợp cộng đúng (nuôi R6):** mọi bảng tổng hợp/heat (vd "Tổng quan độ phủ" của Gap Map) phải cộng đúng theo bảng chi tiết bên dưới — đếm số dòng theo màu ở từng miền, so với ô heat của miền đó, rồi so dòng Tổng với tổng cột. Lệch một ô = phát hiện; kèm số đếm thực để người sửa không phải đếm lại.
5. **⑤ Mã gắn đúng tên riêng, tên khớp D (nuôi R5):** mọi chỗ mã xuất hiện kèm tên — dạng "Tên (PAY-xx)" hoặc "PAY-xx Tên" — tên đứng cạnh phải khớp cột "Hệ thống" của D (mã GP-XXX khớp cột "Bộ giải pháp"). Danh từ nghiệp vụ đứng cạnh mã = vi phạm (ca mẫu: "Đối soát (CRS-02)" — tên đúng là Reconciliation). Phương pháp gốc + 3 chốt chặn: `06 Ontology/(C) Phương pháp đặt tên theo 3 góc nhìn.md`.
6. **⑥ Slot của I tồn tại trong H (nuôi R5):** mọi tên slot ở cột "Năng lực khách được lấp (miền H)" của I phải grep thấy trong artifact H (`Bank To-be/(C) H — To-be Bank System Landscape.md`) — slot không tìm thấy = tên tự chế từ danh từ nghiệp vụ, báo vi phạm kèm slot H gần nghĩa nhất. **Ngoại lệ:** bảng "Phase — hành trình 4 giai đoạn" của I dùng tên mức truyền thông theo tham luận (vai đã tuyên bố ngay trong I) — KHÔNG áp phép kiểm này lên bảng đó.
7. **⑦ View L0 của D khớp cột C (nuôi R6):** bảng "View theo L0" (mục 4 của D) là BẢN CHIẾU của cột C ở bảng mục 1 — kiểm hai chiều: mọi hệ liệt kê ở dòng L0 số n phải có `#n` trong cột C của nó ở mục 1, và mọi trị `#n` trong cột C phải thấy hệ đó ở dòng n của view. Hệ phủ nhiều L0 = đa trị ở cột C (vd `#6/#7/#12`). Tên trong view phải là tên chuẩn mục 1 kèm mã.
8. **⑧ Không vay tên chéo ngữ cảnh (nuôi R5):** tên NHÓM của trục điều hành (bảng "Nhóm sản phẩm vận hành" trong danh mục tham chiếu Đơn vị & Nhiệm vụ — vd "Nhóm sản phẩm quản trị", "SPQT") KHÔNG được xuất hiện trong D/I như tên Bộ giải pháp, và ngược lại mã `GP-XXX` không được dùng làm nhãn nhóm điều hành trong tài liệu vận hành. Kiểm thêm ở `06 Ontology/entity-names.md`: một dòng alias không được nối tên của HAI trục khác nhau (điều hành ↔ thương mại ↔ EA) — bảng 4 ngữ cảnh + luật ở `06 Ontology/(C) Phương pháp đặt tên theo 3 góc nhìn.md` mục "Trục NHÓM theo ngữ cảnh".
