---
name: track-work-progress
description: Rà soát công việc TTCN bốn bước trên GSheet Sản xuất, biên dịch theo AIP thành đồ thị mười bốn nút. Bước 1 kiểm dữ liệu kế hoạch đúng và đủ (khuôn sheet, hợp đồng nội dung, cỡ hạt, dòng biến mất), bước 2 kiểm tiến độ (quá hạn, đứng yên, kế hoạch kỳ trước so với kết quả kỳ này, xanh giả), bước 3 kiểm vướng mắc (cột Khó khăn, vướng mắc ẩn, đối chiếu Signal Brief, phòng im lặng), bước 4 viết bản tổng lược ngắn có link thẳng tới dòng GSheet rồi máy kiểm trước khi ghi vào vault. Dùng khi Giám đốc nói "rà soát công việc", "rà soát tiến độ tháng", "review tiến độ các phòng", hoặc trước giao ban cần bản tổng lược kỳ.
type: pipeline
status: ready
compatibility: Claude Code trên máy Giám đốc; Python của vault (.venv QN OS, có openpyxl, PyYAML, requests); pipeline Quản lý TTCN có sheet_columns.py; state Signal Brief ở ~/.config/qnos/track-signals/.state.json
inputs:
  - "GSheet Sản xuất (bindings.md, MonthlyReportSource.C): hai sheet 1.NV trong tam và 2.BC theo linh vuc"
  - "state Signal Brief (open_items) cho phần đối chiếu vướng mắc"
nap_bat_buoc:
  - "config.yaml của skill (đường pipeline, mã tab GSheet, trần độ dài bản tổng lược, đích ghi)"
  - "references/grading-rules.md khi tới ba nút phán đoán; templates/summary-template.md khi tới nút write-summary"
techniques: [aip-skill-graph, iso-25012-data-quality]
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Mỗi kỳ, trước giao ban, cho Giám đốc một bản tổng lược ngắn trả lời bốn câu hỏi về công việc các
  phòng: kế hoạch khai đã đúng và đủ chưa, tiến độ có đảm bảo không, vướng mắc có gì không, và tóm
  lại phải quyết gì, phải hỏi ai. Số liệu đọc THEO TÊN CỘT từ GSheet Sản xuất; mọi ý trong bản tổng
  lược trỏ thẳng về dòng GSheet. Nút script cho cùng kết quả mỗi lần; ba nút phán đoán (chấm kế hoạch
  so với kết quả, đối chiếu Signal Brief, viết bản tổng lược) có đầu ra đúng khuôn JSON hoặc markdown
  để nút script sau kiểm và dừng khi lệch. Chạy lệnh bằng runner trong config.yaml; mọi script nhận
  --period <work_dir>/period.json và --run <run_id>, tự ghi vết nút của mình.
  Skill viết theo dạng đồ thị thực thi có kiểm lược đồ (khóa `aip-skill-graph`).

trigger_when:
  - Giám đốc nói "rà soát công việc", "rà soát tiến độ tháng", "review tiến độ các phòng".
  - Trước giao ban cần bản tổng lược kỳ, hoặc sau khi các phòng điền xong GSheet tháng.
  - Giám đốc hỏi "phòng nào đang báo đẹp hơn thực tế" hoặc "vướng mắc nào chưa ai khai".

do_not_use_when:
  - Viết báo cáo tháng đầy đủ tám tab cho BGĐ (pipeline monthly-report của dự án Quản lý TTCN).
  - Chỉ cần danh sách dòng sai cỡ hạt hoặc vướng mắc đang mở (granularity_validator.py, issue_extractor.py chạy riêng).
  - Quét tín hiệu email, Telegram, meeting (skill track-signals).

scope_and_approval: >
  GSheet chỉ đọc; skill không sửa GSheet, pipeline hay state Signal Brief. Ghi kết quả trung gian vào
  work_dir của config (ngoài vault) và đúng một file vào vault: bản tổng lược tại output.path, do
  scripts/write_output.py ghi sau khi bản nháp đạt check-summary; model không ghi tay file đó. Khuôn
  sheet lệch thì dừng cả quy trình và báo đúng ô, không đọc số. Các phép kiểm khác chỉ cảnh báo, không
  loại dòng nào. Không gửi bản tổng lược ra kênh ngoài; Giám đốc tự quyết gửi phòng nào.

steps:
  - name: start-run
    description: >
      Mở vết: chạy ../write-document/scripts/skill_run_log.py start --skill track-work-progress, giữ run_id. Mọi script
      sau tự ghi vết khi được truyền --run. Ba nút phán đoán ghi vết bằng ../write-document/scripts/skill_run_log.py step
      --run <run_id> --node <tên nút> --status ok|fail NGAY khi xong nút, không gom cuối.
    script: ../write-document/scripts/skill_run_log.py
    outputs:
      - name: run_id
        type: string

  - name: prepare-period
    description: >
      Kéo GSheet Sản xuất về cache pipeline (hoặc nhận --xlsx có sẵn), chốt kỳ (mặc định tháng mới nhất
      của sheet nhiệm vụ trọng tâm), kỳ trước, ngày tham chiếu; ghi period.json. Chạy:
      scripts/prepare_period.py [--month YYYY-MM] [--xlsx file] --run <run_id>; dòng stdout là đường period.json.
    script: scripts/prepare_period.py
    depends_on: [start-run]
    outputs:
      - name: period_path
        type: string
        description: Đường period.json; mọi nút sau đọc file này, không đọc lại config.

  - name: check-sheet-layout
    description: >
      Cổng đầu của bước 1: kiểm khuôn hai sheet nhiệm vụ bằng sheet_columns.py của pipeline. Exit 2 khi
      cột bắt buộc không tìm thấy hoặc thiếu sheet: KHÔNG chạy nút nào phía sau, nhảy tới end-run với
      --status fail và báo Giám đốc đúng các ô trong layout.json. Cột lạ chỉ cảnh báo, vẫn chạy tiếp.
    script: scripts/check_sheet_layout.py
    depends_on: [prepare-period]
    inputs:
      - name: period_path
        type: string
    outputs:
      - name: layout
        type: object
        description: layout.json, gồm pass, blocking, warnings.

  - name: check-plan-data
    description: "Bước 1, dữ liệu kế hoạch đúng và đủ: hợp đồng nội dung, cỡ hạt tên việc, dòng chưa Done biến mất theo phòng; ghi step1.json. Căn cứ áp ở nút này: khóa `iso-25012-data-quality`."
    script: scripts/check_plan_data.py
    depends_on: [check-sheet-layout]
    inputs:
      - name: period_path
        type: string
    outputs:
      - name: step1
        type: object

  - name: check-progress
    description: "Bước 2, phần máy: dòng quá hạn, dòng đứng yên, cặp kế hoạch kỳ trước so với kết quả kỳ này; ghi step2_raw.json."
    script: scripts/check_progress.py
    depends_on: [check-sheet-layout]
    inputs:
      - name: period_path
        type: string
    outputs:
      - name: step2_raw
        type: object

  - name: grade-plan-vs-result
    description: >
      Nút phán đoán: chấm MỌI cặp trong step2_raw.json.pairs theo bốn nhãn của references/grading-rules.md
      (mục grade-plan-vs-result), ghi grades.json cạnh period.json. Nhãn là take của máy chấm.
    depends_on: [check-progress]
    inputs:
      - name: step2_raw
        type: object
    outputs:
      - name: grades
        type: object
        description: "{ref: {label: dat|mot_phan|khong_dat|khong_so_duoc, reason}}"

  - name: conclude-progress
    description: "Bước 2, kết luận: ghép phép kiểm máy với nhãn chấm thành xanh giả, Done mâu thuẫn, dòng trả về bước 1; thiếu nhãn thì dừng. Ghi step2.json."
    script: scripts/conclude_progress.py
    depends_on: [grade-plan-vs-result]
    inputs:
      - name: step2_raw
        type: object
      - name: grades
        type: object
    outputs:
      - name: step2
        type: object

  - name: check-blockers
    description: "Bước 3, phần sheet: vướng mắc đang mở, kéo dài theo dòng việc, thiếu lối ra, vướng mắc ẩn, đề xuất cần BGĐ; ghi step3_raw.json."
    script: scripts/check_blockers.py
    depends_on: [conclude-progress]
    inputs:
      - name: period_path
        type: string
      - name: step2
        type: object
    outputs:
      - name: step3_raw
        type: object

  - name: map-track-signals
    description: >
      Nút phán đoán: đọc mục đang mở của state Signal Brief, giữ mục là vướng mắc của một dòng việc, ghép
      với step3_raw.json theo NỘI DUNG (không khớp theo chữ), ghi signal_map.json theo
      references/grading-rules.md (mục map-track-signals).
    depends_on: [check-blockers]
    inputs:
      - name: step3_raw
        type: object
    outputs:
      - name: signal_map
        type: object
        description: "{items: [{unit, issue, on_sheet, refs}]}"

  - name: conclude-blockers
    description: "Bước 3, kết luận: phòng im lặng và phòng khai thiếu so với Signal Brief; tên phòng lạ thì dừng. Ghi step3.json."
    script: scripts/conclude_blockers.py
    depends_on: [map-track-signals]
    inputs:
      - name: step3_raw
        type: object
      - name: signal_map
        type: object
    outputs:
      - name: step3
        type: object

  - name: write-summary
    description: >
      Nút phán đoán, bước 4: viết draft.md theo templates/summary-template.md từ step1, step2, step3 và
      luật mục write-summary của references/grading-rules.md. Mỗi việc kèm link GSheet lấy từ trường link
      của dòng; không viết mã dòng; ý số đếm ghi "theo kết quả bước N".
    depends_on: [check-plan-data, conclude-progress, conclude-blockers]
    inputs:
      - name: step1
        type: object
      - name: step2
        type: object
      - name: step3
        type: object
    outputs:
      - name: draft_path
        type: string

  - name: check-summary
    description: >
      Bước 4, phần máy: kiểm kết luận lên đầu, đủ mục, độ dài, mỗi ý trỏ nguồn, link trỏ đúng dòng có
      trong kết quả ba bước. Trượt (exit 1) thì quay lại write-summary sửa đúng lỗi máy báo, tối đa hai
      lần viết lại; vẫn trượt thì end-run --status fail và báo lỗi cho Giám đốc.
    script: scripts/check_summary.py
    depends_on: [write-summary]
    inputs:
      - name: draft_path
        type: string
    outputs:
      - name: summary_check
        type: object

  - name: write-output
    description: Ghi bản tổng lược đã đạt vào vault (output.path trong config), file máy sinh; in đường file.
    script: scripts/write_output.py
    depends_on: [check-summary]
    inputs:
      - name: draft_path
        type: string
    outputs:
      - name: output_path
        type: string

  - name: end-run
    description: >
      Đóng vết: ../write-document/scripts/skill_run_log.py end --run <run_id> --status ok|fail. Trả Giám đốc đường file
      bản tổng lược và phần Kết luận; nếu dừng ở cổng khuôn sheet thì trả danh sách ô lệch.
    script: ../write-document/scripts/skill_run_log.py
    depends_on: [write-output]
    inputs:
      - name: run_id
        type: string
      - name: output_path
        type: string

integrations:
  - partner: pipeline Quản lý TTCN
    body: >
      sheet_columns.py giữ khuôn cột và cổng khuôn sheet; contract_validator.py đọc dòng theo tên cột và
      chạy hợp đồng nội dung; granularity_validator.py kiểm cỡ hạt; serve_dashboard_v2.py kéo GSheet và
      trích dòng. Skill gọi các module này qua scripts/task_rows.py, không chép logic.
  - partner: issue_extractor (03 Projects/Quản lý TTCN/08 System/neo4j)
    body: Tách câu và khóa vướng mắc của cột Khó khăn theo luật object Issue; check-blockers dùng lại.
  - partner: skill track-signals
    body: Chỉ đọc open_items trong state của skill; nút map-track-signals đối chiếu theo nội dung.
  - partner: đồ thị ngữ cảnh (Neo4j)
    body: Vết chạy ghi vào traces/skill-runs.jsonl của harness; nạp bằng tools/load_skill_graph_to_neo4j.py --skill track-work-progress của kho qnos-harness.

scenarios:
  - need: Các phòng đã điền xong tháng, sáng thứ hai trước giao ban.
    action: >
      Khuôn đạt, ba bước chạy, bản tổng lược đạt check-summary ở lần đầu, write-output ghi
      "(C) Rà soát công việc — <kỳ>.md" vào 03 Monthly Reports.
    outcome: Giám đốc mở một file, thấy việc phải quyết và phòng phải hỏi, bấm link tới đúng dòng GSheet.
  - need: Một phòng sửa đè ô tiêu đề, ô A2 của sheet lĩnh vực thành "ƒ".
    context: check-sheet-layout không tìm thấy cột Tháng và cột Đơn vị.
    action: >
      check-sheet-layout exit 2, không nút nào sau chạy, end-run --status fail, Giám đốc nhận danh sách ô
      cần sửa. Muốn rà ngay thì sửa hai ô trên một bản xlsx sao chép rồi chạy lại với --xlsx.
    outcome: Không có số nào đọc lệch lọt vào bản tổng lược.
  - need: Bản nháp còn mã dòng dạng dept:347 hoặc một ý không có link.
    action: check-summary trượt, write-summary sửa đúng các lỗi máy báo rồi chạy lại; chưa đạt thì không ghi file.
    outcome: Mọi ý trong file cuối trỏ được về một dòng GSheet hoặc ghi rõ là số đếm của bước nào.

anti_patterns:
  - "Đọc cột theo vị trí. Phòng chèn một cột là mọi trường phía sau lệch mà không ai báo; luôn đọc qua sheet_columns hoặc contract_validator.read_sheet."
  - "Khớp vướng mắc Signal Brief với sheet theo chữ của tên sản phẩm; sinh khớp nhầm."
  - "Coi đứng yên là trễ khi chưa xem kết quả: % là tiến độ của phase hiện tại."
  - "Lấy trạng thái phòng tự báo làm kết quả chấm: dòng báo Done mà ghi chưa thực hiện là không đạt."
  - "Viết mã dòng tự chế vào bản tổng lược thay cho link GSheet."
  - "Thêm phát hiện mới ở bước 4 mà ba bước trước không có."
```
