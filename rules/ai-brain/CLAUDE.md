# AI Brain — luật cấp project (mọi session)

> File này nạp cho MỌI phiên Claude trong repo AI Brain. Luật chung vault + luật vùng: `QN OS/.claude/rules/` (máy-sinh từ qnos-harness, sửa qua make release); bối cảnh vault: `QN OS/CLAUDE.md`; luật riêng từng project: CLAUDE.md của project đó.

## Trình vấn đề cho Giám đốc quyết định (BẮT BUỘC)

Khi đưa ra vấn đề cần Giám đốc quyết, message phải trình bày ĐỦ 3 phần — thiếu phần nào là chưa được hỏi:

1. **Vấn đề** — hiện tượng cụ thể, chỉ rõ nằm ở FILE nào + mục nào (tên file đầy đủ kèm đường dẫn — chữ cái artifact như B/C/D/H/I gọi tắt chỉ được dùng SAU khi đã nêu tên file đầy đủ trong cùng message).
2. **Nguyên nhân gốc** — vì sao vấn đề tồn tại; truy đến gốc (quyết định nào, thiếu cơ chế nào), không dừng ở triệu chứng.
3. **Các giải pháp đề xuất** — mỗi giải pháp đủ 4 ý:
   - **Nguyên lý áp dụng** — dựa trên nguyên tắc / chuẩn / khung nào (nêu tên nguồn).
   - **Vì sao chọn** — lý do nguyên lý đó khớp ca này.
   - **Hoạt động ra sao** — cơ chế sau khi áp: cái gì đổi, ai/file nào bị ảnh hưởng, vận hành thế nào.
   - **Trade-off** — được gì, mất gì; không có giải pháp nào miễn phí.

   Giải pháp khuyến nghị đặt ĐẦU, ghi rõ "(khuyến nghị)". Mô tả dài / nhiều tầng quan hệ → **visualize** (diagram/widget) thay vì text dài.

Cách hỏi giữ theo giao thức chung: MỘT vấn đề mỗi lần · option đánh số · luôn kèm dòng mời Giám đốc tự gõ nếu không option nào hợp.

## Agent skills

Quy ước của repo này cho bộ skill của plugin `mattpocock-skills` (gọi theo dạng `mattpocock-skills:<tên>`).

### Issue tracker

Ticket là file markdown trong `QN OS/tasks/<effort-slug>/`, không có GitHub Issues vì repo không có remote. Toàn văn quy ước, gồm mục "Wayfinding operations" mà skill `wayfinder` đi tìm: `QN OS/.claude/rules/agents-issue-tracker.md`. Đường dẫn tính từ gốc repo AI Brain, KHÔNG phải đường tương đối từ thư mục làm việc — phiên thường chạy với thư mục làm việc là `QN OS`.

### Domain docs

Ngôn ngữ chung của vault nằm ở `QN OS/06 Ontology/` (`_registry.md` là Index, `entity-names.md` giữ tên chuẩn, `domain-glossary.md` giữ nghĩa term nghiệp vụ). Quyết định kiến trúc nằm ở `QN OS/07 EA Artifacts/ADR/`. CẤM tạo `CONTEXT.md` hay `docs/adr/` ở gốc repo dù skill nào bảo tạo, vì dựng nhà thứ hai cho cùng một loại nội dung là trái luật một sự thật một nơi (`QN OS/.claude/rules/vault-source-of-truth-roles.md`, bảng "Cấp Vault — mỗi loại nội dung một repo chủ").

Ghi khái niệm mới thì vào `06 Ontology/` và đăng ký vào `_registry.md`; ghi quyết định kiến trúc mới thì vào `07 EA Artifacts/ADR/` theo khuôn `ADR-000 — Template & tiêu chí.md`.

### Nói lại cho dễ hiểu (wait-what)

Skill `mattpocock-skills:wait-what` chỉ gồm một câu, và câu đó đòi "the ubiquitous language from `CONTEXT.md`" cùng lối văn ASD-STE100 Simplified Technical English (chuẩn Anh ngữ kỹ thuật giản lược). Repo này áp hai điều chỉnh, cả hai chỉ là trỏ về luật đã có:

**Từ vựng lấy từ ontology, không phải `CONTEXT.md`** (file đó không tồn tại và bị cấm tạo, xem mục "Domain docs" ở trên): `QN OS/06 Ontology/entity-names.md` cho tên thực thể, `QN OS/06 Ontology/domain-glossary.md` cho term nghiệp vụ tài chính.

**Trả lời bằng tiếng Việt, nhưng giữ nguyên dạng canonical đã đăng ký kể cả khi dạng đó là tiếng Anh.** Không tự dịch term đã có tên chuẩn. Ba luật quyết định chuyện này đều đã viết sẵn:

- `entity-names.md` mục "Quy ước dùng" điểm 1: tên chuẩn là cột Canonical, viết doc thì ưu tiên canonical. Nhiều canonical đang là tiếng Anh: **Harness (bốn chiều)**, **VSAF**, **AaaS**, **AI Agent Factory**. Bản dịch tiếng Việt của chúng nằm ở cột Alias, nên dịch ra là đi ngược hướng đăng ký.
- `entity-names.md` mục "Quy ước dùng" điểm 3: giữ nhãn quốc tế quen làm alias, không ép dịch. Điểm 8 cấm dịch "AI Native" thành "AI bản địa".
- `~/.claude/rules/common/communication-style.md` Tầng 3, cho term CHƯA đăng ký: dịch sang tiếng Việt nếu vẫn đúng nghĩa; dịch ra tối nghĩa thì giữ tiếng Anh kèm một câu giải nghĩa ở lần nhắc đầu.

Term nào rơi vào nhóm "giữ tiếng Anh" mà quay lại nhiều lần thì đăng ký vào `entity-names.md` theo luật bốn cửa ở đầu file đó, đừng để nó lơ lửng.

Phần kỷ luật văn của ASD-STE100 mà vault giữ lại: câu ngắn một ý, một khái niệm một tên gọi nhất quán. Hai luật đó đã có ở Tầng 2 của `communication-style.md`. Vault KHÔNG mượn danh sách từ được duyệt của chuẩn gốc, vì danh sách đó chỉ có tiếng Anh.

### Chất vấn (grilling) — bắt buộc đi qua bản của vault

Trong repo AI Brain, mọi phiên chất vấn plan / design / quyết định đi qua skill `grill-with-ontology`. CẤM gọi trực tiếp `mattpocock-skills:grilling`, và cấm để nó tự bật.

Hai lý do, cả hai kiểm được trong file: bản `grilling` của plugin hỏi dồn cả cụm câu một lượt ("Ask the whole frontier in one round"), trái luật MỘT câu một lượt của giao thức hỏi; và nó không đi qua `QN OS/06 Ontology/` nên term chốt xong không vào đúng nhà. Skill `mattpocock-skills:domain-modeling` cũng bị cấm gọi trực tiếp vì nó ghi cứng `CONTEXT.md` ở gốc repo, dựng nhà thứ hai cho ngôn ngữ chung, trái luật một sự thật một nơi.

Cần phần hành vi của hai skill đó thì đọc chúng làm tài liệu tham khảo, rồi thực thi theo `grill-with-ontology`.
