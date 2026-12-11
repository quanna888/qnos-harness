---
name: write-approval-memo
description: Viết tờ trình xin phê duyệt (TTr) của Trung tâm Công nghệ theo khuôn của từng loại tờ trình, bản nội dung (C) trong vault kèm bản DOCX trình ký. Loại đã có khuôn là tờ trình đầu tư mua sắm, gồm xin chủ trương và kinh phí xây hoặc nâng cấp phần mềm, mua bản quyền, hạ tầng, thuê ngoài nhân công sản xuất phần mềm, thuê đối tác triển khai giải pháp hoặc POC, theo hai nhánh nguồn vốn là chi phí sản xuất kinh doanh và vốn đầu tư. Mọi con số sinh từ một file budget.json bằng script (tổng, thuế GTGT, bằng chữ, ngân sách còn lại, phân bổ theo kỳ, NPV, IRR); script soát khối bắt buộc, đánh số mục, ngày, số khớp chữ, văn bản pháp luật đã bị thay. Dùng khi user nói "viết tờ trình", "soạn TTr", "tờ trình xin đầu tư", "tờ trình mua sắm", "xin chủ trương đầu tư", "xin kinh phí", "tờ trình thuê ngoài".
vong_nghien_cuu: khong
nap_bat_buoc:
  - "skills/write-approval-memo/references/memo-types.json"
  - "skills/write-approval-memo/references/investment-procurement.md"
  - "skills/write-approval-memo/templates/investment-procurement/memo.md"
gates: [lint_document]
techniques: [take-vs-fact, build-buy-oss-ladder, build-buy-borrow, plain-language, humanizer-signs-of-ai, decree-30-2020-document-format, discounted-cash-flow, aip-skill-graph]
inputs:
  - "yêu cầu của Giám đốc: xin ai duyệt khoản chi gì"
  - "nguồn số: báo giá hoặc ước lượng nỗ lực của đối tác, bảng đơn giá đã duyệt, ngân sách kế hoạch năm và phần đã dùng, kế hoạch đầu tư năm"
  - "nguồn luận chứng: kế hoạch năm, Chess Move, ADR liên quan, kết luận cấp trên có số hiệu"
  - "bảng thông số Giám đốc chốt ở điểm dừng thứ nhất"
compatibility: Claude Code trên máy Giám đốc; cần python3 và pandoc trong PATH; vault QN OS để đọc ontology, kế hoạch năm và ghi file (C).
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Đóng khuôn việc viết tờ trình xin phê duyệt theo từng loại tờ trình, để bản trình
  đi qua người duyệt và cơ quan thẩm định mà không bị trả về vì lỗi hình thức hay số
  liệu. Loại đã có khuôn: tờ trình đầu tư mua sắm. Khuôn chưng từ bộ tờ trình thật
  cùng loại cùng báo cáo kết quả thẩm định và quyết định phê duyệt; nó thêm cho agent
  bốn thứ agent không tự biết: thể thức và công thức câu của văn bản trình, khối nội
  dung bắt buộc theo nhánh nguồn vốn, sáu trục người thẩm định soi, và các bẫy đã làm
  hỏng mẫu thật. Phần số và phần soát là script, chạy ra cùng kết quả mỗi lần; phần
  luận chứng và phân loại là phán đoán của agent.
  Skill viết theo dạng đồ thị thực thi có kiểm lược đồ (khóa `aip-skill-graph`).

trigger_when:
  - User nói "viết tờ trình", "soạn TTr", "tờ trình xin đầu tư", "tờ trình mua sắm", "xin chủ trương đầu tư", "xin kinh phí", "tờ trình thuê ngoài".
  - Cần trình Tổng Giám đốc hoặc cấp Tập đoàn phê duyệt một khoản chi cho phần mềm, bản quyền, hạ tầng, thuê ngoài nhân công, hoặc đối tác triển khai giải pháp hay POC.
  - Đã có bản nháp tờ trình và cần soát số khớp chữ, khối bắt buộc, căn cứ pháp luật trước khi trình ký.

do_not_use_when:
  - Tờ trình thuộc loại chưa có khuôn trong references/memo-types.json, ví dụ thí điểm một phương thức làm việc, tổ chức chương trình, nhân sự. Dừng và báo, không ép vào khuôn đầu tư mua sắm.
  - Cần báo cáo đề xuất chủ trương đầu tư hay báo cáo nghiên cứu khả thi dài; đó là văn bản đi kèm, không phải tờ trình.
  - Cần bài nghiên cứu công nghệ để làm luận chứng (skill write-tech-research), hoặc slide trình bày (skill write-sales-deck hay build-slide-from-image).

scope_and_approval: >
  Chỉ ghi vào thư mục tờ trình trong vault: file (C), budget.json, computed.json và
  bản DOCX. Không gửi, không nộp, không đăng tờ trình đi đâu; không commit. Không điền
  ô ⟨chờ chốt⟩ bằng phỏng đoán: số, tên người, số hiệu văn bản, ngày chưa có nguồn thì
  để nguyên ô và đưa vào danh sách cho Giám đốc. Hai điểm dừng hỏi Giám đốc, mỗi lần
  MỘT câu, option đánh số, option khuyến nghị đặt đầu, luôn mời Giám đốc tự gõ.

steps:
  - name: classify-memo-type
    description: >
      Xác định loại tờ trình từ yêu cầu, đối chiếu references/memo-types.json. Chỉ đi tiếp
      khi loại có khuôn (hiện là investment-procurement); không có thì dừng, báo Giám đốc
      loại nào chưa có khuôn và đề xuất mở khuôn mới từ ba bản thật cùng loại. Với loại
      đầu tư mua sắm, đề xuất nhánh nguồn vốn theo bảng ở references/investment-procurement.md
      mục 2: hình thành tài sản và nằm trong kế hoạch đầu tư năm thì capital, còn lại
      operating.
    outputs:
      - name: memo_type
        type: string
      - name: funding_guess
        type: string
        description: operating hoặc capital, kèm một câu lý do; Giám đốc chốt ở bước sau.

  - name: load-sources
    description: >
      Đọc khuôn references/investment-procurement.md trước mọi thứ. Đi qua từng khối theo
      bảng ở mục 8 của khuôn, các khối độc lập gom song song: mở đúng nguồn trong vault ghi
      ở bảng, đọc tài liệu Giám đốc đưa (PDF hoặc DOCX đọc bằng markitdown hoặc pandoc), và
      với mỗi khối ghi một dòng: nguồn đã dùng, phần đã có, phần còn thiếu, ai giữ phần còn
      thiếu. Nguồn trong bảng không còn tồn tại thì ghi vào danh sách báo Giám đốc. Tờ trình
      cũ chỉ để học thể thức, và phải là bản đã ký; không chép khối cố định (địa chỉ, chức
      danh, căn cứ) khi chưa kiểm lại.
    parallel: true
    depends_on: [classify-memo-type]
    inputs:
      - name: memo_type
        type: string
    outputs:
      - name: source_list
        type: list[object]
        description: Mỗi dòng một khối của khuôn gồm khối, nguồn đã dùng kèm ngày tài liệu, phần đã có, phần còn thiếu, ai giữ phần còn thiếu.

  - name: lock-parameters
    description: >
      Điểm dừng thứ nhất. Lập bảng thông số rồi trình Giám đốc duyệt TRƯỚC khi viết thân:
      đơn vị trình · người duyệt ở dòng Kính gửi · trích yếu · nhánh nguồn vốn · cách đáp
      ứng (tự xây, mua, thuê ngoài, hợp tác đối tác) kèm lý do theo thang build-buy-oss-ladder
      · tổng kinh phí dự kiến và nguồn của số · câu phạm vi phê duyệt · đơn vị đồng trình
      và đơn vị ký. Kèm bảng phần còn thiếu của source_list, gom theo người giữ (Phòng Tài
      chính Kế toán, Phòng Đầu tư - Hành chính, văn thư, đơn vị chủ nghiệp vụ), để Giám đốc
      xin số một lần cho mỗi phòng. Ô nào Giám đốc trả lời được thì hỏi từng câu; chưa có thì
      ghi ⟨chờ chốt⟩. Chế độ chạy thẳng: bỏ điểm dừng này, ghi bảng thông số vào mục Kết luận trước.
      Căn cứ áp ở nút này: khóa `build-buy-borrow`.
    depends_on: [load-sources]
    inputs:
      - name: source_list
        type: list[object]
      - name: funding_guess
        type: string
    outputs:
      - name: parameters
        type: object
        description: Bảng thông số đã duyệt; funding đã chốt.

  - name: build-budget
    description: >
      Chép templates/investment-procurement/budget.json vào thư mục tờ trình, điền từ
      nguồn số. Mỗi hạng mục có basis chỉ đúng tài liệu và phiên bản. Phần mềm không chịu
      thuế GTGT thì vat_rate 0; khai vat_status cho cả tờ trình. Nhánh capital ghi group
      cho từng hạng mục và kiểm lại tỷ lệ giám sát và dự phòng theo định mức hiện hành
      trước khi điền rules. Không bịa số để lấp chỗ trống: khối nào chưa đủ số (ví dụ
      ngân sách năm chưa có phần đã dùng) thì bỏ hẳn khối đó khỏi budget.json và để
      ⟨chờ chốt⟩ trong tờ trình.
    depends_on: [lock-parameters]
    inputs:
      - name: parameters
        type: object
      - name: source_list
        type: list[object]
    outputs:
      - name: budget_path
        type: string

  - name: compute-budget
    description: >
      Chạy "python3 scripts/compute_budget.py <budget.json> -o <thư mục tờ trình>/computed.json".
      Exit 1 thì đọc trường errors, sửa budget.json, chạy lại. Trường markdown là các bảng
      dán thẳng vào tờ trình.
      Căn cứ áp ở nút này: khóa `discounted-cash-flow`.
    script: scripts/compute_budget.py
    depends_on: [build-budget]
    inputs:
      - name: budget_path
        type: string
    outputs:
      - name: computed_path
        type: string
        description: computed.json gồm tổng, bằng chữ, nhóm chi phí, ngân sách còn lại, phân bổ, NPV, IRR, all_amounts và markdown.

  - name: draft-memo
    description: >
      Chép templates/investment-procurement/memo.md thành "(C) Tờ trình — <trích yếu ngắn>.md"
      trong thư mục project của khoản chi, hoặc 00 Notes/01 Working/ nếu chưa có project.
      Viết từng khối theo references/investment-procurement.md mục 4; dán bảng và các dòng
      tổng, bằng chữ, ngân sách, phân bổ, NPV từ trường markdown của computed.json, không
      gõ tay số tiền. Mọi số liệu ở Sự cần thiết và Hiệu quả có nguồn ở Phụ lục 4; mệnh đề
      không có nguồn thì bỏ hoặc gắn nhãn take kèm người giữ. Nhánh capital thay mục
      ngân sách năm bằng khối thông tin chung dự án.
      Căn cứ áp ở nút này: khóa `take-vs-fact`, khóa `decree-30-2020-document-format`.
    depends_on: [compute-budget]
    inputs:
      - name: parameters
        type: object
      - name: computed_path
        type: string
    outputs:
      - name: memo_path
        type: string

  - name: appraisal-review
    description: >
      Đọc tờ trình như hội đồng thẩm định: chấm sáu trục và ba phép soát thêm ở
      references/investment-procurement.md mục 5 (lệch kết quả then chốt của Chess Move,
      trùng phạm vi với tờ trình khác đang chạy, cấp của người duyệt), rồi soát chín bẫy ở mục 6. Trục nào yếu thì sửa nếu có nguồn, không có nguồn
      thì đưa vào danh sách câu hỏi cho Giám đốc. Văn bản ở dòng Căn cứ mà chưa kiểm hiệu
      lực thì tra cổng văn bản pháp luật hoặc để ⟨chờ chốt⟩.
    depends_on: [draft-memo]
    inputs:
      - name: memo_path
        type: string
    outputs:
      - name: review_notes
        type: list[string]

  - name: check-memo
    description: >
      Chạy "python3 scripts/check_memo.py <memo_path> --budget <computed_path>". Lặp sửa
      đến khi 0 lỗi. Cảnh báo ⟨chờ chốt⟩ được phép còn; cảnh báo số lạ thì đưa số đó vào
      budget.json hoặc xóa khỏi tờ trình.
    script: scripts/check_memo.py
    depends_on: [appraisal-review]
    inputs:
      - name: memo_path
        type: string
      - name: computed_path
        type: string
    outputs:
      - name: check_report
        type: object
        description: Số lỗi, số cảnh báo, danh sách ô ⟨chờ chốt⟩ còn lại.

  - name: polish-and-lint
    description: >
      Qua skill humanizer cho đoạn luận chứng ở Sự cần thiết và Hiệu quả, giữ nguyên công
      thức thể thức. Chạy "python3 ~/Projects/qnos-harness/gates/lint_document.py <memo_path>"
      cho phần vỏ (C); lỗi máy về 0. Chạy lại check_memo.py sau khi sửa.
      Căn cứ áp ở nút này: khóa `plain-language`, khóa `humanizer-signs-of-ai`.
    depends_on: [check-memo]
    inputs:
      - name: memo_path
        type: string

  - name: director-review
    description: >
      Điểm dừng thứ hai. Trình Giám đốc: đường dẫn file, tổng kinh phí và bằng chữ, danh
      sách ô ⟨chờ chốt⟩ gom theo người giữ số, ghi chú thẩm định chưa giải quyết, cảnh báo
      còn lại của check_memo. File giữ status nháp; Giám đốc tự đổi trạng thái. Chế độ chạy
      thẳng: báo cùng nội dung, không dừng, đi tiếp bước xuất DOCX.
    depends_on: [polish-and-lint]
    inputs:
      - name: memo_path
        type: string
      - name: check_report
        type: object
      - name: review_notes
        type: list[string]

  - name: export-docx
    description: >
      Sau khi Giám đốc duyệt nội dung, chạy "python3 scripts/export_docx.py <memo_path>
      <cùng thư mục>/<trích yếu ngắn>.docx". Bản DOCX là bản để văn thư hoàn thiện số,
      chữ ký, dấu; không sửa tay bản DOCX, sửa file (C) rồi xuất lại.
    script: scripts/export_docx.py
    depends_on: [director-review]
    inputs:
      - name: memo_path
        type: string
    outputs:
      - name: docx_path
        type: string

modes:
  - name: default
    body: Dừng hai lần, sau lock-parameters và ở director-review; mỗi lần hỏi Giám đốc MỘT câu.
  - name: run-through
    body: >
      Khi user nói "chạy thẳng" hoặc "không cần duyệt" ngay từ đầu. Bỏ cả hai điểm dừng,
      ghi bảng thông số vào mục Kết luận trước, vẫn để ⟨chờ chốt⟩ cho ô không có nguồn,
      và xuất DOCX ở cuối. File (C) giữ status nháp; bản DOCX chỉ là bản để Giám đốc đọc,
      chưa phải bản trình ký khi còn ô ⟨chờ chốt⟩.

integrations:
  - partner: markitdown
    body: >
      Đọc báo giá, ước lượng nỗ lực, tờ trình cũ ở dạng PDF hoặc DOCX. Binary nằm ở
      .venv của skill markitdown trong vault (QN OS/.claude/skills/markitdown/.venv/bin/markitdown),
      không nằm trong PATH. Dự phòng: pdftotext cho PDF, pandoc cho DOCX, textutil cho .doc
      cũ trên macOS; DOCX có mật khẩu thì không đọc được, báo Giám đốc.
  - partner: humanizer
    body: Gỡ dấu hiệu văn máy ở đoạn luận chứng; không áp cho công thức thể thức.
  - partner: review-document
    body: Đọc lạnh file (C) khi tờ trình dài hoặc trình cấp Tập đoàn.
  - partner: write-tech-research
    body: Khi Sự cần thiết cần một bài nghiên cứu có nguồn, viết bài đó riêng rồi trỏ vào Phụ lục 4; tờ trình không chứa bài nghiên cứu.
  - partner: Mở rộng sang loại tờ trình mới
    body: >
      Kéo ba bản thật của loại mới, chưng khuôn thành references/<loại>.md, thêm một khóa
      dưới types của references/memo-types.json, thêm bộ xương ở templates/<loại>/, thêm
      ca hồi quy cho check_memo.py. Script tính kinh phí dùng chung nếu loại mới có khoản chi.

scenarios:
  - need: Xin Tổng Giám đốc duyệt chủ trương và kinh phí thuê ngoài nhân công sản xuất phần mềm cả năm cho nhiều nhóm công việc.
    context: Nhánh operating; đơn giá theo nhóm công việc khác nhau; Phòng Tài chính Kế toán cung cấp ngân sách kế hoạch năm, đã nghiệm thu, còn lại của hợp đồng hiện có.
    action: budget.json một hạng mục mỗi nhóm công việc, khối annual_budget đủ ba số; dán khối ngân sách từ computed.json; Phụ lục 1 sở cứ từng nhóm, Phụ lục 3 KPI tiến độ và chất lượng.
    outcome: Tổng, bằng chữ và ngân sách còn lại sinh cùng một lần, không lệch nhau.
  - need: Xin kinh phí POC với đối tác báo giá bằng ngoại tệ theo ngày công.
    action: Item mang currency và fx.rate_vnd; tờ trình ghi số ngoại tệ, quy đổi tham khảo và câu chốt tỷ giá lúc thanh toán; câu Phạm vi phê duyệt khoanh riêng phần POC; thanh toán theo mốc nghiệm thu.
    outcome: Người duyệt thấy rõ khoản chi tối đa và việc không được cam kết.
  - need: Xin chủ trương dự án đầu tư xây một hệ thống phần mềm có doanh thu, trình cấp Tập đoàn.
    context: Nhánh capital; dự án phải nằm trong kế hoạch đầu tư năm; có bảng dòng tiền ba năm.
    action: Item chia bốn nhóm chi phí, rules điền tỷ lệ giám sát và dự phòng theo định mức hiện hành; khối thông tin chung dự án; bảng tổng mức đầu tư, phân bổ vốn theo quý, NPV, IRR, thời gian hoàn vốn từ computed.json; dòng Căn cứ viện luật hiện hành đã kiểm.
    outcome: Hồ sơ đi qua sáu trục thẩm định mà không bị trả về vì căn cứ hết hiệu lực hay số lệch.
  - need: Giám đốc cần bản trình gấp nhưng chưa có báo giá.
    action: Viết đủ khung, ô tổng kinh phí và các hạng mục để ⟨chờ chốt⟩; không chạy compute-budget với số đoán; báo Giám đốc danh sách số còn thiếu và ai giữ số.
    outcome: Không có con số bịa nào lọt vào bản trình.

anti_patterns:
  - Tự đọc số thành chữ hoặc gõ tay số tiền vào tờ trình thay vì chép từ computed.json.
  - Chép khối thông tin chủ đầu tư, căn cứ pháp luật, chức danh từ tờ trình cũ mà không kiểm lại từng dòng.
  - Ép một tờ trình thí điểm, tổ chức chương trình hay nhân sự vào khuôn đầu tư mua sắm.
  - Viết mục tiêu không có chỉ số, ngưỡng và cách đo.
  - Bỏ câu Phạm vi phê duyệt, để người duyệt hiểu là đang cam kết cả đợt mở rộng.
  - Điền ô ⟨chờ chốt⟩ bằng phỏng đoán, hoặc bịa báo giá, ngân sách, số hiệu văn bản để lấp chỗ trống.
  - Cho humanizer viết lại công thức thể thức như "kính trình", "xem xét, phê duyệt", "./.".
  - Sửa tay bản DOCX thay vì sửa file (C) rồi xuất lại.
```
