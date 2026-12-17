---
paths:
  - "**/*"
objective: "Luật thi hành chuẩn văn bản cho mọi file (C) — 8 luật nền, cơ chế phần đầu file, bảng tra-trước-khi-viết cho máy chấm"
---

# Luật viết nội dung — mọi file `(C)`

> Toàn văn chuẩn (ca áp dụng, ví dụ lỗi, khung mục từng loại): `QN OS/(C) Chuẩn văn bản.md` — sửa chuẩn ở đó thì sửa file này cho khớp. Ngoại lệ của cả bộ luật: `00 Notes/` · `01 Journals/` · `04 Reviews/` (ghi chép theo thời gian) và ADR (log, được phép có ngày). Riêng các thư mục Iteration Logs của project (`06 Iteration Logs/` · `11 Iteration Logs/`): vẫn phải đủ chuẩn phần đầu file, nhưng thân bài được phép có ngày và câu lịch sử (cũng là log theo mốc thời gian). File MÁY SINH (dashboard do script đẻ ra, frontmatter có `do_not_edit: true`/`generated_from:`) miễn toàn phần — muốn đổi nội dung thì sửa script sinh, không sửa tay file.

**8 luật nền — mỗi luật một phép thử, viết xong tự soi:**

1. **Đúng vai** — mỗi file khai một loại, nội dung lạc vai chuyển về đúng nhà. *"Đoạn này có phục vụ đúng vai của file không?"*
2. **Một sự thật một nơi** — fact/tên/định nghĩa có đúng một file chủ, nơi khác chỉ trỏ; tên hệ/bộ/slot phải TRA nguồn (artifact D · khung Bank · entity-names), cấm viết từ trí nhớ. *"Nếu fact này đổi, phải sửa mấy file?"*
3. **Trạng thái, không nhật ký** — thân bài chỉ nói cái ĐANG đúng; lịch sử → ADR, thay đổi → git commit, việc chờ → backlog; cấm "Giám đốc chốt"/"đã sửa"/"trước là X nay là Y" trong paragraph. *"Câu này còn nguyên giá trị sau 6 tháng?"*
4. **Người ngoài cuộc đọc vẫn hiểu** — không mã tự chế (W2/P1/G3), không alias cụt, không ẩn dụ trần, không tham chiếu trần ("mục 7", "bảng trên"). Mã hệ thống luôn đi kèm tên hệ chép nguyên văn từ artifact D (viết "CHN-01 Mini App Platform", không viết "CHN-01" trơ); cột nào đã ghi «mã + tên» thì mọi ô trong cột ghi như vậy; nhắc mã như một DẠNG thì bỏ trong dấu nháy ngược. Không tự chế cụm danh từ nén làm tên khái niệm ("tham số cấp khách", "máy trạng thái hồ sơ theo sản phẩm", "bác một") — viết thành câu có động từ, nói rõ ai làm gì với cái gì; cụm nén chỉ dùng khi đã có file nguồn định nghĩa, và lần nhắc đầu phải kèm nửa câu giải nghĩa. Không viết câu cụt nghĩa (thiếu chủ ngữ hoặc động từ chính, cụm danh từ đứng riêng một dòng thay cho câu), kể cả ở nhãn đầu dòng, tiêu đề mục và ô bảng. *"Người mới đọc có phải đoán chỗ nào không?"* — phép thử: tách từng câu ra đọc riêng vẫn hiểu.
5. **Có gốc, có phương pháp** — fact kiểm được nguồn (ký ức phải chạy lệnh kiểm trước khi viết); MỌI loại nội dung (mục tiêu, triết lý/nguyên tắc, tiêu chí, driver…) viết theo một phương pháp luận có tên, nêu ngay tại mục — chưa có khung thì tra cứu/hỏi trước, CẤM tự suy diễn cấu trúc; điều chưa tồn tại gắn nhãn dự kiến. *"Mục này viết theo phương pháp nào — nêu tên được không?"*
6. **Cùng tầng, đúng trục** — một danh sách chỉ chứa hạng mục cùng tầng trừu tượng, cùng ngữ cảnh trục (điều hành · kiến trúc · thương mại · kinh tế). *"Các mục ngang hàng có trả lời cùng một câu hỏi không?"*
7. **Tinh gọn** — thứ chết thì xóa sạch, không tombstone; ý đã nói không lặp. *"Xóa dòng này có mất thông tin đang dùng không?"*
8. **Văn cho người phải tự nhiên** — lớp cho người + thân bài viết mới/sửa lớn phải qua skill humanizer trước khi chốt, soi đủ 10 nhóm dấu hiệu văn máy ở mục "Tầng 5 — Lớp văn không lộ AI" của `~/.claude/rules/common/communication-style.md` (chuẩn này không chép lại danh sách). Công cụ là humanizer chứ không phải ai-copywriter: humanizer giữ nguyên số đoạn nên không phá khung mục theo `loai`. *"Có câu nào chỉ AI mới viết thế không?"*

**Cơ chế phần đầu file (bắt buộc khi viết mới / sửa lớn file `(C)`):**

- Frontmatter 3 trường: `objective:` một câu văn sạch (Index đọc bằng Dataview — không wikilink/markdown) · `status:` thuộc bộ từ đóng `nháp | chờ duyệt | đã chốt` (được kèm phiên bản) · `loai:` thuộc `danh-muc-tra-cuu | so-song | khung-phuong-phap | nguyen-tac-tham-chieu | adr | bao-cao | mo-ta-cong-viec`. Riêng `mo-ta-cong-viec` (văn bản đăng ra ngoài, ví dụ tin tuyển dụng) được miễn ba câu mở đầu và callout luật vận hành, đổi lại cấm số liệu nội bộ và cấm nội dung thuộc kế hoạch tuyển — khung mục cùng hai ràng buộc đó ở mục 4 của `(C) Chuẩn văn bản.md`.
- Mở đầu thân = đúng 3 câu cho người đọc: **File này là gì** · **Dùng khi nào** · **Đứng đâu**; ngay dưới là callout gập `> [!note]- Luật vận hành (cho Claude)` chứa phần nén cho máy. Không dùng dòng `= this.objective`.
- Khung mục thân file theo loại đã khai — tra bảng ở `(C) Chuẩn văn bản.md`; mỗi mục mở bằng câu chốt.
- Wikilink: **cấm alias** (hiển thị nguyên tên file, kể cả `(C)`); lần đầu nhắc một file kèm nửa câu giải thích file đó là gì.
- **Bảng dữ liệu: khuôn trước, dữ liệu sau** — khai nghĩa + format ô của từng cột (mục "Cách đọc bảng" / chú thích trên bảng) TRƯỚC khi đổ dòng; ô phải theo format đã khai, muốn khác thì sửa khuôn trước.
- **Soát BA lớp trước khi báo "đạt chuẩn"** (mục 6 file chuẩn): lớp 0 = chạy lint máy `python3 ~/Projects/qnos-harness/gates/lint_document.py <file>` (lỗi máy về 0 mới đi tiếp; máy kiểm được cả dãy từ hai mã hệ trở lên không kèm tên, và nhãn in đậm là cụm nén thiếu chủ ngữ không có giải nghĩa ngay sau) · lớp 1 = cấu trúc · lớp 2 = SOÁT BẰNG NGƯỜI NGOÀI CUỘC theo 4 trục quét (phần tử tự hiểu · ngang-hàng cùng format/tầng · nhãn khớp ruột · toàn cục nhất quán), do phiên đọc riêng không mang ngữ cảnh người viết. Luật dừng lớp 2: tối đa 2 vòng soát — vòng 2 xác minh chỉ sửa lỗi NẶNG (hiểu sai nội dung · fact sai · khuôn vỡ), lỗi nhẹ ghi nhận vào báo cáo; không lặp đến "không còn finding". Gặp LOẠI lỗi mới: xếp vào trục + thêm phép kiểm vào linter nếu máy kiểm được — KHÔNG vá bằng cách nối dài checklist. CẤM tuyên bố "sạch" khi mới quét pattern.

**Tra trước khi viết** — ghi vào vùng nào thì trong cùng lượt phải đọc nguồn của vùng đó (máy chấm đối chiếu vết chạy với bảng này; luật riêng của vùng nào sống ở file luật vùng đó trong `QN OS/.claude/rules/` — vd luật EA ở `area-07-ea-artifacts.md`):

<!-- tra-truoc-viet:start -->
| Ghi vào | Phải tra trước trong cùng lượt |
|---|---|
| `06 Ontology/` | `06 Ontology/_registry.md` + `06 Ontology/entity-names.md` |
| file `(C) *` bất kỳ (trừ `00 Notes/` · `01 Journals/` · `04 Reviews/` · `98 Ignore/` · `99 Templates/` · `ADR/`) | `(C) Chuẩn văn bản.md` HOẶC `skill:review-c-file` |
| `02 Chess Moves (Long-Term Planning)/` | `GOALS.md` + `02 Chess Moves (Long-Term Planning)/(C) 00 — Chess Moves Index.md` |
| việc không tầm thường bất kỳ (viết/sửa lớn file `(C)` · trình phương án quyết · thiết kế · review — luật `vault-foundations.md`) | `06 Ontology/foundations.md` |
<!-- tra-truoc-viet:end -->
