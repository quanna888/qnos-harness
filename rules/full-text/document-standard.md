---
objective: "Chuẩn chung cho mọi file (C) trong vault: 8 luật nền, cấu trúc phần đầu file, bảng phân loại văn bản và luật wikilink — để người mở file nào cũng hiểu ngay file đó là gì và tin được đến đâu."
status: "đã chốt"
loai: "khung-phuong-phap"
---
# (C) Chuẩn văn bản

**File này là gì:** bộ chuẩn viết văn bản cho toàn bộ file `(C)` trong vault QN OS — gồm 8 luật nền, cấu trúc bắt buộc của phần đầu file, bảng phân loại 7 loại văn bản và luật dùng wikilink.

**Dùng khi nào:** khi viết mới hoặc sửa lớn một file `(C)`, khi review một file bị chê khó hiểu, hoặc khi cần phân xử "viết thế này đúng hay sai chuẩn".

**Đứng đâu:** đây là bản toàn văn (nguồn sự thật của chuẩn) — bản gốc sống ở repo qnos-harness (`rules/full-text/document-standard.md`), bản trong vault là máy-sinh; bản rút gọn dạng luật thi hành là `QN OS/.claude/rules/vault-c-file-standard.md`. Sửa chuẩn: sửa cả hai bản gốc ở harness rồi phát hành qua `make release`.

> [!note]- Luật vận hành (cho Claude)
> File này là SoT của chuẩn văn bản. Bản rút gọn ở `QN OS/.claude/rules/vault-c-file-standard.md` (nguồn: repo qnos-harness, `rules/vault/c-file-standard.md`) phải khớp file này — sửa ở đây thì sửa nguồn bên harness rồi `make release`. Template khởi tạo từng loại văn bản sống ở `99 Templates/` (5 file `(C) Template — <loại>.md`), tạo file mới thì duplicate template, không viết tay từ đầu. Phạm vi áp: mọi file `(C)`; ngoại lệ: `00 Notes/` · `01 Journals/` · `04 Reviews/` (ghi chép theo thời gian, được phép có ngày và lịch sử) và ADR (log quyết định, được phép có ngày). Riêng các thư mục Iteration Logs của project (`06 Iteration Logs/` · `11 Iteration Logs/`): vẫn theo chuẩn phần đầu file, chỉ thân bài được phép có ngày và câu lịch sử như log theo mốc thời gian. File MÁY SINH (dashboard script đẻ ra, frontmatter có `do_not_edit: true`/`generated_from:`) miễn toàn phần — nguồn sự thật là DB + script sinh, đổi nội dung thì sửa script, không sửa tay file.

## 1. Bộ 8 luật nền

Mỗi luật là một nguyên tắc kèm một phép thử. Viết xong một đoạn, chạy phép thử; trả lời sai thì sửa đoạn đó.

| # | Luật | Phát biểu | Phép thử | Gốc phương pháp |
|---|---|---|---|---|
| 1 | **Đúng vai** | Mỗi văn bản khai một loại, mỗi loại một việc; nội dung lạc vai phải chuyển về đúng nhà | "Đoạn này có phục vụ đúng vai của file không — nếu không, nhà nó ở đâu?" | Diátaxis |
| 2 | **Một sự thật một nơi** | Mỗi fact, tên gọi, định nghĩa có đúng một file chủ; nơi khác chỉ trỏ, không chép | "Nếu fact này đổi, phải sửa mấy file?" (đúng = 1) | Single Source of Truth |
| 3 | **Trạng thái, không nhật ký** | Thân bài chỉ phát biểu cái ĐANG đúng; lịch sử về ADR, thay đổi về git commit, việc chờ về backlog | "Câu này còn nguyên giá trị nếu đọc sau 6 tháng?" | Evergreen documentation |
| 4 | **Người ngoài cuộc đọc vẫn hiểu** | Người mở file lần đầu, không có ngữ cảnh chat, vẫn hiểu — không mã tự chế, không alias cụt, không cụm danh từ nén tự chế, không câu cụt nghĩa, không ẩn dụ trần, không tham chiếu trần | "Một trưởng phòng mới đọc có phải đoán chỗ nào không?" | Plain Language |
| 5 | **Có gốc, có phương pháp** | Fact phải kiểm được nguồn; mọi loại nội dung phải viết theo một phương pháp luận có tên, nêu ngay tại mục — không có khung thì dừng lại tra cứu hoặc hỏi, cấm tự suy diễn cấu trúc; điều chưa tồn tại phải gắn nhãn dự kiến | "Mục này viết theo phương pháp nào — nêu tên được không?" | Verifiability + evidence-based writing |
| 6 | **Cùng tầng, đúng trục** | Một danh sách hay bảng chỉ chứa hạng mục cùng tầng trừu tượng và cùng ngữ cảnh; tên của trục nào dùng ở trục đó | "Các mục ngang hàng có trả lời cùng một câu hỏi không?" | MECE |
| 7 | **Tinh gọn** | Thứ đã chết thì xóa sạch; ý đã nói thì không lặp; câu không mang thông tin thì bỏ | "Xóa dòng này có mất thông tin đang dùng không?" | Lean documentation |
| 8 | **Văn cho người phải tự nhiên** | Phần viết cho người đọc phải qua bộ lọc gỡ dấu hiệu văn máy (skill humanizer) trước khi chốt; danh sách dấu hiệu là 10 nhóm ở mục "Tầng 5 — Lớp văn không lộ AI" của giao thức trả lời | "Có câu nào chỉ AI mới viết thế không?" | Wikipedia — Signs of AI writing |

Luật câu chữ nền (kết luận trước · câu ngắn · thuật ngữ giải nghĩa tại chỗ · chọn format theo ngữ cảnh) đã có ở giao thức trả lời trong CLAUDE.md toàn cục của Claude — chuẩn này không lặp lại, chỉ áp dụng.

## 2. Ca áp dụng của từng luật

Các lỗi điển hình đã xảy ra trong vault, xếp theo luật cha. Đây là phần "tra khi bị bắt lỗi" — không phải luật mới.

**Luật 1 — Đúng vai:**
- Ô định danh trong danh mục tra cứu: tên + tối đa một mệnh đề định nghĩa ranh giới (hệ này giữ vai gì, khác hệ dễ nhầm chỗ nào); CẤM liệt kê chức năng — danh sách chức năng có nhà riêng (hồ sơ hệ thống, bản đồ quy trình). Lỗi điển hình: "Core Payment (rút · QR · thanh toán hóa đơn)" — liệt kê 3 chức năng vừa thừa trong ngữ cảnh cột, vừa thiếu vì khiến người đọc tưởng đó là toàn bộ.
- Phát biểu yêu-cầu (năng lực hệ đích phải có) không nhúng tên hệ đang chạy; quan hệ yêu-cầu ↔ hệ hiện hữu sống ở view tích hợp riêng. Lỗi điển hình: giải thích một dòng requirement bằng chuyện hợp nhất dữ liệu từ các hệ hiện hữu — đó là nội dung của bản đồ tích hợp, không phải của sổ nhu cầu.
- Luật không sống trong ADR: ADR chỉ ghi lý do quyết định; muốn có hiệu lực vận hành thì chép phần luật vào CLAUDE.md tương ứng.

**Luật 2 — Một sự thật một nơi:**
- Tên hệ thống, bộ giải pháp, slot năng lực: TRA nguồn trước khi viết — hệ/bộ tra [[(C) D — Applications Map]], slot khung ngân hàng tra artifact H trong `07 EA Artifacts/Bank To-be/`, alias tra `06 Ontology/entity-names.md`. Cấm viết từ trí nhớ. Lỗi điển hình: viết "Đối soát (CRS-02)" trong khi tên hệ ở danh mục là Reconciliation.
- Tên chép từ nguồn phải chép NGUYÊN VĂN, không tự rút gọn — tên rút gọn tùy tiện là một dạng viết-từ-trí-nhớ. Lỗi điển hình: ô ghi "7 Core services" trong khi tên L0 ở bản đồ C là "Core services tinh gọn, resilient"; muốn có tên ngắn thì đăng ký tên ngắn tại file nguồn trước, rồi mọi nơi dùng tên ngắn đã đăng ký.
- Mã chỉ gắn vào tên riêng đã tra được; không tra được thì giữ danh từ nghiệp vụ viết thường, không gắn mã.
- Trạng thái xây của một hệ chỉ lấy từ màu ở [[(C) D — Applications Map]]; phần trăm trong dữ liệu vận hành là tiến độ CÔNG VIỆC, không dịch thành mức hoàn thiện hệ.

**Luật 3 — Trạng thái, không nhật ký:**
- Cấm trong thân bài: ngày tháng quyết định, "Giám đốc chốt", "đã sửa theo", "trước là X nay là Y", số phiên của một lần sửa. Câu "Nguyên tắc nội dung (Giám đốc chốt): cột A dựa trên..." viết thành "Cột A dựa trên..."; ai chốt, lúc nào — ghi ở ADR nếu cần truy vết.
- Trường `status` trong frontmatter chỉ nhận giá trị từ bộ từ đóng (xem mục 3), không chứa đoạn văn changelog.

**Luật 4 — Người ngoài cuộc đọc vẫn hiểu:**
- Không tự chế ký hiệu tham chiếu (kiểu W2, P1, G3); số thứ tự chỉ đi kèm tên đầy đủ ("luật 5 — Khẳng định có gốc"), không đứng một mình ("luật 5" trơ).
- Ẩn dụ (con hào, bánh đà, wedge...) không làm danh từ tải nghĩa chính; nếu dùng thì tách thành ghi chú riêng kèm nghĩa đen.
- Nhắc tài liệu khác phải đủ tên file + tên mục + nội dung mục; cấm tham chiếu trần kiểu "mục 7", "bảng trên", "§3".
- Ô bảng cũng là văn bản: mã trong ô phải kèm tên hoặc được giải nghĩa trong file. Lỗi điển hình: cột năng lực IT ghi "#7" trần trong khi cột domain bên cạnh ghi đủ "3.1 Thanh toán" — người đọc phải mở file khác mới hiểu; viết đúng là "7 Core services".
- Mã hệ thống phải đi kèm tên hệ, chép nguyên văn từ [[(C) D — Applications Map]] — danh mục hệ thống của TTCN. Lỗi điển hình: "nằm ngoài ba tài sản CHN-01, TEC-01, MSG-01" — người đọc không nhớ nổi mã nào là hệ nào; viết đúng là "CHN-01 Mini App Platform · TEC-01 Mobile Platform · MSG-01 SMS Banking". Một cột đã ghi "mã + tên" thì mọi ô trong cột đó ghi như vậy, kể cả ô chỉ có một mã. Muốn nhắc mã như một DẠNG chứ không trỏ hệ cụ thể thì bỏ trong dấu nháy ngược: mã dạng `FIN-01`, `PAY-01`… Riêng chính danh mục hệ thống được liệt kê mã trần ở bảng bộ giải pháp, vì tên từng mã nằm ngay bảng phía trên trong cùng file.
- Không tự chế cụm danh từ nén để đặt tên khái niệm. Lỗi điển hình: "tham số cấp khách", "máy trạng thái hồ sơ theo sản phẩm", "bác một". Người đọc phải đoán mới ra nghĩa, và đoán mỗi người một kiểu. Viết thành câu có động từ, nói rõ ai làm gì với cái gì: "tham số khai riêng cho từng khách hàng", "mỗi sản phẩm chạy một luồng trạng thái hồ sơ riêng", "bác một trong hai phương án". Cụm nén chỉ hợp lệ khi đã có một file nguồn định nghĩa nó; khi đó gọi đúng tên đã đăng ký và kèm nửa câu giải nghĩa ở lần nhắc đầu. Ngay cả cụm do chuẩn này định nghĩa cũng theo luật đó: viết "lớp 2" trơ trong một báo cáo là lỗi, viết đúng là "lớp soát thứ hai, do một phiên đọc riêng không mang ngữ cảnh của người viết làm (mục 6)".
- Không viết câu cụt nghĩa: câu thiếu chủ ngữ hoặc thiếu động từ chính, cụm danh từ đứng riêng một dòng thay cho câu, câu dừng giữa chừng để người đọc tự suy. Phép thử: tách từng câu ra khỏi đoạn, đọc riêng vẫn phải hiểu. Nhãn đầu dòng, tiêu đề mục và ô bảng cũng chịu luật này — nhãn "Tham số cấp khách" viết thành "Tham số khai riêng cho từng khách hàng".
- Hai lỗi trên thuộc trục phần tử của lớp 2 (mục 6), máy không kiểm được vì phải hiểu nghĩa; người ngoài cuộc ở lớp 2 bắt bằng phép thử tách câu đọc riêng.

**Luật 5 — Có gốc, có phương pháp:**
- Mỗi câu khẳng định thuộc 1 trong 3 loại xuất xứ: quan sát trong phiên (viết thẳng) · ký ức (phải chạy lệnh kiểm trước khi viết) · mô hình khái niệm/dự kiến (phải gắn nhãn "quan hệ khái niệm" / "DRAFT", không viết như cấu trúc đang tồn tại).
- Trước khi viết một LOẠI nội dung, xác định phương pháp viết loại đó và nêu tên khung ngay tại mục; chưa có khung → tra cứu (search, NotebookLM) hoặc hỏi Giám đốc trước, không tự chế cấu trúc. Khung tham chiếu khởi điểm:

| Loại nội dung | Phương pháp viết |
|---|---|
| Mục tiêu chiến lược | Rumelt kernel (chẩn đoán → chính sách dẫn đường → hành động nhất quán) hoặc OKR — mỗi mục tiêu một đích đo được |
| Triết lý / nguyên tắc vận hành | Chuẩn EA principles (Greefhorst & Proper): mỗi nguyên tắc = phát biểu + lý do + hàm ý, viết được thành phép thử |
| Tiêu chí thành công | Điều kiện đo được, có ngưỡng số và thời điểm — không trộn với driver hay hành động |
| Driver / động lực | Lực đẩy bên ngoài hoặc bên trong buộc phải hành động — không phải kết quả mong muốn |

- Lỗi điển hình khi viết không theo khung: mục đặt tên "Triết lý vận hành" nhưng ruột là ba rào cản kèm cách giải — không có triết lý nào được phát biểu; mục "Drivers của việc chuyển dịch" nhưng ruột toàn tiêu chí thành công. Viết theo đúng khung của loại nội dung thì tiêu đề tự khớp với ruột.

**Luật 6 — Cùng tầng, đúng trục:**
- Một tập hệ thống được gom theo 4 ngữ cảnh (điều hành · kiến trúc · thương mại · kinh tế) — tên nhóm của trục nào chỉ dùng trong ngữ cảnh trục đó, cấm vay tên chéo trục. Bảng 4 trục: [[(C) Phương pháp đặt tên theo 3 góc nhìn]] — file trong repo `06 Ontology/` quy định cách phân biệt và đặt tên theo ba góc nhìn nghiệp vụ, hệ thống và đầu tư.
- Không đặt tính năng nhỏ ngang hàng với tầng kiến trúc hay nhóm năng lực trong cùng một danh sách.

**Luật 7 — Tinh gọn:**
- Thứ đã bỏ (skill, binding, khái niệm) thì xóa sạch reference khỏi tài liệu; không giữ dòng "đã bỏ X" hay checkbox changelog cũ. Giữ lại duy nhất: câu mô tả kiến trúc hiện tại và bài học thật.

**Luật 8 — Văn cho người phải tự nhiên:**
- Áp cho: lớp mở đầu 3 câu và thân bài của file viết mới hoặc sửa lớn.
- Danh sách dấu hiệu văn máy phải gỡ sống ở mục "Tầng 5 — Lớp văn không lộ AI" trong `~/.claude/rules/common/communication-style.md`: 10 nhóm, mỗi nhóm dẫn số pattern gốc trong `~/.claude/skills/ai-copywriter/SKILL.md` (toàn văn 33 pattern). Chuẩn này không chép lại danh sách đó, theo luật 2.
- Công cụ chạy vẫn là skill humanizer, không phải skill ai-copywriter. Lý do: humanizer giữ đúng số đoạn của bản gốc nên không phá khung mục đã khai ở trường `loai`, còn ai-copywriter được phép gộp và tách đoạn tự do. Gọi ai-copywriter khi sản xuất copy (tiêu đề, mô tả ngắn, microcopy), không dùng nó để sửa file `(C)`.

## 3. Cấu trúc phần đầu file

Mọi file `(C)` mở đầu theo đúng thứ tự sau:

**a. Frontmatter — 3 trường:**

```yaml
---
objective: "Một câu tiếng Việt thường — file để làm gì. Không wikilink, không markdown, không viết tắt."
status: "nháp | chờ duyệt | đã chốt"   # được kèm phiên bản, ví dụ "nháp v0.4"
loai: "danh-muc-tra-cuu | so-song | khung-phuong-phap | nguyen-tac-tham-chieu | adr | bao-cao | mo-ta-cong-viec"
---
```

`objective` được Index đọc tự động bằng Dataview — vì vậy phải là câu văn sạch. Câu này trùng nội dung với câu "File này là gì" trong thân: sửa một nơi thì sửa nơi kia. Không dùng dòng `= this.objective` trong thân file.

**b. Lớp cho người — đúng 3 câu, mỗi câu một ý:**

- **File này là gì:** một câu định nghĩa, không wikilink.
- **Dùng khi nào:** file trả lời câu hỏi gì, tình huống nào thì mở nó.
- **Đứng đâu:** quan hệ với 1–2 file cha/anh em quan trọng nhất; mỗi wikilink kèm nửa câu giải thích file đó là gì.

**c. Lớp cho Claude — callout gập được:**

```markdown
> [!note]- Luật vận hành (cho Claude)
> Nội dung nén cho máy: file này là SoT của gì, sửa gì phải sửa đâu trước, quy tắc riêng.
```

Dấu trừ sau `[!note]` làm callout mặc định đóng trong Obsidian — người đọc chỉ thấy một dòng tiêu đề, Claude đọc text vẫn thấy đủ. Trong khối này được viết nén và wikilink dày.

## 4. Bảng phân loại văn bản và khung mục bắt buộc

Mỗi file `(C)` thuộc đúng một loại, khai ở trường `loai`. Khung mục dưới đây là mức tối thiểu và đúng thứ tự; được thêm mục tự do vào chỗ đánh dấu ⊕.

| Loại (`loai`) | Bản chất | Khung mục bắt buộc |
|---|---|---|
| Danh mục tra cứu (`danh-muc-tra-cuu`) | Bảng SoT để tra, ví dụ [[(C) D — Applications Map]] | Mở đầu 3 câu + callout → Khái niệm: là gì · KHÔNG phải → Cách đọc bảng (giải nghĩa cột một nơi) → Các bảng danh mục ⊕ → Quy tắc cấp mã / cập nhật |
| Sổ sống (`so-song`) | Nội dung lớn dần qua các phiên làm việc, ví dụ sổ nhu cầu kinh doanh | Mở đầu 3 câu + callout → Trạng thái hiệu lực (bảng xác nhận) → Nguyên tắc nội dung → Các mục nội dung ⊕ → Việc còn lại (chờ gì, ai đứng tên) |
| Khung phương pháp (`khung-phuong-phap`) | Mô tả cách làm một việc, ví dụ phễu chọn vendor | Mở đầu 3 câu + callout → Tổng quan các bước (một bảng hoặc một hình) → Từng bước: đầu vào · việc làm · đầu ra · ai đứng tên ⊕ → Tiêu chí "xong" → Căn cứ |
| Nguyên tắc tham chiếu (`nguyen-tac-tham-chieu`) | Phát biểu chuẩn mực để ĐỐI CHIẾU khi quyết & thiết kế — nguyên tắc, kiến trúc tham chiếu, bộ tiêu chí; ví dụ [[(C) 01 — Target Architecture — Nguyên tắc & Định hướng]] | Mở đầu 3 câu + callout → Các nhóm phát biểu chuẩn (nguyên tắc / quyết định nền / tiêu chí / sơ đồ tham chiếu) ⊕ — mỗi phát biểu đủ bộ ba theo khung TOGAF Architecture Principles: phát biểu · vì sao (trỏ ADR nếu có) · hệ quả khi đối chiếu. KHÔNG có mục các-bước, KHÔNG có quy tắc cấp mã — có bước làm theo thì là khung phương pháp, có mã để tra thì là danh mục |
| ADR (`adr`) | Log một quyết định — loại duy nhất được phép có ngày | Mở đầu 3 câu → Bối cảnh (vì sao phải quyết) → Quyết định (một câu chốt) → Trade-off (được gì, mất gì) |
| Báo cáo (`bao-cao`) | Đọc một lần, gửi người khác | Mở đầu 3 câu → Kết luận trước (tóm tắt điều hành) → Thân bài ⊕ → Bảng thuật ngữ → Căn cứ |
| Mô tả công việc (`mo-ta-cong-viec`) | Văn bản ĐĂNG RA NGOÀI cho người ngoài tổ chức đọc, ví dụ tin tuyển dụng cho một vị trí | Tên vị trí (tiếng Việt, tên tiếng Anh trong ngoặc) → Giới thiệu tổ chức → Mô tả công việc → Yêu cầu công việc (trình độ · kinh nghiệm · năng lực chuyên môn · kỹ năng làm việc · ưu tiên) → Chế độ đãi ngộ → Kênh nộp hồ sơ |

Mỗi mục trong thân mở bằng câu chốt của mục đó, chi tiết xếp dưới.

**Ngoại lệ của loại `mo-ta-cong-viec`:** đây là loại duy nhất viết cho người NGOÀI tổ chức đọc, nên nó miễn ba câu mở đầu và miễn callout luật vận hành. Một tin tuyển mở đầu bằng "File này là gì" thì bộ phận nhân sự không dùng được. Frontmatter ba trường vẫn bắt buộc, vì Index của project đọc trường `objective` bằng Dataview. Hai ràng buộc riêng thay cho phần được miễn: cấm mọi số liệu và hiện trạng nội bộ (quy mô nhân sự, hệ thống còn thiếu, tên khách hàng cụ thể, ngân sách), trừ con số thu nhập đã được duyệt công bố; và cấm mọi thứ thuộc kế hoạch tuyển (mốc kết quả theo tuần, thang chấm ứng viên, dấu hiệu loại hồ sơ), vì phần đó là văn bản nội bộ giữ trong nhà. Cách viết từng mục và bộ phép thử trước khi giao bản tin: skill `write-document`, gói khuôn `job-post` (file `references/job-post.md`).

**Khuôn trước, dữ liệu sau (luật cho mọi bảng dữ liệu):** trước khi đổ dòng vào một bảng, phải khai KHUÔN của bảng — mỗi cột: tên · nghĩa · format ô (ví dụ "số + tên", "một mệnh đề định nghĩa ranh giới", "giá trị thuộc bộ từ đóng") — ở mục "Cách đọc bảng" hoặc chú thích ngay trên bảng. Ô đổ vào phải theo đúng format đã khai; muốn ô kiểu khác thì sửa khuôn trước. Đây là chốt chặn từ lúc viết: bảng có khuôn thì không sinh được ô lệch format, ký hiệu ngoài khuôn.

**Khuôn mục "Căn cứ" (bắt buộc ở hai loại `khung-phuong-phap` và `bao-cao`):** mục này cho thấy sản phẩm đứng trên căn cứ nào đã đăng ký trong kho `06 Ontology/foundations.md`, theo luật `vault-foundations.md`. Sáu ràng buộc:

1. **Vị trí và tiêu đề:** một mục cấp hai tên `## Căn cứ`, đặt cuối thân bài. File dài đã dùng hệ phụ lục thì đặt thành phụ lục cuối, tên `## Phụ lục <chữ> — Căn cứ`.
2. **Câu khai bảng trước dữ liệu:** một đoạn mở khai đủ ba cột theo luật khuôn trước dữ liệu sau, và nói rõ kho căn cứ là nguồn của các khóa.
3. **Bảng ba cột, đúng thứ tự:** `| Khóa | Tên | Áp vào đâu trong file này |`. Cột Khóa ghi khóa đăng ký trong kho, bọc trong dấu nháy ngược để máy dò được. Cột Tên ghi tên tiếng Việt của căn cứ, chép từ kho. Cột Áp vào đâu ghi MỘT câu về chỗ phép thử của căn cứ đó được chạy thật trong file này.
4. **Cấm nêu tên suông:** ô Áp vào đâu phải chỉ được mục, bảng hoặc đoạn cụ thể trong chính file; câu kiểu "áp xuyên suốt tài liệu" là trang sức, không phải căn cứ.
5. **Khóa chưa duyệt phải khai nháp:** căn cứ còn trạng thái `nháp` trong kho thì dòng của nó trong bảng phải mang chữ nháp, để người đọc biết căn cứ đó chưa qua cửa duyệt của Giám đốc.
6. **Chưa có khóa khớp thì đăng ký trước, không tự chế:** gặp cách làm chưa có trong kho thì truy nguồn rồi thêm mục đủ sáu trường vào kho, sau đó mới trỏ. Cấm viết một dòng căn cứ trỏ khóa không tồn tại.

## 5. Luật wikilink và tên gọi

- **Cấm alias:** wikilink hiển thị nguyên tên file, kể cả tiền tố `(C)`. Cấm alias một-chữ-cái (`|I`, `|D`, `|H`) và alias rút gọn tùy tiện.
- **Lần đầu phải đủ nghĩa:** lần đầu nhắc một file trong thân bài, wikilink kèm nửa câu giải thích file đó là gì; từ lần thứ hai trong cùng file được nhắc tên không cần giải thích lại.
- **Tên thực thể:** hệ thống, bộ giải pháp, đơn vị, sản phẩm — dùng tên canonical theo `06 Ontology/entity-names.md`; nghĩa thuật ngữ nghiệp vụ theo `06 Ontology/domain-glossary.md`.

## 6. Tiêu chí một file đạt chuẩn — soát BA lớp

Nguyên tắc của quy trình soát: **không soát bằng danh sách ca lỗi đã biết** — danh sách liệt kê không bao giờ đủ, lỗi kế tiếp luôn là loại chưa liệt kê. Thay vào đó: lớp cơ học giao cho MÁY (kiểm được mãi mãi, không quên), phần còn lại quét theo TRỤC phổ quát (mọi lỗi mới đều rơi vào một trục). Các ca lỗi cụ thể trong mục 2 chỉ là VÍ DỤ minh họa cho luật, không phải danh sách để dò.

**Lớp 0 — lint máy (bắt buộc chạy trước):** `python3 ~/Projects/qnos-harness/gates/lint_document.py <file>` — kiểm tự động: frontmatter 3 trường + bộ từ đóng · alias wikilink · dòng `= this.*` · cụm lịch sử và ngày tháng trong thân · mã trần dạng "#N" · dãy từ hai mã hệ trở lên không kèm tên (đối chiếu danh mục hệ thống ở artifact D; chính artifact D được miễn) · ô cùng cột lẫn số-trần với số-tên · tên năng lực L0 ở cột "Năng lực IT (C)" khớp NGUYÊN VĂN bảng L0 của bản đồ C (kiểm chéo file nguồn). Thêm: màu trạng thái build-status dùng trong thân phải có dòng legend nhìn thấy được ở thân (không chỉ nằm trong callout cho máy) · loại `danh-muc-tra-cuu` phải có mục tiêu đề "Quy tắc cấp mã / cập nhật" · ô dùng giá trị ngoài bộ từ đóng mà chính file đã khai · hàng tiêu đề bảng lẫn tiêu đề tiếng Anh giữa các tiêu đề tiếng Việt (từ đã nhận vào vốn từ vault thì tha, danh sách khai trong linter).

Một lớp lỗi cố tình KHÔNG làm cổng chặn: **viết tắt chưa bung nghĩa ở lần xuất hiện đầu**. Máy chưa tách sạch được viết tắt thật với chữ hoa nhấn mạnh, danh sách tiền tố khai tử, cụm gạch chéo và tên riêng, nên bật làm cổng thì vừa báo nhầm vừa khoá việc bằng hàng trăm lỗi tồn đọng. Chạy có chủ đích khi cần rà một file: `python3 ~/Projects/qnos-harness/gates/lint_document.py --quet-viet-tat <file>` — chỉ in báo cáo, không chặn. Lỗi máy phải về 0 trước khi sang lớp sau; phát hiện lớp lỗi cơ học mới → thêm phép kiểm vào linter, không thêm dòng checklist.

**Lớp 1 — cấu trúc (cấp file):**

- [ ] Mở đầu đúng 3 câu (là gì · dùng khi · đứng đâu), sau đó là callout gập cho Claude
- [ ] Khung mục khớp loại đã khai ở trường `loai`; mỗi mục mở bằng câu chốt
- [ ] Wikilink lần đầu có nửa câu giải thích
- [ ] Phần viết cho người đã qua skill humanizer, và đã soi đủ 10 nhóm dấu hiệu ở Tầng 5 của giao thức trả lời

**Lớp 2 — soát bằng người ngoài cuộc theo 4 trục quét:** người ngoài cuộc là một phiên đọc riêng không mang ngữ cảnh của người viết; người soát vào vai người mới, KHÔNG dùng ngữ cảnh ngoài file, quét đủ 4 trục — mỗi trục một câu hỏi phổ quát:

1. **Trục phần tử:** từng câu, từng ô, từng ký hiệu — *"đứng một mình trong file này, có tự hiểu được không?"* (viết tắt chưa bung, cụm danh từ nén tự chế, câu cụt nghĩa, ẩn dụ trần, tham chiếu trần...)
2. **Trục ngang — so các phần tử ngang hàng:** *"những thứ cùng hàng/cùng cột/cùng danh sách có cùng format, cùng tầng thông tin không?"* (ô số trần lẫn ô số+tên, hạng mục lệch tầng trừu tượng...)
3. **Trục dọc — so nhãn với ruột:** *"cái được hứa ở tầng trên có khớp cái nằm ở tầng dưới không?"* — tiêu đề ↔ nội dung mục, legend/định nghĩa cột ↔ dữ liệu thật trong bảng, `loai` ↔ khung mục, tên cột ↔ nội dung ô.
4. **Trục toàn cục:** *"cả file có nhất quán và tinh gọn không?"* — một khái niệm một tên xuyên file, thuật ngữ giải nghĩa đúng một lần ở lần đầu, không ý nào lặp, không nội dung nào lạc vai file.

Người viết tự soát sẽ mù lỗi trục 1 (tự hiểu ký hiệu của mình) — lớp 2 giao cho một phiên đọc riêng không mang ngữ cảnh của người viết (skill review văn bản), hoặc tối thiểu một lần đọc tách rời chỉ với file + chuẩn này. Khi phát hiện loại lỗi mới: xếp nó vào trục tương ứng và (nếu máy kiểm được) thêm vào linter — KHÔNG mở rộng checklist bằng cách liệt kê ca.

**Ngưỡng đạt chuẩn — luật dừng của lớp 2:** tối đa HAI vòng soát lớp 2 cho một file. Vòng 1 = soát chính, sửa hết findings; vòng 2 = một người ngoài cuộc MỚI xác minh phần vừa sửa. Ở vòng 2 chỉ lỗi **nặng** mới phải sửa tiếp (sửa xong chạy lint là dừng, không mở vòng 3); lỗi nhẹ ghi nhận vào báo cáo làm phụ lục "ghi nhận, chưa sửa". Nặng = người đọc hiểu sai nội dung chính · fact sai · khuôn/legend vỡ so với dữ liệu thật; nhẹ = thuật ngữ phụ chưa bung, câu chữ chưa mượt, format lệch không gây hiểu sai. Lý do có luật dừng: mỗi người ngoài cuộc mới luôn tìm thêm được lỗi tinh hơn — lặp đến "không còn finding nào" không hội tụ, trong khi lỗi nặng cạn ngay sau vòng đầu.

## Căn cứ

Năm căn cứ dưới đây lấy từ kho căn cứ `06 Ontology/foundations.md` (danh mục căn cứ có nguồn dẫn được và phép thử áp được của vault); mỗi dòng nói rõ phép thử của căn cứ đó được áp vào chỗ nào trong chuẩn này. Cách đọc bảng: cột Khóa ghi khóa đăng ký trong kho, bọc trong dấu nháy ngược; cột Tên ghi tên tiếng Việt của căn cứ; cột Áp vào đâu trong file này ghi một câu về chỗ phép thử được chạy thật.

| Khóa | Tên | Áp vào đâu trong file này |
|---|---|---|
| `conclusion-first` | Kết luận trước | Mục 3 buộc mọi file `(C)` mở bằng ba câu cho người đọc rồi mới tới phần nén cho máy; mục 4 buộc mỗi mục trong thân mở bằng câu chốt của mục đó |
| `plain-language` | Ngôn ngữ dễ hiểu | Luật nền 4 ở mục 1 là chỗ áp phép thử này: cấm mã tự chế, cấm alias cụt, cấm tham chiếu trần, và phép thử tách từng câu ra đọc riêng vẫn hiểu |
| `take-vs-fact` | Gắn nhãn nguồn gốc mệnh đề | Luật nền 5 ở mục 1 đòi fact kiểm được nguồn và điều chưa tồn tại phải gắn nhãn dự kiến, mở rộng thành luật riêng `vault-take-vs-fact.md` |
| `single-source-of-truth` | Một sự thật một nơi | Luật nền 2 ở mục 1 mang đúng phép thử của căn cứ này: nếu fact đổi thì phải sửa mấy file |
| `humanizer-signs-of-ai` | Soát dấu hiệu văn máy | Luật nền 8 ở mục 1 buộc lớp cho người và thân bài viết mới phải qua skill humanizer trước khi chốt, soi đủ mười nhóm dấu hiệu văn máy |
