---
name: solve-problem
description: Giải một vấn đề công việc khó, mới hoặc đang kẹt bằng cách suy luận từ nguyên lý gốc (first principles), biên dịch theo AIP thành đồ thị mười hai nút của hoạt động Hỗ trợ quyết định. Lọc vấn đề nhỏ ra ngoài, viết mục tiêu thành kết quả cần đạt, liệt kê mọi điều đang tin rồi đánh dấu từng dòng là đã kiểm hay thừa hưởng, truy nguồn gốc từng giới hạn, dựng phương án chỉ từ các dòng đã kiểm, chạy năm bước hỏi lại yêu cầu, xóa, đơn giản hóa, tăng tốc, tự động hóa, gắn phép thử cỡ nhỏ, cho script soát tờ phân tích, chất vấn phương án rồi trình Giám đốc chọn. Dùng khi user nói "giải quyết vấn đề này", "vấn đề này đang kẹt", "bế tắc", "tìm cách khác", "nghĩ lại từ đầu", "phân tích từ gốc", "first principles", "tại sao cứ phải làm thế này", "solve this problem". KHÔNG dùng cho vấn đề nhỏ và quen đã có cách làm, cho lỗi trong mã nguồn, cho việc chất vấn một kế hoạch đã có, hay khi phương án đã có và chỉ cần trình.
vong_nghien_cuu: khong
gates: []
techniques: [first-principles, question-delete-simplify-order, take-vs-fact, poka-yoke, aip-skill-graph]
inputs:
  - "một vấn đề công việc của Giám đốc chưa có lời giải, kèm cách làm đang định dùng nếu có"
compatibility: Claude Code trên máy Mac; cần python3; chạy từ bản cài trong QN OS/.claude/skills của vault.
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Phần đầu của hoạt động Hỗ trợ quyết định: đi từ một vấn đề chưa có lời giải tới các phương án
  dựng từ những điều đã kiểm được. Lỗi cần chặn: chép lại cách làm cũ kèm mọi giả định của nó,
  ghi công cụ vào chỗ của mục tiêu, coi một thói quen là giới hạn thật, và tối ưu một bước lẽ ra
  phải xóa. Sản phẩm là một tờ phân tích vấn đề, ghi thành JSON theo bộ xương
  templates/problem-sheet/problem-sheet.json; scripts/check_problem_sheet.py soát tờ và dựng bản
  một trang cho Giám đốc đọc. Mọi lệnh "scripts/..." chạy từ thư mục của skill; đường dẫn tờ phân
  tích truyền cho script là đường dẫn tuyệt đối. Lý lẽ chia nút và
  nguồn của phương pháp ở source/README.md.

trigger_when:
  - Giám đốc nêu một vấn đề lớn, mới hoặc đang kẹt và chưa có phương án.
  - Cách làm quen cho kết quả đắt hoặc chậm, và lý do duy nhất để giữ là "xưa nay vẫn làm thế".
  - Giám đốc yêu cầu nghĩ lại một việc từ đầu.

do_not_use_when:
  - Vấn đề nhỏ và quen, đã có cách làm chạy tốt. Làm theo cách đó.
  - Lỗi trong mã nguồn. Chẩn lỗi theo quy trình sửa lỗi.
  - Đã có một kế hoạch và cần chất vấn nó. Dùng grill-with-ontology.
  - Đã có các phương án và chỉ cần trình. Dùng present-options.
  - Đáp án nằm sẵn trong một nguồn. Dùng explain-concept.

scope_and_approval: >
  Chỉ ghi tờ phân tích và bản một trang vào thư mục việc của vault (QN OS/tasks/<tên việc>/assets/).
  Hai điểm chờ Giám đốc: state-goal (xác nhận vấn đề và kết quả cần đạt) và present (chọn phương
  án). Không thi hành phương án nào trong skill này.

steps:
  - name: open-run
    description: >
      Mở vết: "python3 ../write-document/scripts/skill_run_log.py start --skill solve-problem",
      giữ run_id; mỗi nút sau ghi "... step --run <run_id> --node <tên nút> --status ok|fail|skip".
      Tra bài học: "python3 ../revise-from-feedback/scripts/lessons_ledger.py find --address
      solve-problem", áp bài đúng ở nút mà address_hits chỉ.
    outputs:
      - name: run_id
        type: string

  - name: size-problem
    description: >
      Xếp cỡ vấn đề. Vấn đề nhỏ và quen, cách đang có chạy tốt: nói một câu là làm theo cách đó,
      đóng vết và dừng đồ thị, vì đào tới gốc tốn công hơn hẳn chép lại. Vấn đề lớn, mới, đang
      kẹt, cách quen quá đắt, hoặc mọi người cùng tin một điều lâu rồi chưa ai kiểm: đi tiếp. Ghi
      vào vết lý do xếp cỡ bằng --note.
    depends_on: [open-run]
    outputs:
      - name: size
        type: string

  - name: state-goal
    description: >
      Chép bộ xương templates/problem-sheet/problem-sheet.json vào thư mục việc. Điền problem: vấn
      đề viết thành một câu. Điền tool_assumed: cách làm hay công cụ Giám đốc đang định dùng. Điền
      goal: kết quả cần đạt, viết sao cho đạt được bằng nhiều cách khác nhau; goal lặp lại
      tool_assumed thì viết lại. Trình Giám đốc ba dòng này trong một bảng và hỏi một câu để xác
      nhận. Chưa có lời xác nhận thì không đi tiếp.
    depends_on: [size-problem]
    outputs:
      - name: sheet_path
        type: string

  - name: list-beliefs
    description: >
      Liệt kê vào beliefs mọi điều đang tin về vấn đề, mỗi dòng một điều, mỗi dòng một mã (b1,
      b2…). Phải có cả cách làm đang định chép và lý do người ta vẫn làm thế. Lấy từ lời Giám đốc,
      tài liệu của việc, và những điều Claude tự mặc định khi đọc đề bài. Chưa đánh dấu ở nút này.
    depends_on: [state-goal]

  - name: sort-facts
    description: >
      Đánh dấu status cho từng dòng. "checked": kiểm được ngay bây giờ, ghi nguồn vào evidence (tên
      file và tên mục, số đo, văn bản). "inherited": tin vì trước giờ vẫn thế hoặc vì mọi người
      nói thế. Dòng chưa kiểm được trong phiên thì là inherited, không ghi checked kèm nguồn đoán.
      Năm câu hỏi để lộ giả định: điều này tôi chắc đúng nhờ đâu; thứ này làm từ những phần nào;
      ai đặt yêu cầu này; bỏ nó đi thì cái gì hỏng; nếu chưa ai làm việc này thì mình sẽ làm ra
      sao. Một con số nghe như sự thật về sự vật có thể chỉ là sự thật về cái giá người ta từng
      trả; tách hai thứ đó thành hai dòng.
      Căn cứ áp ở nút này: khóa `first-principles` (đào tới điều chắc đúng, không dựa trên một
      niềm tin khác) và `take-vs-fact` (mỗi mệnh đề mang nhãn nguồn gốc).
    depends_on: [list-beliefs]

  - name: trace-limits
    description: >
      Ghi vào limits mọi giới hạn đang chặn lời giải. Mỗi giới hạn điền origin (nó từ đâu ra) và
      set_by (người đặt, nếu biết). kind là "real" khi nguồn gốc là pháp luật, quy định của Tập
      đoàn, hợp đồng đã ký, ngân sách đã duyệt hoặc số đo đã có. kind là "inherited" khi nguồn gốc
      là thói quen, nhà cung cấp quen, mức giá quen, hoặc không ai nhận là mình đặt. Giới hạn
      thật thì thiết kế vòng qua; giới hạn thừa hưởng thì ghi rõ ai có quyền dời nó.
    depends_on: [sort-facts]

  - name: rebuild-answer
    description: >
      Dựng phương án vào options, chỉ từ các dòng checked và các giới hạn real; built_from ghi mã
      những dòng làm nền. Bắt đầu từ các phần và hỏi chúng ghép được thành gì, không bắt đầu từ
      cách làm cũ rồi chỉnh. Cách làm đang dùng vẫn được ghi thành một phương án (in_use: true) nếu
      nó đứng được trên các dòng đã kiểm. Phải có ít nhất một phương án chưa ai đang dùng
      (in_use: false). in_use chỉ nhận true hoặc false.
      Căn cứ áp ở nút này: khóa `first-principles` (lập luận đi lên từ điều đã kiểm).
    depends_on: [trace-limits]

  - name: trim-answer
    description: >
      Với từng phương án, điền trim theo đúng thứ tự năm bước, không đảo. requirements: hỏi lại
      từng yêu cầu, yêu cầu nào cũng phải có tên người đặt. delete: xóa phần và bước xóa được; chưa
      phải thêm lại thứ gì thì xóa chưa đủ. simplify: đơn giản hóa phần còn lại. accelerate: rút
      ngắn vòng làm của phần còn lại. automate: tự động hóa, làm sau cùng. Bước nào không đổi gì
      thì ghi rõ "không đổi" kèm lý do, không để trống.
      Căn cứ áp ở nút này: khóa `question-delete-simplify-order` (không tối ưu hay tự động hóa một
      bước trước khi hỏi nó có nên tồn tại).
    depends_on: [rebuild-answer]

  - name: plan-small-test
    description: >
      Mỗi phương án điền small_test: một phép thử cỡ nhỏ làm được trước khi cam kết, nói rõ thử
      trên cái gì, trong bao lâu, kết quả nào thì bỏ phương án.
    depends_on: [trim-answer]

  - name: check-sheet
    description: >
      Chạy "python3 scripts/check_problem_sheet.py check <tờ phân tích>". Script chặn khi: thiếu
      vấn đề hoặc mục tiêu, mục tiêu lặp lại công cụ, dòng chưa đánh dấu, dòng đã kiểm thiếu
      nguồn, không có dòng thừa hưởng nào, giới hạn thiếu nguồn gốc, phương án dựng trên dòng chưa
      kiểm, phương án thiếu phép thử hoặc thiếu một trong năm bước, không có phương án nào chưa ai
      dùng. Còn lỗi thì quay về đúng nút sinh ra lỗi. Sạch thì chạy "python3
      scripts/check_problem_sheet.py render <tờ phân tích>" và ghi kết quả thành file markdown cạnh
      file JSON.
      Căn cứ áp ở nút này: khóa `poka-yoke` (tờ chưa đủ thì máy chặn, không trông vào người nhớ)
      và `aip-skill-graph` (phần đếm được giao script).
    script: scripts/check_problem_sheet.py
    depends_on: [plan-small-test]
    outputs:
      - name: page_path
        type: string

  - name: grill-answer
    description: >
      Gọi skill grill-with-ontology trên các phương án vừa dựng: tên gọi có đúng tên chuẩn trong
      ontology không, phương án có trái một quyết định đã chốt không. Điều chỉnh tờ phân tích theo
      kết quả rồi chạy lại check-sheet. Chỉ ghi skip khi Giám đốc nói bỏ bước này.
    depends_on: [check-sheet]

  - name: present
    description: >
      Gửi bản một trang bằng SendUserFile, rồi gọi skill present-options để trình các phương án và
      hỏi Giám đốc một câu chọn phương án. Không thi hành phương án. Đóng vết: "... end --run
      <run_id> --status ok".
    depends_on: [grill-answer]

integrations:
  - partner: grill-with-ontology
    body: Chất vấn phương án ở nút grill-answer.
  - partner: present-options
    body: Trình phương án cho Giám đốc chọn ở nút present.
  - partner: revise-from-feedback
    body: Bài học về skill này ghi bằng lessons_ledger.py với address solve-problem/<nút>.

scenarios:
  - need: Giám đốc nói một quy trình nội bộ mất quá nhiều tuần và định xin thêm người.
    action: state-goal tách kết quả cần đạt (số tuần) khỏi công cụ (thêm người); sort-facts lộ ra số cấp duyệt là dòng thừa hưởng; rebuild-answer có một phương án không thêm người.
    outcome: Giám đốc chọn giữa cách đang định làm và ít nhất một cách chưa ai dùng, mỗi cách kèm phép thử nhỏ.
  - need: Giám đốc hỏi nên đặt tên file báo cáo thế nào.
    action: size-problem xếp là vấn đề nhỏ và quen, trả lời theo quy ước đang có, dừng đồ thị.
    outcome: Không tốn một tờ phân tích cho việc chép là đủ.

anti_patterns:
  - Dựng phương án trước rồi mới liệt kê điều đang tin cho khớp.
  - Ghi checked cho một dòng mà nguồn chỉ là "ai cũng biết".
  - Viết mục tiêu bằng tên công cụ hay tên giải pháp.
  - Tự động hóa hoặc tăng tốc một bước chưa qua câu hỏi có nên xóa.
  - Thi hành phương án khi Giám đốc chưa chọn.
```
