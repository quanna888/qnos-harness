---
name: write-document
description: Viết văn bản gửi người đọc (mọi loại gồm báo cáo, tờ trình, và các loại được đăng ký thêm trong references/report-types.json) theo một pipeline chung năm chặng, biên dịch theo AIP thành đồ thị 27 nút. Chặng 1 chốt mục tiêu (vì sao viết, người đọc cần làm gì, câu chốt, mạch kể) sau một vòng nghiên cứu cách kể và chủ đề; chặng 2 thu thập bằng chứng theo từng luận điểm vào một file dữ liệu; chặng 3 xếp mạch kể vào khuôn của loại văn bản rồi viết; chặng 4 chấm năm lớp (số, hình thức, mục đích, phản biện, giọng văn); chặng 5 khóa bản agent viết, trình Giám đốc duyệt và dựng bản gửi đi. Phần khác nhau giữa các loại văn bản nằm trong gói khuôn đăng ký ở references/report-types.json; loại đã có gói đủ là tờ trình đầu tư mua sắm; loại báo cáo vận hành, loại tham luận chiến lược (ghép lớp thể thức Tham luận với lớp nội dung Chiến lược) và loại bài chào khách hàng có slide (ghép lớp Tham luận với lớp nội dung Chào hàng) và loại tin tuyển dụng có gói chưa đủ. Hai loại góp ý dự thảo văn bản của cấp trên (văn bản góp ý và phát biểu góp ý tại hội nghị, ghép lớp nội dung Góp ý dự thảo với hai lớp thể thức) có gói chưa đủ; cả hai sinh từ một bảng các chỗ đề nghị sửa đã đối chiếu với file dự thảo. Bài có slide chạy trong chuỗi talk-with-slides của run-workflow; bài đã có deck chỉ cần lời nói thì chạy chế độ speech-for-existing-deck. Dùng khi user nói "viết báo cáo", "viết tờ trình", "soạn báo cáo gửi Tổng Giám đốc", "báo cáo tháng", "tờ trình xin kinh phí", "soạn TTr", "tờ trình mua sắm", "xin chủ trương đầu tư", "tờ trình thuê ngoài", "tổng hợp số liệu", "viết script thuyết trình", "viết lời dẫn cho deck", "kịch bản nói cho slide", "viết JD", "viết tin tuyển dụng", "mô tả công việc cho vị trí", "đăng tuyển vị trí", "góp ý dự thảo", "góp ý nghị quyết", "tham gia ý kiến vào dự thảo", "phát biểu góp ý tại hội nghị".
vong_nghien_cuu: co
nap_bat_buoc:
  - "skills/write-document/references/stage-contracts.md"
  - "skills/write-document/references/report-types.json"
  - "file reference và template của loại văn bản, do nút load-type-package trả về"
gates: [lint_document]
techniques: [aip-skill-graph, cold-read-review, take-vs-fact, plain-language, humanizer-signs-of-ai, model-as-source, poka-yoke]
inputs:
  - "một đến hai câu của Giám đốc: người đọc là ai, họ cần quyết hay cần biết điều gì"
  - "nguồn bằng chứng: số đang sống trên GSheet và dashboard của project, số do các phòng giữ, quyết định và tài liệu trong vault, nguồn ngoài từ vòng nghiên cứu"
  - "gói khuôn của loại văn bản trong references/report-types.json"
compatibility: Claude Code trên máy Giám đốc; cần python3; loại xuất DOCX cần pandoc trong PATH; vault QN OS để đọc nguồn và ghi thư mục hồ sơ.
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Mọi báo cáo và tờ trình gửi cấp trên đi cùng một thứ tự làm việc: chốt mục tiêu, thu thập
  đầu vào, dựng theo khuôn, chấm theo tiêu chuẩn, xuất bản gửi đi. Skill này đóng khuôn thứ
  tự đó thành một đồ thị (khóa `aip-skill-graph`), để phần chung chỉ viết một lần và phần riêng của từng loại văn bản
  nằm trong gói khuôn. Mỗi chặng ghi kết quả ra file trong thư mục hồ sơ của văn bản và chặng
  sau chỉ đọc file, nên chặng nào hỏng thì chạy lại từ đúng chặng đó. Nút script cho cùng kết
  quả mỗi lần; nút phán đoán có đầu ra đúng khuôn để nút script sau kiểm. Chặng 6 (rút bài
  học) và các câu hỏi vào đồ thị Neo4j chưa dựng, thiết kế ở mục "Phần đã thiết kế, chưa dựng" của source/README.md.

trigger_when:
  - User nói "viết báo cáo", "viết tờ trình", "soạn báo cáo gửi Tổng Giám đốc", "báo cáo tháng", "tờ trình xin kinh phí", "soạn TTr", "tờ trình mua sắm", "xin chủ trương đầu tư", "tờ trình thuê ngoài", "tổng hợp số liệu".
  - User được gửi một dự thảo của cấp trên để lấy ý kiến và nói "góp ý dự thảo", "góp ý nghị quyết", "tham gia ý kiến vào dự thảo", "phát biểu góp ý tại hội nghị" (loại draft-comment-letter và draft-comment-remarks).
  - User đã có deck và nói "viết script thuyết trình", "viết lời dẫn cho deck", "kịch bản nói cho slide", "lời thuyết minh từng slide" (chế độ speech-for-existing-deck).
  - Cần một văn bản gửi cấp trên mà người đọc phải quyết hoặc phải nắm một điều cụ thể sau khi đọc.
  - Đã có bản nháp và cần chấm lại theo năm lớp trước khi gửi.

do_not_use_when:
  - Loại văn bản chưa có gói khuôn trong references/report-types.json. Nút load-type-package sẽ dừng; đúc gói mới từ chính văn bản thật đang viết, theo hai lớp thể thức và nội dung, rồi mới chạy.
  - Cần bài nghiên cứu công nghệ (skill research-technology).
  - Bài cần cả slide, ví dụ tham luận hay bài chào khách: chạy chuỗi talk-with-slides của run-workflow, chuỗi gọi skill này ở chế độ draft-for-chain và export-only.
  - Chỉ cần rà soát tiến độ các phòng trước giao ban (skill track-work-progress).

scope_and_approval: >
  Chỉ ghi vào thư mục hồ sơ của văn bản trong vault. Không gửi, không nộp, không đăng văn bản
  đi đâu; không commit. Không điền ô ⟨chờ chốt⟩ bằng phỏng đoán: số, tên người, số hiệu văn
  bản, ngày chưa có nguồn thì để nguyên ô và đưa vào danh sách cho Giám đốc. Bốn điểm dừng hỏi
  Giám đốc, mỗi lần MỘT câu bằng văn bản thường, phương án đánh số, phương án khuyến nghị đặt
  đầu, luôn mời Giám đốc tự gõ. Tên khung trình bày không xuất hiện trong văn bản trình. Câu
  văn và số liệu thật không đưa vào repo qnos-harness.

steps:
  - name: start-run
    description: >
      Mở vết: chạy "python3 scripts/skill_run_log.py start --skill write-document", giữ run_id. Mọi
      script sau nhận --run <run_id>. Nút phán đoán và điểm dừng ghi vết bằng "scripts/skill_run_log.py
      step --run <run_id> --node <tên nút> --status ok|fail|skip" NGAY khi xong nút, không gom cuối.
    script: scripts/skill_run_log.py
    outputs:
      - name: run_id
        type: string

  - name: state-purpose
    description: >
      Điểm dừng thứ nhất. Lấy từ Giám đốc sáu thứ, thiếu thứ nào thì hỏi từng câu: tên văn bản,
      loại văn bản, người đọc là ai, sau khi đọc họ cần quyết hay cần biết điều gì, luận đề, và
      tài liệu nguồn. Luận đề là điều Giám đốc muốn người đọc mang về, ghi nguyên văn lời Giám
      đốc trong một đến ba câu; Giám đốc chưa có thì ghi "chưa có". Tài liệu nguồn là các file
      nội bộ chứa nội dung bài (báo cáo đã làm, Chess Move, file trong vault); Giám đốc chưa chỉ
      thì tra vault theo chủ đề và trình danh sách để Giám đốc chọn, không tự chọn. Phần riêng của
      gói khuôn đã trả lời câu nào (ví dụ nguồn dữ liệu sống của báo cáo vận hành) thì không hỏi lại
      câu đó. Với văn bản lặp lại theo kỳ đã có thư mục hồ sơ kỳ trước, đọc goal.md kỳ trước và
      hỏi một câu: giữ nguyên mục tiêu hay đổi.
    depends_on: [start-run]
    outputs:
      - name: raw_purpose
        type: object
        description: Tên văn bản, loại, người đọc, việc người đọc cần làm, luận đề nguyên văn hoặc "chưa có", danh sách tài liệu nguồn, kỳ nếu có.

  - name: load-type-package
    description: >
      Chạy "python3 scripts/load_type_package.py <loại> --run <run_id>". Mã thoát 2 là loại chưa
      có gói khuôn: dừng, báo Giám đốc các loại đã đăng ký và đề xuất đúc gói mới từ chính văn bản đang viết.
      Mã thoát 3 là gói trỏ file không tồn tại: dừng và báo đúng file. Gói có status incomplete
      thì đi tiếp và báo Giám đốc gói còn thiếu phần nào. Sau đó chạy "python3 scripts/dossier.py
      start --root <thư mục project sở hữu văn bản> --title <tên> --type <loại> --reader <người
      đọc> --run <run_id>" để tạo thư mục hồ sơ. Đọc file reference và template của gói.
    script: scripts/load_type_package.py
    depends_on: [state-purpose]
    inputs:
      - name: raw_purpose
        type: object
    outputs:
      - name: type_package
        type: object
        description: Khuôn, khối bắt buộc, script tính, soát, xuất của loại; phần gói còn thiếu.
      - name: dossier_path
        type: string

  - name: query-past-documents
    description: >
      Chạy "python3 scripts/query_graph.py past-documents --type <loại> --reader <người đọc> --run
      <run_id>". Kết quả là các văn bản cùng loại gửi cùng người đọc: mạch kể đã dùng, kết quả, câu
      người duyệt hỏi lại. Danh sách rỗng là kết quả hợp lệ; khi đó đi tiếp chỉ với kết quả nghiên cứu.
      Văn bản cũ chỉ dùng để học hình thức (cách chia phần, câu người duyệt hỏi lại); số liệu và
      luận điểm của văn bản cũ không được dùng làm nguồn, vì có thể đã lỗi thời.
    script: scripts/query_graph.py
    depends_on: [load-type-package]
    outputs:
      - name: past_documents
        type: list[object]

  - name: research-storytelling
    description: >
      Giao agent researcher tìm bài thật cùng thể loại trước (ví dụ tham luận tại hội nghị của
      doanh nghiệp lớn cho loại Tham luận) và rút cấu trúc cùng tỷ trọng từng phần từ đó; sau đó
      mới tìm khung trình bày lý thuyết hợp với loại văn bản và người đọc, mỗi khung kèm nguồn
      dẫn được. Không áp thông lệ của thể loại khác (trình hội đồng quản trị) vào bài nói hội nghị. Tra 06 Ontology/foundations.md trước; khung chưa có trong kho thì
      ghi vào danh sách đề nghị đăng ký nháp, không tự dùng như đã chốt. Nút này chạy một lần cho
      mỗi loại văn bản: nếu thư mục learned_root của gói đã có kết quả nghiên cứu cách kể của loại
      thì đọc lại và ghi vết skip. Chỉ một vòng nghiên cứu, không lặp.
    depends_on: [load-type-package]
    outputs:
      - name: storytelling_digest
        type: string
        description: Bản tóm có dẫn nguồn về cách kể cho loại văn bản này.

  - name: research-topic
    description: >
      Giao agent researcher tìm khái niệm và thông lệ tốt của chính chủ đề văn bản, gồm nguồn trong
      vault và nguồn ngoài, mỗi ý kèm xuất xứ và có mục khoảng trống. Lưu bản tóm vào thư mục hồ
      sơ. Chỉ một vòng nghiên cứu. Văn bản lặp lại theo kỳ giữ nguyên mục tiêu thì ghi vết skip.
    depends_on: [load-type-package]
    outputs:
      - name: topic_digest
        type: string

  - name: propose-storylines
    description: >
      Luận đề của Giám đốc có trong raw_purpose thì dựng MỘT mạch kể: câu chốt giữ ý của luận đề
      (chỉ gọt câu chữ, không đổi ý, không thêm ý), luận điểm lấy từ tài liệu nguồn; kết quả nghiên
      cứu cách kể và chủ đề chỉ dùng để xếp thứ tự, tỷ trọng và bổ sung bằng chứng. Luận đề là
      "chưa có" thì đề xuất tối đa ba phương án mạch kể. Mỗi phương án có câu chốt viết sẵn thành
      một câu, ba đến năm luận điểm theo thứ tự, bằng chứng mỗi luận điểm cần, và khung nó dựa vào. Mỗi
      phương án xếp theo mạch nội dung của gói khuôn đã nạp (khối, thứ tự, tỷ trọng gợi ý) và ghi
      tỷ trọng dự kiến cạnh từng luận điểm; phương án nào lệch tỷ trọng của khuôn thì nói rõ lệch
      ở đâu. Cấu trúc không lấy từ khung kết luận trước: khung đó chỉ áp cho câu trả lời Claude
      gửi Giám đốc. Ghi phạm vi luận đề thành một câu và chỉ giữ luận điểm, giải pháp nằm trong
      phạm vi đó. Giải pháp viết ở mức chi tiết mà khuôn nội dung cho phép. Lời xin hay đề xuất
      không đặt ở câu mở. Phương án
      khuyến nghị đặt đầu kèm lý do và cái giá. Dùng kết quả của past_documents nếu có: mạch kể nào
      từng được duyệt, câu nào người duyệt từng hỏi lại.
    depends_on: [query-past-documents, research-storytelling, research-topic]
    inputs:
      - name: raw_purpose
        type: object
      - name: past_documents
        type: list[object]
      - name: storytelling_digest
        type: string
      - name: topic_digest
        type: string
    outputs:
      - name: storyline_options
        type: list[object]

  - name: lock-goal
    description: >
      Điểm dừng thứ hai. Giám đốc chọn một phương án hoặc tự gõ. Ghi phương án đã chọn vào goal.md
      của thư mục hồ sơ theo khuôn templates/goal.md, rồi chạy "python3 scripts/dossier.py set
      --dossier <thư mục hồ sơ> storyline_key=<mã mạch kể>". Nút này cũng là đích của hai cạnh lùi:
      từ check-counter-evidence khi bằng chứng trái với câu chốt, và từ check-purpose khi người đọc
      lần đầu không rút ra được câu chốt.
    depends_on: [propose-storylines]
    inputs:
      - name: storyline_options
        type: list[object]
      - name: dossier_path
        type: string
    outputs:
      - name: goal_path
        type: string

  - name: plan-evidence
    description: >
      Với từng luận điểm trong goal.md, lập các dòng bằng chứng cần lấy trong evidence.json theo
      khuôn ở references/stage-contracts.md mục 2: mỗi dòng gắn đúng một luận điểm và xếp vào một
      trong bốn loại nguồn live, owner-held, vault, external. Bằng chứng không gắn được vào luận
      điểm nào thì không ghi. Bằng chứng nằm ngoài dòng "Phạm vi" của goal.md thì không ghi, kể cả
      khi nguồn cùng file (ví dụ Chess Move có nhiều mục tiêu thì chỉ lấy phần của mục tiêu bài
      đang nói).
    depends_on: [lock-goal]
    inputs:
      - name: goal_path
        type: string
    outputs:
      - name: evidence_path
        type: string

  - name: find-evidence-in-graph
    description: >
      Chạy "python3 scripts/query_graph.py evidence --dossier <thư mục hồ sơ> --run <run_id>". Kết
      quả là việc, vướng mắc, hệ thống, phòng liên quan tới từng luận điểm và bằng chứng kỳ trước
      của cùng văn bản. Danh sách rỗng là kết quả hợp lệ; khi đó các nút sau đọc thẳng nguồn.
    script: scripts/query_graph.py
    depends_on: [plan-evidence]
    outputs:
      - name: graph_candidates
        type: list[object]

  - name: pull-live-data
    description: >
      Với các dòng source_kind là live: đọc CLAUDE.md của project sở hữu văn bản để biết script kéo
      số có sẵn và PHẢI dùng script đó, không tự viết lại đường kéo. Kéo trong cùng lượt, ghi giá
      trị, link ô và giờ kéo vào trường source. Nguồn không truy cập được thì ghi status unreachable.
    parallel: true
    depends_on: [find-evidence-in-graph]
    inputs:
      - name: evidence_path
        type: string

  - name: read-vault-sources
    description: >
      Với các dòng source_kind là vault và external: đọc quyết định và tài liệu trong vault, trích
      kèm tên file và tên mục; nguồn ngoài lấy từ bản tóm nghiên cứu của chặng 1, không tìm lại.
      Ký ức không phải nguồn: mệnh đề nào chưa mở file kiểm thì chưa được ghi available.
    parallel: true
    depends_on: [find-evidence-in-graph]
    inputs:
      - name: evidence_path
        type: string
      - name: topic_digest
        type: string

  - name: list-missing-by-owner
    description: >
      Chạy "python3 scripts/evidence.py missing --dossier <thư mục hồ sơ> --run <run_id>". Kết quả
      gom các dòng đang chờ theo người giữ. Báo Giám đốc một lần cho mỗi phòng. Pipeline không
      dừng: ô chưa có số ghi ⟨chờ chốt⟩ trong văn bản.
    script: scripts/evidence.py
    depends_on: [pull-live-data, read-vault-sources]
    outputs:
      - name: missing_by_owner
        type: object

  - name: compute-derived
    description: >
      Loại văn bản có script tính riêng trong gói (scripts.compute, ví dụ compute_budget.py của tờ
      trình) thì làm theo file reference của loại: lập file đầu vào của script, chạy script, rồi
      chép các giá trị script trả về thành các dòng trong evidence.json. Mọi loại đều chạy "python3
      scripts/evidence.py derive --dossier <thư mục hồ sơ>" để tính các dòng có formula. Agent
      không tự tính tổng, tỷ lệ hay chênh lệch. Nút này là đích của cạnh lùi từ check-numbers.
    script: scripts/evidence.py
    depends_on: [list-missing-by-owner]
    inputs:
      - name: evidence_path
        type: string
      - name: type_package
        type: object
    outputs:
      - name: evidence_path
        type: string
        description: File dữ liệu đã có đủ số dẫn xuất.

  - name: check-counter-evidence
    description: >
      Tìm bằng chứng đi ngược từng luận điểm và ghi vào evidence.json với relation contradicts.
      Chạy "python3 scripts/evidence.py validate --dossier <thư mục hồ sơ> --run <run_id>". Mã thoát
      1 là sai khuôn: sửa file rồi chạy lại. Mã thoát 4 là có luận điểm bị bằng chứng trái: đi
      cạnh lùi về lock-goal, trình Giám đốc bằng chứng trái và hỏi sửa mạch kể thế nào. Luận điểm
      chưa có bằng chứng thì báo trong danh sách chờ, không dừng.
      Căn cứ áp ở nút này: khóa `take-vs-fact`.
    script: scripts/evidence.py
    depends_on: [compute-derived]
    outputs:
      - name: evidence_report
        type: object

  - name: map-storyline-to-template
    description: >
      Lập bảng xếp: mỗi luận điểm nằm ở mục nào của khuôn, mục bắt buộc nào của khuôn không có
      luận điểm, luận điểm nào khuôn không có mục chứa. Khuôn thắng mạch kể về thứ tự mục và khối
      bắt buộc; mạch kể thắng khuôn về câu mở mỗi mục và điều được nhấn mạnh. Gói có
      review_mapping_before_draft là true thì trình Giám đốc bảng xếp và hỏi một câu trước khi viết.
    depends_on: [check-counter-evidence]
    inputs:
      - name: goal_path
        type: string
      - name: type_package
        type: object
    outputs:
      - name: mapping
        type: list[object]

  - name: draft-document
    description: >
      Chép template của gói thành "(C) <tên văn bản>.md" trong thư mục hồ sơ, rồi viết từng mục
      theo bảng xếp và file reference của loại. Con số trong câu lấy từ evidence.json; cần thêm số
      thì quay lại chặng 2, không viết tạm. Dòng status waiting ghi ⟨chờ chốt⟩. Giao agent
      report-writer nếu loại là báo cáo từ dữ liệu sống. Nút này là đích của cạnh lùi từ check-form
      và check-voice.
      Căn cứ áp ở nút này: khóa `plain-language`. Khung kết luận trước chỉ dành cho câu trả lời
      gửi Giám đốc, không dùng làm xương văn bản; thứ tự mục lấy từ khuôn nội dung của loại.
    depends_on: [map-storyline-to-template]
    inputs:
      - name: mapping
        type: list[object]
      - name: evidence_path
        type: string
      - name: type_package
        type: object
    outputs:
      - name: draft_path
        type: string

  - name: check-numbers
    description: >
      Lớp chấm số. Loại có script soát riêng trong gói (scripts.check) thì chạy script đó theo file
      reference của loại. Loại khác chạy "python3 scripts/check_draft.py numbers --dossier <thư mục
      hồ sơ> --draft <draft_path> --run <run_id>". Có số lệch hoặc số mà file dữ liệu không có thì
      đi cạnh lùi về compute-derived: đưa số vào file dữ liệu kèm nguồn, hoặc xóa số khỏi bài.
      Căn cứ áp ở nút này: khóa `poka-yoke`.
    script: scripts/check_draft.py
    depends_on: [draft-document]
    inputs:
      - name: draft_path
        type: string
      - name: evidence_path
        type: string
    outputs:
      - name: findings_path
        type: string

  - name: check-form
    description: >
      Lớp chấm hình thức. Loại có script soát riêng thì kết quả của script đó dùng cho cả lớp này.
      Loại khác chạy "python3 scripts/check_draft.py form --dossier <thư mục hồ sơ> --draft
      <draft_path> --type <loại> --run <run_id>"; lệnh này bắt cả lần nhắc đầu của một giải pháp thiếu dạng
      "Tên: Nghĩa". Mọi loại chạy thêm "python3
      ~/Projects/qnos-harness/gates/lint_document.py <draft_path>" và đưa lỗi máy về 0. Thiếu khối
      bắt buộc, hoặc một luận điểm trong goal.md không được mục nào nêu, thì đi cạnh lùi về draft-document.
    script: scripts/check_draft.py
    depends_on: [check-numbers]
    inputs:
      - name: draft_path
        type: string
      - name: type_package
        type: object
    outputs:
      - name: findings_path
        type: string

  - name: check-purpose
    description: >
      Lớp chấm mục đích, chạy bằng một agent riêng không mang ngữ cảnh của phiên viết, theo cách
      ghi ở references/stage-contracts.md mục 4. Agent chỉ nhận đường dẫn bản nội dung và trả lời
      bốn câu: câu chốt là gì, người đọc phải làm gì, các luận điểm chính là gì, và với mỗi tên vấn đề
      và tên giải pháp, việc gì thay đổi, từ đâu sang đâu. Tên nào agent không nói lại được thì ghi
      không đạt và lùi về draft-document. So câu trả lời với
      goal.md, ghi từng dòng mục tiêu là đạt hay không đạt vào findings.json với layer purpose.
      Không đạt lần đầu thì sửa bản nháp; sau một vòng sửa mà agent vẫn không nói lại được câu chốt
      thì đi cạnh lùi về lock-goal.
    depends_on: [check-form]
    inputs:
      - name: draft_path
        type: string
      - name: goal_path
        type: string

  - name: challenge-as-approver
    description: >
      Lớp phản biện, chạy bằng một agent riêng đóng vai người duyệt. Agent chấm theo các trục ở
      file reference của loại và các câu người duyệt từng hỏi lại trong past_documents hoặc file
      bài học của loại nếu có. Điểm yếu nào có nguồn để sửa thì sửa; không có nguồn thì đưa vào
      danh sách câu hỏi cho Giám đốc. Ghi kết quả vào findings.json với layer challenge.
      Căn cứ áp ở nút này: khóa `cold-read-review`.
    depends_on: [check-purpose]
    inputs:
      - name: draft_path
        type: string
      - name: type_package
        type: object
    outputs:
      - name: review_notes
        type: list[string]

  - name: check-voice
    description: >
      Lớp chấm giọng văn, chạy bằng một agent riêng, theo bảng ở references/stage-contracts.md mục
      4. Loại chưa có văn bản mẫu nào thì chỉ chấm theo luật cấm ở Tầng 5 của
      ~/.claude/rules/common/communication-style.md và qua skill humanizer cho đoạn luận chứng, giữ
      nguyên công thức thể thức. Loại đã có từ ba văn bản mẫu thì so với file mẫu giọng trong
      learned_root; câu lệch giọng ở mức nặng đi cạnh lùi về draft-document. Tính gộp mọi cạnh lùi,
      mỗi lần chạy đi tối đa hai vòng; hết hai vòng thì dừng sửa và đưa lỗi còn lại sang director-review.
      Căn cứ áp ở nút này: khóa `humanizer-signs-of-ai`.
    depends_on: [challenge-as-approver]
    inputs:
      - name: draft_path
        type: string

  - name: freeze-agent-draft
    description: >
      Chạy "python3 scripts/dossier.py freeze --dossier <thư mục hồ sơ> --draft <draft_path>". Bản
      agent-draft.md bị khóa chỉ đọc, là mốc để sau này đo Giám đốc phải sửa bao nhiêu câu. Không
      xóa, không sửa, không khóa lại bản này.
    script: scripts/dossier.py
    depends_on: [check-voice]
    inputs:
      - name: draft_path
        type: string
    outputs:
      - name: frozen_path
        type: string

  - name: director-review
    description: >
      Điểm dừng thứ ba. Trình Giám đốc một bảng tóm tắt đủ chín mục: (1) chế độ chạy đã dùng
      (default, recurring hoặc check-only); (2) đường dẫn file và trạng thái nháp; (3) câu chốt;
      (4) khuôn đã dùng và nguồn của khuôn (gói khuôn của loại trong references/report-types.json);
      (5) bảng nguồn số lấy từ evidence.json: chỉ tiêu, nguồn, thời điểm kéo, đã khớp hay chưa;
      (6) kết quả năm lớp chấm, mỗi lớp ghi một trong ba trạng thái đã kiểm, chưa kiểm, không kết
      luận được; (7) nút ghi vết skip và lý do; (8) căn cứ đã áp và quyết định đổi vì căn cứ đó;
      (9) ô ⟨chờ chốt⟩ gom theo người giữ cùng điểm yếu chưa giải quyết của lớp phản biện. File giữ
      status nháp; Giám đốc sửa thẳng trên file (C) và tự đổi trạng thái.
    depends_on: [freeze-agent-draft]
    inputs:
      - name: draft_path
        type: string
      - name: findings_path
        type: string
      - name: missing_by_owner
        type: object
      - name: review_notes
        type: list[string]

  - name: export-format
    description: >
      Sau khi Giám đốc duyệt nội dung, chạy "python3 scripts/export_format.py --type <loại> --draft
      <draft_path> --out <thư mục hồ sơ>/<tên file gửi đi> --run <run_id>". Mã thoát 2 là loại chưa
      có đường xuất: báo Giám đốc và dừng ở file (C). Không sửa tay bản đã xuất; sửa file (C) rồi
      xuất lại.
      Căn cứ áp ở nút này: khóa `model-as-source`.
    script: scripts/export_format.py
    depends_on: [director-review]
    inputs:
      - name: draft_path
        type: string
    outputs:
      - name: export_path
        type: string

  - name: receive-sent-version
    description: >
      Điểm dừng thứ tư. Hỏi Giám đốc một câu: bản gửi đi có sửa ngoài vault không. Có thì nhờ
      Giám đốc thả file cuối vào thư mục hồ sơ; không thì bản đã xuất là bản gửi đi. Ghi ngày gửi
      bằng "python3 scripts/dossier.py set --dossier <thư mục hồ sơ> sent_at=<YYYY-MM-DD>" khi Giám
      đốc xác nhận đã gửi. Giám đốc chưa gửi thì ghi vết skip và đi tiếp.
    depends_on: [export-format]
    inputs:
      - name: export_path
        type: string

  - name: end-run
    description: >
      Đóng vết: "python3 scripts/skill_run_log.py end --run <run_id> --status ok|fail". Trả Giám
      đốc đường thư mục hồ sơ, đường bản gửi đi, danh sách ô ⟨chờ chốt⟩ còn lại. Rồi chiếu đồ thị
      skill vào Neo4j bằng script load_skill_graph_to_neo4j.py --skill write-document ở thư mục 00
      Notes/01 Working/neo4j của vault; Neo4j tắt thì bỏ qua và ghi một dòng cảnh báo.
    script: scripts/skill_run_log.py
    depends_on: [receive-sent-version]
    inputs:
      - name: run_id
        type: string
      - name: dossier_path
        type: string

modes:
  - name: default
    body: >
      Dừng bốn lần: state-purpose, lock-goal, director-review, receive-sent-version; loại có
      review_mapping_before_draft dừng thêm một lần ở map-storyline-to-template. Mỗi lần MỘT câu.
  - name: recurring
    body: >
      Văn bản lặp lại theo kỳ đã có thư mục hồ sơ kỳ trước và Giám đốc giữ nguyên mục tiêu. Chép
      goal.md kỳ trước sang thư mục hồ sơ kỳ này, ghi vết skip cho query-past-documents,
      research-storytelling, research-topic, propose-storylines, lock-goal, rồi chạy từ plan-evidence.
  - name: check-only
    body: >
      Đã có bản nháp và thư mục hồ sơ. Chạy từ check-numbers tới director-review; các nút trước ghi
      vết skip. Thiếu goal.md hoặc evidence.json thì dừng và báo thiếu file nào, không tự dựng lại.
  - name: draft-for-chain
    body: >
      Chạy khi một chuỗi skill của run-workflow gọi write-document làm bước đầu, ví dụ chuỗi
      talk-with-slides. Chạy từ start-run tới freeze-agent-draft như default; director-review,
      export-format và receive-sent-version ghi vết skip vì bước duyệt của chuỗi thay chúng; end-run
      đóng vết với status ok. Trả về đường thư mục hồ sơ và đường bản nội dung cho bước sau của
      chuỗi. Dừng hai lần: state-purpose và lock-goal, cộng map-storyline-to-template nếu loại có
      review_mapping_before_draft.
  - name: run-through
    body: >
      Khi user nói "chạy thẳng" hoặc "không cần duyệt" ngay từ đầu. Bỏ mọi điểm dừng; câu chốt, mạch
      kể và bảng thông số agent chọn ghi vào goal.md và báo ở cuối. Ô không có nguồn vẫn để ⟨chờ chốt⟩.
      Bản đã xuất chỉ là bản để Giám đốc đọc, chưa phải bản gửi đi khi còn ô ⟨chờ chốt⟩.
  - name: speech-for-existing-deck
    body: >
      Deck đã dựng xong và chỉ cần lời nói theo từng slide; loại văn bản phải có lớp thể thức talk.
      state-purpose lấy thêm đường deck (file .pptx đọc bằng markitdown hoặc python-pptx, hoặc nguồn
      dựng deck) và bốn thông số: người nghe, thời lượng, xưng hô, thông điệp một câu của cả bài.
      Thông điệp cả bài phải khớp GOALS.md và Chess Move đã chốt. research-storytelling,
      research-topic và propose-storylines ghi vết skip: danh sách slide theo đúng số thứ tự và tiêu
      đề trên deck là mạch kể. lock-goal trình bảng ba cột số slide, tiêu đề trên deck, câu chốt
      một câu cho từng slide; slide ngăn phần ghi câu dẫn vào phần. Chặng 2 lấy số từ chính slide và
      nguồn chữ và số mà CLAUDE.md của project chỉ định; script cũ cùng loại thì giọng và xưng hô bám
      bản gần nhất. draft-document chép templates/talk/script.md và viết theo
      references/talk-script-form.md; slide thắng lời nói, không thêm slide. check-form chạy thêm
      "python3 scripts/count_slide_words.py <bản nội dung>"; lệch thời lượng thì cắt ở slide dài
      nhất trước. Xuất bằng đường xuất của lớp thể thức talk. Dừng như default.
  - name: export-only
    body: >
      Chạy khi bản nội dung đã được Giám đốc duyệt ở bước duyệt của chuỗi skill. Cần thư mục hồ sơ
      và bản nội dung đã duyệt; thiếu thì dừng và báo thiếu file nào. Mở vết mới, ghi vết skip cho
      mọi nút trước export-format, chạy lại check-numbers trên bản đã duyệt trước khi xuất vì comment
      có thể đã đổi số, rồi chạy export-format, receive-sent-version và end-run. Dừng một lần:
      receive-sent-version.

integrations:
  - partner: agent researcher
    body: Chạy hai nút nghiên cứu của chặng 1; chỉ làm ra bản tóm có dẫn nguồn, không viết văn bản.
  - partner: skill run-workflow
    body: >
      Loại văn bản có slide chạy trong chuỗi talk-with-slides: write-document ở chế độ
      draft-for-chain, build-deck ở chế độ locked-content, revise-from-feedback ở chế độ artifact-review, rồi write-document
      ở chế độ export-only. write-document không gọi build-deck; engine xâu chuỗi.
  - partner: agent report-writer
    body: Viết thân báo cáo từ dữ liệu sống ở nút draft-document.
  - partner: agent strategy-talk-writer
    body: Viết lời nói theo từng slide ở nút draft-document cho loại talk-strategy, chỉ từ goal.md và evidence.json.
  - partner: skill humanizer
    body: Gỡ dấu hiệu văn máy ở đoạn luận chứng trong nút check-voice; không áp cho công thức thể thức.
  - partner: skill review-document
    body: Nút check-purpose và check-voice dùng cùng nguyên tắc agent đọc lại không mang ngữ cảnh người viết.
  - partner: đồ thị ngữ cảnh (Neo4j)
    body: >
      Vết chạy ghi vào traces/skill-runs.jsonl của harness. scripts/query_graph.py là cửa hỏi đồ
      thị; ở đợt 1 nó trả danh sách rỗng. Script nạp hồ sơ vào Neo4j thuộc đợt 2.
  - partner: File kèm của các gói khuôn
    body: >
      Tờ trình đầu tư mua sắm: references/investment-procurement.md (mục 9 ghi việc riêng ở từng
      nút), references/memo-types.json, references/legal-basis.json, templates/investment-procurement/,
      scripts/compute_budget.py, scripts/check_memo.py, scripts/export_memo_docx.py, lý lẽ dựng gói ở
      source/investment-procurement.md. Báo cáo vận hành: references/ops-report.md. Lớp thể thức
      tham luận: references/talk-format.md, references/talk-script-form.md, templates/talk/script.md,
      scripts/count_slide_words.py, scripts/export_talk_docx.py. Lớp nội dung: references/strategy-content.md,
      references/sales-content.md. Góp ý dự thảo văn bản của cấp trên: lớp nội dung
      references/draft-comment-content.md (mục 5 ghi việc riêng ở từng nút), hai lớp thể thức
      references/comment-letter-format.md và references/meeting-remarks-format.md, khuôn bảng các chỗ
      đề nghị sửa templates/draft-comment/proposals.json, scripts/map_draft.py lập bảng bố cục dự thảo
      từ file DOCX, scripts/check_proposals.py kiểm bảng so với dự thảo, scripts/render_proposals.py
      sinh văn bản góp ý và bài phát biểu từ bảng; bài phát biểu đếm thời lượng bằng
      scripts/count_slide_words.py --whole và xuất bằng scripts/export_talk_docx.py --table-borders;
      lý lẽ dựng gói ở source/draft-comment.md.
  - partner: Mở gói khuôn cho loại văn bản mới
    body: >
      Đúc khuôn từ chính văn bản thật đang viết, không xin mẫu trước. Trả lời năm câu hỏi của khung
      thiết kế workflow; khai lớp thể thức của loại văn bản dưới formats và lớp nội dung của mục
      đích dưới purposes (lớp nào đã có thì dùng lại), rồi thêm một khóa ghép hai lớp dưới types của references/report-types.json theo khuôn ghi ở
      trường _doc, thêm ca kiểm vào evals/deterministic/test_write_document_scripts.py. File khuôn
      của thư mục hồ sơ là templates/document.json, templates/goal.md, templates/evidence.json.

scenarios:
  - need: Xin Tổng Giám đốc duyệt kinh phí thuê đối tác làm thử nghiệm.
    context: Loại investment-procurement; báo giá đã có, ngân sách còn lại chờ Phòng Tài chính Kế toán.
    action: >
      Chặng 1 chốt câu chốt và ba luận điểm; chặng 2 ghi báo giá là available, ngân sách còn lại là
      waiting với owner là Phòng Tài chính Kế toán; compute_budget.py tính tổng và bằng chữ; chặng 4
      chạy check_memo.py; chặng 5 xuất DOCX.
    outcome: Giám đốc nhận bản nội dung có một ô ⟨chờ chốt⟩ gắn tên phòng giữ số, không có số bịa.
  - need: Báo cáo tháng gửi Tổng Giám đốc, kỳ thứ hai trở đi.
    context: Loại ops-report; thư mục hồ sơ kỳ trước đã có goal.md.
    action: Chế độ recurring; kéo lại số sống, tính chênh lệch so với kỳ trước bằng formula, viết và chấm.
    outcome: Không tốn vòng nghiên cứu lặp lại; số trong bài đều truy được về link ô và giờ kéo.
  - need: Tổng công ty gửi dự thảo nghị quyết lấy ý kiến, Giám đốc cần phát biểu tại hội nghị và gửi văn bản góp ý.
    context: Loại draft-comment-remarks và draft-comment-letter, chung một thư mục hồ sơ; đã có file DOCX của dự thảo.
    action: >
      map_draft.py lập bảng bố cục dự thảo; chặng 1 chốt các ý kiến; điền proposals.json và chạy
      check_proposals.py tới 0 lỗi; Giám đốc duyệt từng dòng; render_proposals.py sinh hai bản nội
      dung; chặng 5 xuất hai file DOCX.
    outcome: Câu trích trùng nguyên văn dự thảo, ô vị trí đủ phần, mục, trang, và hai văn bản không lệch nhau.
  - need: Số ngân sách thật không đủ cho khoản xin.
    context: check-counter-evidence thấy một dòng contradicts cho luận điểm "chi phí nằm trong ngân sách năm".
    action: evidence.py validate thoát mã 4; đi cạnh lùi về lock-goal; trình Giám đốc bằng chứng trái và hỏi sửa mạch kể.
    outcome: Văn bản không chọn số hợp ý rồi bỏ số trái ý.
  - need: Giám đốc cần một tờ trình thí điểm phương thức làm việc.
    action: load-type-package thoát mã 2; báo loại chưa có gói và đề xuất đúc gói từ chính tờ trình đang viết.
    outcome: Không ép văn bản vào khuôn của loại khác.

anti_patterns:
  - Bắt đầu thu thập số trước khi Giám đốc chọn mạch kể.
  - Đưa vào file dữ liệu một bằng chứng không gắn với luận điểm nào.
  - Tự tính tổng, tỷ lệ, chênh lệch thay vì khai formula cho script tính.
  - Viết số vào bài mà evidence.json không có, hoặc điền ô ⟨chờ chốt⟩ bằng phỏng đoán.
  - Để agent viết bài tự chấm lớp mục đích, lớp phản biện hay lớp giọng văn.
  - Đi cạnh lùi quá hai vòng thay vì dừng và đưa Giám đốc danh sách lỗi còn lại.
  - Nhắc tên khung trình bày trong văn bản trình.
  - Sửa hoặc khóa lại agent-draft.md sau khi đã khóa.
  - Chép câu văn hay số liệu thật của Trung tâm vào thư mục skill trong repo qnos-harness.
```
