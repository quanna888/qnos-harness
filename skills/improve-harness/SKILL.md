---
name: improve-harness
description: Sửa hoặc thêm một thành phần của harness (skill, chế độ, script, luật, hook, luồng) theo luật "một việc, một cách làm", biên dịch theo AIP thành đồ thị bảy nút. Trước khi sửa, lập bảng mọi thành phần đang làm cùng việc, mỗi dòng ghi gỡ, nhập vào cách mới, hoặc giữ kèm lý do là việc khác; Giám đốc duyệt bảng rồi mới sửa; script soát bảng đã xử lý hết rồi mới báo xong. Dùng khi user nói "sửa skill", "thêm skill", "thêm luồng", "nối skill", "cách làm mới", "gộp skill", "dọn harness", "lập bảng trùng việc", hoặc khi Claude sắp tạo một skill, chế độ hay script mới trong qnos-harness. KHÔNG dùng để sửa một sản phẩm theo góp ý hay viết luật cho agent.
vong_nghien_cuu: khong
gates: []
techniques: [poka-yoke, aip-skill-graph]
inputs:
  - "thay đổi định làm trong harness, hoặc lệnh lập bảng trùng việc cho cả bộ skill"
compatibility: Claude Code trên máy Mac; cần python3 và repo qnos-harness ở ~/Projects/qnos-harness.
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Đóng khuôn việc sửa harness sao cho mỗi hoạt động trên mỗi sản phẩm chỉ còn một cách làm
  (CLAUDE.md của qnos-harness, điều 9). Lỗi cần chặn: dựng cách làm mới mà không gỡ cách cũ, hoặc
  tạo skill thứ hai cho việc một skill đã làm. Lập bảng và quyết từng dòng là phán đoán của agent
  và của Giám đốc; liệt kê thành phần và soát bảng đã xử lý hết là script
  scripts/map_same_job.py. Mọi lệnh "scripts/..." chạy từ thư mục của skill. Lý lẽ chia nút ở
  source/README.md.

trigger_when:
  - Claude sắp tạo hoặc sửa một skill, chế độ, script, luật, hook hay luồng trong qnos-harness.
  - Giám đốc yêu cầu dọn, gộp, hoặc lập bảng trùng việc cho bộ skill.

do_not_use_when:
  - Sửa một sản phẩm (văn bản, slide, artifact) theo góp ý. Dùng revise-from-feedback.
  - Viết hoặc sửa luật cho agent trong một file CLAUDE.md. Dùng write-agent-rules.
  - Sửa lỗi gõ hay một câu trong tài liệu của harness mà không đổi cách làm việc nào.

scope_and_approval: >
  Chỉ ghi trong repo qnos-harness và file bảng đặt ở thư mục việc của vault. Một điểm chờ Giám
  đốc: approve-table trước khi sửa. Không gỡ hay gộp thành phần nào chưa có dòng được duyệt.
  Không commit, không make release khi Giám đốc chưa ra lệnh.

steps:
  - name: open-run
    description: >
      Mở vết: "python3 ../write-document/scripts/skill_run_log.py start --skill improve-harness",
      giữ run_id; mỗi nút sau ghi "... step --run <run_id> --node <tên nút> --status ok|fail|skip".
      Tra bài học: "python3 ../revise-from-feedback/scripts/lessons_ledger.py find --address
      improve-harness", áp bài đúng ở nút mà address_hits chỉ. Ghi một câu thay đổi định làm:
      hoạt động nào, trên sản phẩm nào, thêm hay sửa gì.
    outputs:
      - name: run_id
        type: string
      - name: change
        type: string

  - name: list-components
    description: >
      Chạy "python3 scripts/map_same_job.py list". Script in mọi skill kèm hoạt động (đọc từ bảng
      hoạt động trong CLAUDE.md của harness), đối tượng, đầu vào, câu mô tả đầu; các nhóm skill
      cùng hoạt động; và script cùng tên nằm ở nhiều skill kèm số bản khác nhau.
      Căn cứ áp ở nút này: khóa `aip-skill-graph` (phần đếm được trên tên và frontmatter giao script, không để model tự liệt kê).
    script: scripts/map_same_job.py
    depends_on: [open-run]
    outputs:
      - name: components
        type: object

  - name: map-same-job
    description: >
      Với thay đổi định làm (hoặc với từng nhóm khi lập bảng cho cả bộ), đọc SKILL.md của mọi thành
      phần cùng hoạt động hoặc cùng sản phẩm, cả chế độ trong skill, script trùng tên, luật và luồng
      trong workflows/. Ghi bảng JSON, mỗi thành phần một dòng: component, action (gỡ, nhập vào,
      giữ), reason, into khi nhập vào. Lý do "giữ" phải nói việc khác ở đâu: đầu vào khác, sản phẩm
      khác hay hoạt động khác, kèm câu trích từ SKILL.md. Hai thành phần cùng nhận một đầu vào và
      cùng ra một sản phẩm thì không được cùng "giữ". Chạy "python3 scripts/map_same_job.py check
      --table <bảng>" tới khi sạch.
    script: scripts/map_same_job.py
    depends_on: [list-components]
    outputs:
      - name: table_path
        type: string

  - name: approve-table
    description: >
      Dựng bảng thành file markdown mở xem được cạnh file JSON, gửi bằng SendUserFile ngay trước câu
      hỏi và ghi tên file trong câu hỏi. Mỗi dòng gỡ hay nhập vào nói rõ người dùng mất gì và lệnh
      gọi nào đổi. Hỏi một câu: duyệt bảng hay sửa dòng nào. Chưa có lời duyệt thì không sửa.
    depends_on: [map-same-job]

  - name: apply-changes
    description: >
      Làm theo đúng các dòng đã duyệt: gỡ thư mục và dòng manifest của thành phần bị gỡ, chép phần
      còn dùng vào thành phần nhận, cập nhật bảng hoạt động và bảng đối tượng trong CLAUDE.md của
      harness, sửa mọi chỗ trỏ tới tên cũ (tìm bằng grep trên repo và vault). Thay đổi định làm ban
      đầu làm sau cùng, trên cách làm đã gọn.
    depends_on: [approve-table]

  - name: check-applied
    description: >
      Chạy "python3 scripts/map_same_job.py check --table <bảng> --applied": dòng gỡ mà thành phần
      còn, hoặc dòng nhập vào mà bản cũ còn hay thành phần nhận chưa có, thì quay lại apply-changes. Chạy bộ đề của harness; phép kiểm
      test_skill_tu_viet_khong_trung_viec phải xanh.
      Căn cứ áp ở nút này: khóa `poka-yoke` (bảng chưa xử lý hết thì máy chặn báo xong).
    script: scripts/map_same_job.py
    depends_on: [apply-changes]

  - name: report
    description: >
      Báo Giám đốc: bảng đã duyệt, dòng nào đã làm, kết quả bộ đề, việc còn chờ lệnh (commit,
      make release). Đóng vết: "... end --run <run_id> --status ok".
    depends_on: [check-applied]

integrations:
  - partner: revise-from-feedback
    body: Bài học về harness ghi bằng lessons_ledger.py với address improve-harness/<nút>.

scenarios:
  - need: Sắp thêm skill sửa slide theo comment trên trang duyệt.
    action: list-components cho thấy revise-from-feedback đã sửa mọi sản phẩm theo góp ý; bảng ghi skill mới thành chế độ của revise-from-feedback.
    outcome: Không có skill thứ hai cho hoạt động sửa theo góp ý.
  - need: Giám đốc yêu cầu lập bảng trùng việc cho cả bộ skill.
    action: Lập bảng theo từng nhóm cùng hoạt động và từng script trùng tên, trình Giám đốc trước khi gỡ.
    outcome: Mỗi cặp trùng có một quyết định ghi lý do.

anti_patterns:
  - Dựng cách làm mới rồi mới đi tìm cách cũ, hoặc báo xong khi bảng còn dòng chưa làm.
  - Ghi "giữ" mà lý do chỉ là tên khác hay đã có người dùng.
  - Gỡ hay gộp trước khi Giám đốc duyệt bảng.
  - Tin phép kiểm theo tên là đủ; trùng việc dưới hai tên khác nhau máy không bắt được.
```
