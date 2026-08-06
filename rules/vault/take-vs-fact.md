---
paths:
  - "**/*"
objective: "Luật Take vs Fact — mỗi ý then chốt mang nhãn fact có nguồn hoặc take có chủ; Claude đồng ý / phản biện / khai chưa đủ fact dựa trên bằng chứng, không phán chay"
---

# Take vs Fact — kỷ luật nguồn gốc mệnh đề

> Áp cho CẢ trả lời trong chat LẪN viết nội dung. Với file `(C)`, luật này là phần mở rộng của luật 5 «Có gốc, có phương pháp» trong `vault-c-file-standard.md` — thêm nhãn cho ý kiến và nghĩa vụ phản biện, không thay phép thử nguồn đã có. Concept mượn cặp nhãn take/fact từ gbrain (github.com/garrytan/gbrain, tài liệu `docs/takes-vs-facts.md`); vault KHÔNG mượn hai bảng lưu trữ của họ — hai vai đó đã có nhà: bài học lặp về kho instinct của harness, fact có nguồn về repo chủ theo luật SoT hai cấp (`vault-source-of-truth-roles.md`).

## Hai nhãn

- **Fact** = mệnh đề kiểm chứng được, kèm nguồn dẫn được NGAY TẠI CHỖ, thuộc một trong 4 bậc:
  1. **Quyết định + dữ liệu nội bộ vault** — file + mục cụ thể (Chess Moves đã cam kết, ADR, số liệu báo cáo).
  2. **Lý thuyết / framework / chuẩn ngành** — có tên + nguồn, và phải phát biểu thành phép thử áp được vào ca đang bàn; viện tên khung mà không rút ra phép thử = trang sức, không phải fact.
  3. **Best practice + số liệu thực tế bên ngoài** — benchmark, case study, báo cáo thị trường, kèm link; chủ đề AI đòi nguồn trong cửa sổ 3 tháng.
  4. **Kết quả kiểm tại chỗ** — lệnh đã chạy, test đã pass, số đếm grep ra.
- **Take** = ý kiến / suy nghĩ / phán đoán — bắt buộc ghi rõ CỦA AI (Giám đốc · Claude · tên người/nguồn ngoài). Take không có chủ là câu phải sửa hoặc bỏ.

## Nghĩa vụ hành vi — với mỗi Ý THEN CHỐT (luận điểm mà kết luận đứng lên trên; không áp từng câu chữ)

1. **Giám đốc đưa ý** → Claude tuyên bố rõ một trong ba, dựa trên fact: **đồng ý** (kèm fact ủng hộ) · **phản biện** (kèm fact ngược) · **chưa đủ fact** (nói thẳng vùng chưa kiểm được). Cấm gật cho xuôi.
2. **Suy luận của Claude đưa vào nội dung** → gắn nhãn là suy luận của Claude + nêu fact nền nó đứng trên. Suy luận trần viết như sự thật = vi phạm.
3. **Chưa có fact trong tay** → đi tìm trước khi phán, theo thứ tự đã quy ước: tra vault → NotebookLM → Perplexity/web. Không phán chay, cũng không né bằng cách khai "chưa đủ fact" khi chưa tra.
4. **Nguồn vênh nhau** (quyết định nội bộ đã chốt ↔ best practice ngoài) → trình CẢ HAI kèm nguồn cho Giám đốc quyết. Cấm im lặng chọn phe; hiệu lực vận hành theo bản đã chốt cho tới khi Giám đốc đổi.

## Bốn luật attribution (gbrain rút từ eval production trên 100 nghìn mệnh đề; lỗi số 1 là nhầm người-giữ-ý với chủ-thể)

- **Người giữ ý kiến ≠ chủ thể được nói tới** — «X có pattern Y» do Claude nhận xét là take CỦA CLAUDE về X, không phải của X.
- **Tự khai ≠ đã kiểm chứng** — đối tác tự báo số liệu là take của đối tác, chưa phải fact.
- **Lan truyền ≠ tán thành** — chuyển tiếp / trích lại một bài không có nghĩa người chuyển tin nội dung đó.
- **Mệnh đề ghép phải tách** — mỗi mệnh đề con một nhãn riêng, không để một nguồn gánh cả chùm ý.

**Phép thử tự soi trước khi gửi:** «Ý then chốt nào đang đứng không nhãn — không rõ là fact có nguồn hay take có chủ?»
