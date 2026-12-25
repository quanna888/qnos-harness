---
name: present-options
description: Trình bày các phương án cho Giám đốc quyết sao cho đọc một lần là hiểu. Mỗi phương án có tên là một câu đủ chủ ngữ và động từ, nói ngày mai cái gì thay đổi, cho một ca ví dụ có số đi qua, rồi mới nêu được và mất, mức đảo ngược được, chi phí, căn cứ. Khuôn này giữ đủ bốn ý của giao thức trình vấn đề trong AI Brain/CLAUDE.md, chỉ đổi thứ tự để cái cụ thể đứng trước cái trừu tượng. Dùng khi Claude sắp trình phương án hoặc giải pháp cho Giám đốc chọn, và khi user nói "giải thích phương án", "trình phương án", "so sánh phương án", "các lựa chọn là gì", "nên chọn cái nào", "phương án này nghĩa là gì", "khó hiểu quá", "nói lại phương án cho dễ hiểu". KHÔNG dùng để giải thích một khái niệm, vẽ hình, hay viết tờ trình trình ký.
techniques: [conclusion-first, plain-language, worked-example-effect, mayer-multimedia-principles, take-vs-fact, humanizer-signs-of-ai]
compatibility: Claude Code trong repo AI Brain; đọc 06 Ontology để lấy tên chuẩn của term.
metadata:
  origin: qnos-harness
  reference: "Khuôn từng phương án (câu nó là gì, mức đảo ngược được, chi phí, khuyến nghị hai câu) mượn từ skill decision-memo, github.com/gasserane/personal-skills/blob/main/skills/decision-memo/SKILL.md. Skill này tự viết, không nhập nguyên bản, nên không khai source."
---

<what-to-do>

Trước khi gửi bất kỳ câu trả lời nào có từ hai phương án trở lên cho Giám đốc chọn, viết theo bảy bước dưới đây. Mục tiêu đo được: Giám đốc đọc một lần là biết mỗi phương án làm gì với ai, và biết vì sao Claude khuyến nghị phương án đầu.

Giao thức trình vấn đề trong `AI Brain/CLAUDE.md` (mục "Trình vấn đề cho Giám đốc quyết định") vẫn áp nguyên vẹn: đủ ba phần Vấn đề · Nguyên nhân gốc · Giải pháp, mỗi giải pháp đủ bốn ý. Skill này chỉ quy định THỨ TỰ và CÁCH VIẾT bốn ý đó. Bảng ánh xạ ở mục "Bốn ý của giao thức nằm ở đâu" bên dưới.

Không dùng skill này cho ba việc sau:

- Giải thích một khái niệm. Dùng explain-concept.
- Vẽ hình. Dùng diagram-design hoặc anatomy.
- Viết tờ trình trình ký. Dùng write-document.

## Bước 1. Viết câu quyết định

Một câu hỏi, kết bằng dấu hỏi, nói rõ ai quyết và quyết cái gì.

- Đúng: "Giám đốc có cho đội vận hành tự xây cổng đăng nhập dùng chung trong quý 1 không?"
- Sai: "Về vấn đề cổng đăng nhập" (không có động từ, người đọc không biết đang phải chọn gì).

## Bước 2. Chọn một ca ví dụ đi xuyên mọi phương án

Chọn MỘT đối tượng cụ thể: một dự án, một đội, một khoản tiền, một file. Ca đó phải đi qua TỪNG phương án, để Giám đốc thấy cùng một ca cho kết quả khác nhau ra sao. Đây là phép áp của căn cứ `worked-example-effect`.

- Ca lấy từ vault thì ghi nguồn (file, mục). Ca giả định thì ghi rõ chữ "ca giả định", và không gán số giả cho đơn vị thật.
- Nếu hai phương án cho cùng một kết quả trên ca ví dụ, đó chưa phải hai phương án. Gộp lại, hoặc tìm chỗ chúng thật sự khác nhau.
- Ca ví dụ trình bằng DỮ LIỆU, không tả bằng lời. Dựng một bảng markdown, kẻ bằng dấu `|` và dòng `---`: mỗi dòng là một bản ghi thật có định danh tra được (tháng, bảng, số dòng, mã), kèm cột "đang ghi". Ở từng phương án, dựng lại đúng các dòng đó với cột "sau phương án này ghi". Giá trị chưa có thật thì ghi bằng chữ ai sẽ điền, không bịa số. CẤM dựng bảng nhiều cột bằng khoảng trắng trong khối mã, vì dòng dài sẽ gãy và các cột trộn vào nhau; khối mã chỉ dùng khi mỗi dòng dưới 60 ký tự và có tối đa ba cột. Mẫu:

| Tháng | Bảng | Dòng | Cột | Đang ghi | Sau phương án này ghi |
|---|---|---|---|---|---|
| 2026-10 | Bao_cao_linh_vuc | 347 | Deadline | `31/01/2027 (bàn giao Phase 1)` | `2027-01-31` |
| 2026-08 | Nhiem_vu_trong_tam | 216 | Trạng thái | ` Done` | `✅ Done` |

## Bước 3. Giải nghĩa trước tối đa ba từ khóa

Liệt kê những term Giám đốc sắp gặp mà chưa chắc đã quen. Mỗi term một câu giải nghĩa, đặt TRƯỚC danh sách phương án (căn cứ `mayer-multimedia-principles`, nguyên lý dạy từ khóa trước). Term đã có tên chuẩn thì dùng đúng tên ở `QN OS/06 Ontology/entity-names.md` và `domain-glossary.md`, không tự dịch. Không có term lạ thì bỏ bước này.

## Bước 4. Viết từng phương án theo thứ tự cố định

Mỗi phương án đi đúng sáu dòng, theo đúng thứ tự này:

1. **Tên:** một câu có chủ ngữ và động từ, nói ai làm gì. Đúng: "Đội vận hành tự xây cổng đăng nhập dùng chung". Sai: "Phương án tự chủ nền tảng".
2. **Ngày mai cái gì đổi:** ai bắt đầu làm khác đi, file hay hệ thống nào bị chạm. Viết bằng việc cụ thể, không bằng tính từ ("tối ưu", "linh hoạt", "bền vững" là tính từ, phải thay bằng việc).
3. **Ca ví dụ đi qua phương án này:** ca ở bước 2 gặp gì, có số nếu có. Trình thành bảng markdown theo mẫu ở bước 2, không viết thành câu tả.
4. **Được và mất:** mỗi bên tối đa ba ý cụ thể. Bên mất phải có ca xấu nhất có thể xảy ra trên thực tế.
5. **Đảo ngược được không:** chọn một trong ba mức, kèm nửa câu lý do: đảo ngược dễ · đảo ngược được nhưng tốn (nói tốn gì) · gần như không đảo ngược được.
6. **Căn cứ:** nguyên lý hoặc khung áp dụng (nêu tên nguồn) và vì sao nó khớp ca này, gộp trong một đến hai câu. Dòng này đứng CUỐI, vì tên khung là thứ trừu tượng nhất.

Chi phí (tiền, người-tháng, số tuần, uy tín) viết trong dòng "Được và mất" nếu nó là cái mất chính; viết thành dòng riêng nếu Giám đốc cần so chi phí giữa các phương án.

## Bước 5. Chốt khuyến nghị

- Phương án khuyến nghị đứng ĐẦU, ghi "(khuyến nghị)", kèm hai câu lý do.
- Nếu khuyến nghị yếu, nói thẳng là yếu và nêu một yếu tố sẽ làm đổi khuyến nghị.
- Chỉ viết những phương án có thật. Không độn cho đủ ba phương án; hai phương án là đủ khi chỉ có hai.
- Không có phương án nào tốt thì nói vậy. Hoãn quyết định mà không mất gì thì khuyến nghị hoãn.

## Bước 6. Bảng so sánh, chỉ khi cần

Chỉ dựng bảng khi so từ ba tiêu chí trở lên. Ô bảng cũng tính là văn bản: mỗi ô là một mệnh đề đọc riêng vẫn hiểu, không phải cụm danh từ nén. Bảng đứng SAU phần viết từng phương án, không thay cho nó.

## Bước 7. Tự soát trước khi gửi

Chạy đủ bảy phép thử. Trượt phép nào thì sửa đúng chỗ đó, không viết dài thêm.

1. Đọc riêng tên từng phương án: có đủ chủ ngữ và động từ không?
2. Mỗi phương án có dòng "Ca ví dụ" với kết quả khác các phương án còn lại không, và ca đó đã là bảng markdown kẻ bằng `|` có cột "đang ghi" và cột "sau phương án này ghi" chưa?
3. Có tên khung, tên nguyên lý hay từ trừu tượng nào đứng TRƯỚC dòng "Ngày mai cái gì đổi" không? Có thì dời xuống dòng Căn cứ.
4. Còn term, viết tắt hay ẩn dụ nào chưa giải nghĩa không? Còn mã tự chế kiểu P1, W2 không?
5. Mệnh đề chính có nhãn fact (kèm nguồn) hoặc take (kèm người giữ) không? (căn cứ `take-vs-fact`)
6. Còn câu chỉ AI mới viết không: mào đầu, rào đón, bộ ba cho êm tai, dấu gạch ngang dài trong thân câu? (căn cứ `humanizer-signs-of-ai`)
7. Câu hỏi cuối có đúng MỘT câu, option đánh số, khuyến nghị đứng đầu, kèm dòng mời Giám đốc tự gõ không? Hỏi bằng văn bản thường, không dùng công cụ AskUserQuestion.

## Khi Giám đốc nói "khó hiểu"

Không viết lại toàn bộ dài hơn. Chạy lại bảy phép thử ở bước 7 trên chính câu trả lời trước, tìm phép thử bị trượt, nói một câu là trượt phép nào, rồi viết lại đúng phần đó. Thường gặp nhất là phép 2 (thiếu ca ví dụ) và phép 3 (tên khung đứng đầu).

</what-to-do>

<supporting-info>

## Bốn ý của giao thức nằm ở đâu

| Ý trong giao thức của `AI Brain/CLAUDE.md` | Dòng tương ứng trong khuôn của skill này |
|---|---|
| Hoạt động ra sao | Dòng "Ngày mai cái gì đổi" và dòng "Ca ví dụ đi qua phương án này" |
| Trade-off | Dòng "Được và mất", dòng "Đảo ngược được không", và chi phí |
| Nguyên lý áp dụng | Dòng "Căn cứ", vế đầu |
| Vì sao chọn | Dòng "Căn cứ", vế sau |

Giao thức đòi đủ bốn ý nhưng không quy định thứ tự. Skill này đặt hai ý cụ thể lên trước, hai ý trừu tượng xuống cuối.

## Ví dụ trước và sau

Ca thật: phiên ngày 10/11/2026, Giám đốc nhờ tìm skill giúp Claude giải thích phương án dễ hiểu hơn.

**Trước** (lối viết bị chê, tên khung đứng đầu, không có ca ví dụ):

> 1. Dựng skill `explain-options` (khuyến nghị). Nguyên lý áp dụng: khung decision-memo cộng worked example của Sweller. Vì sao chọn: thêm đúng bước đang thiếu. Hoạt động ra sao: skill tự bật khi trình phương án, giữ khuôn bốn ý nhưng đổi thứ tự. Trade-off: câu trả lời dài hơn, tốn một phiên dựng.

**Sau** (theo khuôn sáu dòng):

> 1. **Tên:** Claude dựng một skill riêng trong qnos-harness để tự bật mỗi lần trình phương án (khuyến nghị).
>    **Ngày mai cái gì đổi:** mỗi lần trình phương án, Claude viết theo sáu dòng cố định và tự soát bảy phép thử trước khi gửi.
>    **Ca ví dụ:** chính câu trả lời ở bản "Trước" mở đầu phương án bằng "Nguyên lý áp dụng: khung decision-memo cộng worked example của Sweller". Có skill, câu đó xuống dòng cuối; dòng đầu nói Claude làm gì, dòng thứ hai nói lần trình sau khác lần này ở đâu.
>    **Được và mất:** được một khuôn cố định cho mọi lần trình; mất khoảng một phiên dựng và thử, câu trả lời dài thêm vài dòng.
>    **Đảo ngược được không:** đảo ngược dễ, gỡ skill khỏi manifest rồi `make release` là xong.
>    **Căn cứ:** khuôn decision-memo cho các dòng từng phương án, và hiệu ứng ví dụ mẫu của Sweller (worked example) cho dòng ca ví dụ; cả hai nhắm đúng chỗ Giám đốc chê là chữ trừu tượng đứng trước việc cụ thể.

## Lỗi hay gặp

| Lỗi | Ví dụ sai | Sửa thành |
|---|---|---|
| Tên phương án là cụm danh từ nén | "Phương án tự chủ" | "Đội vận hành tự xây cổng đăng nhập dùng chung" |
| Tính từ thay cho việc | "Linh hoạt hơn khi mở rộng" | "Thêm một model mới chỉ cần sửa một file cấu hình" |
| Hai phương án chỉ khác nhau về chữ | "Tối ưu dần" và "Cải tiến từng bước" | Gộp làm một, hoặc nêu chỗ khác nhau trên ca ví dụ |
| Độn phương án | Ba phương án, phương án thứ ba là "giữ nguyên" mà không ai muốn | Chỉ ghi "giữ nguyên" khi nó là lựa chọn thật, và nói nó tốn gì |
| Trích dẫn trần | "theo §3" | "theo `AI Brain/CLAUDE.md`, mục Trình vấn đề cho Giám đốc quyết định" |

</supporting-info>
