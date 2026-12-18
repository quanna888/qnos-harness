---
name: build-deck
description: Dựng bộ slide PPTX từ nội dung đã chốt, biên dịch theo AIP thành đồ thị mười nút. Chốt một câu cho mỗi slide, phác hình bằng sáu ý (vật cần thấy, vật đó đổi ra sao, đường nối mang nghĩa gì, thứ phải nổi nhất, câu hỏi người xem phải tự trả lời được từ hình, đáp án), khai nguồn cho mọi số trên slide, trình Giám đốc duyệt bảng phác trước khi vẽ, vẽ chính vật đó bằng các khối PowerPoint dùng chung, soát hình học bằng máy, rồi cho một agent chỉ xem ảnh trả lời câu hỏi của từng slide. Dùng khi user nói "làm slide", "dựng slide", "dựng deck", "trình bày nội dung bằng hình", "slide nhiều chữ quá", "vẽ lại slide cho dễ hiểu". KHÔNG dùng khi user gửi ảnh mẫu cần dựng giống (đi build-slide-from-image).
vong_nghien_cuu: khong
nap_bat_buoc:
  - "scripts/deck_kit.js, trước nút draw-figure"
gates: []
techniques: [conclusion-first, mayer-multimedia-principles, cold-read-review, model-as-source, poka-yoke, aip-skill-graph]
inputs:
  - "nội dung đã chốt của bài trình bày: file văn bản, dàn ý, hoặc lời Giám đốc giao"
  - "người xem là ai và cần làm gì sau khi xem"
compatibility: Claude Code trên máy Mac; cần python3, Node.js và bộ gói cài bằng scripts/setup_tools.sh; xuất ảnh cần Quick Look của macOS.
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Đóng khuôn việc biến nội dung đã chốt thành bộ slide mà người xem hiểu được ý qua hình. Hình
  xuất phát từ nội dung; thư viện cách bày chỉ để đối chiếu sau khi đã phác: mỗi slide nêu vật cụ thể người xem cần thấy, vật đó
  đổi ra sao, và một câu hỏi mà người xem nhìn hình phải tự trả lời được. Cả bộ slide nằm trong
  deck.json, hình của từng slide là một hàm trong figures.js đặt cạnh deck.json; PPTX luôn sinh lại
  từ hai file đó. Phác và vẽ là phán đoán của agent; chặn bảng phác sai, ghép, soát hình học và
  đối chiếu số với nguồn là script. Khối dùng chung (khối có nhãn, chuỗi khối, chú giải,
  khung trang) nằm ở scripts/deck_kit.js; màu, phông, cỡ chữ ở references/brand-tokens.json;
  thư viện cách bày ở references/patterns.json, tra bằng scripts/pick_pattern.py; bộ
  mẫu ở samples/sample-deck/. Mọi lệnh "scripts/..." chạy từ thư mục của skill. Skill viết theo
  dạng đồ thị thực thi có kiểm lược đồ (khóa `aip-skill-graph`); lý lẽ chia nút ở source/README.md.

trigger_when:
  - User cần bộ slide hoặc một vài slide từ nội dung đã có.
  - User chê slide nhiều chữ, khó hiểu, hoặc hình không nói lên ý của slide, và nội dung của slide giữ nguyên.

do_not_use_when:
  - User gửi ảnh mẫu và muốn slide giống ảnh. Dùng build-slide-from-image.
  - Nội dung chưa chốt. Chốt nội dung bằng write-document hoặc skill viết riêng của loại bài trước.
  - Chỉ cần một sơ đồ kiến trúc, sơ đồ luồng hoặc biểu đồ đứng riêng. Dùng diagram-design.
  - Bộ slide đang dựng bằng script riêng của nó. Sửa script đó qua revise-from-feedback.

scope_and_approval: >
  Chỉ ghi deck.json, figures.js, PPTX và thư mục ảnh ở nơi Giám đốc chỉ định, cùng
  references/core-patterns.md và references/patterns.json của skill. Không thêm số, tên hay ý không có trong nội dung nguồn. Hai điểm chờ Giám đốc:
  approve-sketch-table trước khi vẽ, và director-review sau khi soát. Không commit. Không gửi nội
  dung ra dịch vụ ngoài; biểu tượng lấy từ gói Tabler trong máy.

steps:
  - name: state-slide-message
    description: >
      Mở vết: ../write-document/scripts/skill_run_log.py start --skill build-deck, giữ run_id; mỗi nút sau ghi
      ../write-document/scripts/skill_run_log.py step --run <run_id> --node <tên nút> --status ok|fail|skip ngay
      khi xong. Tra bài học của đồ thị này: "python3
      ../revise-from-feedback/scripts/lessons_ledger.py find --address build-deck". Mỗi bài mang
      address_hits dạng build-deck/<nút>; đọc trường rule và áp bài đúng ở nút ấy, ghi vào vết bài
      nào đã áp. Đọc hết nội dung nguồn. Slide trình bày một giải pháp thì liệt kê mọi mặt của giải pháp
      đó trong nguồn (cách làm, chia việc, con người và kỹ năng, nền tảng, đo lường), ghi mặt nào lên
      slide và lý do bỏ mặt còn lại; mỗi mặt lên slide phải kèm giá trị người nghe nhận được từ chính mặt
      đó, nguồn không có giá trị thì hỏi, không tự viết; hiện trạng chỉ lên slide khi người giao yêu cầu so sánh. Với mỗi slide ghi vào deck.json: kind (cover, contents,
      statement hoặc figure), title, message (một câu đủ chủ ngữ và động từ mà người xem phải nhớ),
      và id cho slide hình. Một slide có hai câu chốt thì tách thành hai slide. Cỡ bộ slide theo
      số câu chốt, không theo số trang định trước. Tiêu đề slide hình nói ra kết luận của slide,
      không chỉ gọi tên chủ đề; tiêu đề Giám đốc đã chốt thì giữ nguyên. Khai source_doc là file
      văn bản nguồn. Mọi số liệu trên slide, kể cả số viết bằng chữ như "gấp ba", khai ở facts:
      value, kind (thực tế, mục tiêu, bên ngoài, giả định) và quote là câu nguyên văn trong văn
      bản nguồn. Số kind bên ngoài thì chữ trên slide phải nói số đó đo ở đâu, không đặt lên hình
      của đơn vị mình như số của mình. Số nào chứng minh câu chốt phải đo đúng cơ chế câu chốt
      khẳng định; số chỉ cùng chủ đề thì bỏ.
      Căn cứ áp ở nút này: khóa `conclusion-first` (đọc riêng tiêu đề đã biết kết luận).
      Căn cứ áp ở nút này: khóa `mayer-multimedia-principles` (mỗi slide chỉ giữ thứ phục vụ câu chốt).
    script: ../write-document/scripts/skill_run_log.py
    outputs:
      - name: run_id
        type: string
      - name: deck_path
        type: string
        description: deck.json gồm title, figures và slides; mỗi slide có kind, title, message, và khi cần id, kicker, bar, source, content.
      - name: addressed_lessons
        type: list[object]
        description: Bài học có địa chỉ trỏ vào đồ thị này, kèm nút phải áp.

  - name: sketch-figure
    description: >
      Với mỗi slide hình, viết sketch sáu ý trước khi nghĩ tới hình dáng. object: vật cụ thể trong
      nội dung mà người xem cần nhìn thấy (một chuỗi công việc, một nhóm người, một con số), gọi
      bằng chữ của nội dung nguồn. change: vật đó đổi ra sao hoặc khác nhau chỗ nào. relation: mỗi
      loại đường nối trên hình mang nghĩa gì (việc chuyển sang khâu sau, nguyên nhân dẫn tới kết
      quả, giải pháp trả lời vấn đề, trước đổi thành sau); hai nghĩa khác nhau thì vẽ hai kiểu
      đường hoặc ghi nhãn cạnh đường; hình không có đường nối thì ghi "không có đường nối". focus:
      một thứ người xem phải thấy trước tiên, và nó phải thuộc câu chốt. question: một
      câu hỏi người xem chỉ trả lời được khi nhìn hình, không trả lời được từ tiêu đề. answer: đáp
      án lấy từ nội dung nguồn. Vẽ chính vật đó, không thay bằng hình ẩn dụ chung như con đường,
      bậc thang hay bánh răng; nếu che hết chữ mà hình còn gợi một ý khác nội dung thì bỏ hình đó.
      Không có vật nào cần cho thấy thì dùng kind statement. Viết xong sáu ý mới đối chiếu với
      thư viện cách bày, theo ba bước. Một, chạy "python3 scripts/pick_pattern.py questions" và
      chọn một hoặc hai câu hỏi slide này phải trả lời. Hai, chạy "python3 scripts/pick_pattern.py
      find --question <khóa>", thêm --question thứ hai nếu có, rồi so sáu ý đã viết với các mẫu
      hiện ra; không đọc cả patterns.json. Ba, ghi sketch.pattern. Mẫu dùng được thì ghi id và
      evidence theo Khuôn evidence của mẫu, mỗi mục là chữ chép nguyên văn từ nội dung nguồn; lấy
      từ mẫu phần làm câu chốt rõ hơn, vẽ sao cho đạt dòng "Hình vẽ xong phải đạt", giữ mọi thứ tự, mốc và quan hệ mà sáu ý đã nêu đúng. Nội
      dung thiếu một thứ mẫu cần thì mẫu đó không hợp. Không mẫu nào hợp thì ghi id none kèm
      reason rồi vẽ mới; không sửa nội dung cho khớp mẫu.
    depends_on: [state-slide-message]
    inputs:
      - name: deck_path
        type: string
      - name: addressed_lessons
        type: list[object]
    outputs:
      - name: deck_with_sketch
        type: string
        description: Cùng file deck.json, mỗi slide hình thêm sketch gồm object, change, relation, focus, question, answer và pattern.

  - name: check-sketch-table
    description: >
      Chạy "python3 scripts/check_deck.py check <deck.json> --sketch-only". Script chặn loại slide
      lạ, slide thiếu câu chốt, bản phác thiếu ý, mã slide sai dạng hoặc trùng, đáp án nằm sẵn trong
      tiêu đề, số chưa khai ở facts, câu nguồn không có thật trong source_doc, và mẫu cách bày
      thiếu bằng chứng hoặc có bằng chứng không nằm trong source_doc. Exit 1 thì sửa
      deck.json rồi chạy lại. Hàm vẽ được soát ở assemble-deck. Bộ từ năm slide trở lên thì chạy
      thêm "python3 scripts/check_deck.py titles <deck.json>" và đưa CHỈ dãy tiêu đề cho một agent
      mới, nhờ kể lại lập luận của bài và chỉ ra tiêu đề nào chỉ gọi tên chủ đề hoặc không nối với
      tiêu đề trước. Lời kể lệch mạch của nội dung nguồn thì sửa tiêu đề hoặc thứ tự slide.
      Căn cứ áp ở nút này: khóa `poka-yoke`.
    script: scripts/check_deck.py
    depends_on: [sketch-figure]
    inputs:
      - name: deck_with_sketch
        type: string
    outputs:
      - name: valid_deck
        type: string

  - name: approve-sketch-table
    description: >
      Chạy "python3 scripts/check_deck.py table <deck.json>", ghi bảng thành một file mở xem được
      đặt cạnh deck.json (kèm ảnh slide cũ nếu đang làm lại slide có sẵn), gửi file đó cho Giám đốc
      bằng SendUserFile ngay trước câu hỏi, và ghi tên file trong câu hỏi. Bảng gồm câu chốt, vật
      cần thấy, vật đó đổi ra sao, nghĩa đường nối, thứ phải nổi nhất, câu hỏi, đáp án, số trên
      slide, và cách bày đã chọn kèm tên các mẫu khác cùng câu hỏi để Giám đốc đổi. Hỏi một câu: duyệt bảng này hay sửa slide nào. Giám đốc sửa thì cập nhật deck.json và
      chạy lại check-sketch-table. Chưa có lời duyệt thì không vẽ.
    script: scripts/check_deck.py
    depends_on: [check-sketch-table]
    inputs:
      - name: valid_deck
        type: string
    outputs:
      - name: approved_deck
        type: string

  - name: draw-figure
    description: >
      Máy chưa có bộ gói thì chạy "bash scripts/setup_tools.sh" trước. Đọc
      references/core-patterns.md để theo cách trình bày chung của bộ slide. Viết figures.js: mỗi slide
      hình một hàm (kit, area, slide) mang khóa là id, chỉ vẽ trong area và chỉ dùng khối của
      scripts/deck_kit.js cùng màu, cỡ chữ của kit. Hình phải cho thấy object và change của bản
      phác, focus là thứ nổi nhất bằng cỡ hoặc màu nhấn, màu nhấn không dùng cho thứ khác ngang cỡ,
      và mọi khối, mọi con số có nhãn bằng chữ của nội dung nguồn. Cần một khối mà nhiều bộ
      slide sẽ dùng lại thì thêm vào deck_kit.js ở bản gốc qnos-harness, rồi dựng lại
      samples/sample-deck, chạy check_geometry.py và nhìn ảnh để chắc slide cũ không hỏng. Khối chỉ một slide cần thì vẽ ngay trong figures.js.
      Căn cứ áp ở nút này: khóa `mayer-multimedia-principles` (đặt chữ cạnh phần hình nó nói tới).
    depends_on: [approve-sketch-table]
    inputs:
      - name: approved_deck
        type: string
    outputs:
      - name: figures_path
        type: string

  - name: assemble-deck
    description: >
      Chạy "python3 scripts/check_deck.py check <deck.json>", lệnh này soát thêm slide hình nào
      chưa có hàm vẽ trong figures.js, rồi "node scripts/assemble_deck.js
      <deck.json> <ra.pptx>", thêm "--tokens <file>" khi dùng bộ nhận diện khác, "--only <id>" khi
      chỉ dựng một slide. Dựng cả bộ xong thì chạy "python3 scripts/check_deck.py facts <deck.json>
      --pptx <ra.pptx>": số nào nằm trên hình mà chưa khai ở facts thì tìm câu nguồn để khai, không
      có câu nguồn thì bỏ số đó. Mọi chữ là ô chữ của PowerPoint. Muốn đổi slide thì sửa deck.json hoặc
      figures.js rồi chạy lại, không sửa tay PPTX.
      Căn cứ áp ở nút này: khóa `model-as-source`.
    script: scripts/assemble_deck.js
    depends_on: [draw-figure]
    inputs:
      - name: approved_deck
        type: string
      - name: figures_path
        type: string
    outputs:
      - name: pptx_path
        type: string

  - name: check-geometry
    description: >
      Chạy "python3 scripts/check_geometry.py <ra.pptx>": chữ tràn ô, chữ dưới 14 điểm, hai ô chữ
      chồng nhau, chữ chạy vào dưới khối hình, vật thể ra ngoài khổ. Có lỗi thì sửa figures.js hoặc rút chữ trong deck.json rồi
      dựng lại; rút chữ mà mất ý thì tách slide. Sạch thì chạy "python3 scripts/render_preview.py
      <ra.pptx> <thư mục ảnh riêng>" và tự xem từng ảnh, vì máy chỉ ước lượng bề rộng chữ.
    script: scripts/check_geometry.py
    depends_on: [assemble-deck]
    inputs:
      - name: pptx_path
        type: string
    outputs:
      - name: image_dir
        type: string

  - name: cold-view-review
    description: >
      Chạy "python3 scripts/check_deck.py ask <deck.json>" để lấy câu hỏi của từng slide, không
      kèm đáp án. Giao một agent mới (general-purpose) CHỈ thư mục ảnh, các câu hỏi đó và yêu cầu
      dưới đây; không đưa deck.json, câu chốt hay bối cảnh. Yêu cầu: với từng ảnh có câu hỏi, viết
      reading (một câu slide này muốn nói), answer (trả lời câu hỏi chỉ bằng những gì thấy trên
      ảnh), first (một thứ mắt thấy trước tiên), links (mỗi kiểu mũi tên hoặc đường nối trên hình
      nghĩa là gì), q2 (mọi khối có nhãn và mọi con số nằm đúng chỗ nó đo, đúng hoặc sai). Trả về
      JSON dạng {"3": {"reading": "...", "answer": "...", "first": "...", "links": "...", "q2":
      true}}. Nhận xong mới chạy "python3 scripts/check_deck.py checks <deck.json>" và gửi tiếp cho
      chính agent đó các câu kiểm riêng của mẫu từng slide, vì câu kiểm nói trước thứ phải nổi. Agent
      nhìn lại ảnh, với mỗi câu viết thứ thấy trên ảnh trước rồi mới kết luận true hoặc false, theo
      đúng thứ tự; tiêu đề slide và dải kết luận cuối trang không tính khi hỏi thứ nổi nhất. Ghi các true, false vào trường checks của slide. Ghi vào readings.json, chạy "python3 scripts/check_deck.py
      compare <deck.json> --readings <readings.json>". Slide có answer lệch đáp án, reading lệch câu
      chốt, first lệch focus, links lệch relation, q2 không đạt, hoặc có câu kiểm của mẫu sai (compare trả mã thoát 1) thì quay lại sketch-figure hoặc draw-figure cho riêng slide đó.
      Tối đa hai vòng; còn lệch thì mang sang director-review, nói rõ slide nào.
      Căn cứ áp ở nút này: khóa `cold-read-review`.
    script: scripts/check_deck.py
    depends_on: [check-geometry]
    inputs:
      - name: image_dir
        type: string
      - name: approved_deck
        type: string
    outputs:
      - name: comparison
        type: string
        description: Bảng đặt đáp án cạnh câu người xem trả lời, kèm thứ nổi nhất, nghĩa đường nối, và nhãn với số đúng chỗ hay không.

  - name: director-review
    description: >
      Gửi Giám đốc file PPTX, ảnh, và bảng so sánh bằng SendUserFile ngay trước câu hỏi duyệt; nêu slide còn lệch và điều chưa kiểm. Góp ý
      về hình hoặc chữ trên slide thì sửa deck.json hoặc figures.js và chạy lại từ
      check-sketch-table. Góp ý đổi nội dung nguồn thì dừng, quay về skill đã viết nội dung.
    depends_on: [cold-view-review]
    inputs:
      - name: pptx_path
        type: string
      - name: comparison
        type: string
    outputs:
      - name: verdict
        type: object
        description: Slide nào Giám đốc duyệt, slide nào góp ý và góp ý gì.

  - name: record-result
    description: >
      Giám đốc duyệt bộ slide thì cập nhật thư viện ở bản gốc qnos-harness theo bảng cuối
      references/core-patterns.md: mỗi slide dùng mẫu thì chạy "python3 scripts/pick_pattern.py
      record --id <mẫu> --verdict approved", slide bị bác vì cách bày thì --verdict rejected; slide
      vẽ mới được duyệt thì thêm một mẫu vào references/patterns.json. Giám đốc sửa tay file PPTX thì so bản
      máy dựng với bản đã sửa trước khi rút: thứ Giám đốc thêm, bỏ hay dời nói rõ nhất điều Giám đốc
      muốn; file đã sửa tay là bản gốc, không dựng lại đè lên. Chỉ ghi cách trình bày bằng lời
      chung, không cất file, ảnh, mã vẽ, tên, số hay câu chữ của nội dung thật. Giám đốc chưa nói
      duyệt thì không rút gì. Góp ý của Giám đốc ghi vào sổ bài học theo nút record-lesson của
      revise-from-feedback, địa chỉ là build-deck kèm nút đã sinh ra lỗi; ưu tiên sửa thẳng vào
      khối dùng chung, script hoặc nút đó thay vì chỉ ghi lời dặn. Đóng vết:
      ../write-document/scripts/skill_run_log.py end --run <run_id> --status ok|fail.
    script: ../write-document/scripts/skill_run_log.py
    depends_on: [director-review]
    inputs:
      - name: verdict
        type: object
      - name: run_id
        type: string

modes:
  - name: default
    body: >
      Gọi riêng. Chạy đủ mười nút; dừng hai lần: approve-sketch-table và director-review.
  - name: locked-content
    body: >
      Chạy khi một chuỗi skill của run-workflow gọi build-deck sau khi nội dung đã khóa, ví dụ chuỗi
      talk-with-slides sau write-document ở chế độ draft-for-chain. source_doc là bản nội dung chuỗi
      trao lại. Ở state-slide-message, mỗi tiêu đề slide trong bản nội dung là title và message của
      slide đó, giữ nguyên chữ, không tự thêm hay tách slide; slide nào không vẽ được với tiêu đề đó
      thì ghi lý do vào bảng phác để bước duyệt của chuỗi hỏi Giám đốc. Số trên slide chỉ lấy từ
      evidence.json của thư mục hồ sơ. approve-sketch-table và director-review ghi vết skip vì bước
      duyệt của chuỗi thay cả hai; vẫn chạy check-sketch-table, check-geometry và cold-view-review.
      record-result chạy sau khi bước duyệt của chuỗi có kết quả. Không dừng lần nào.

integrations:
  - partner: run-workflow
    body: Chuỗi talk-with-slides gọi build-deck ở chế độ locked-content; build-deck không gọi skill khác.
  - partner: revise-from-feedback
    body: Nhận góp ý của Giám đốc về slide đã dựng; nguồn sửa là deck.json và figures.js, rồi dựng lại bằng assemble_deck.js.
  - partner: diagram-design
    body: Sơ đồ nhiều nhánh, nhiều đường nối thì vẽ riêng bằng skill này, rồi trình Giám đốc ở approve-sketch-table.

scenarios:
  - need: Slide nói ba bước thay đổi cách làm phần mềm, mỗi bước một lợi ích.
    action: object là chuỗi Yêu cầu, Thực hiện, Review, Vận hành; change là chuỗi đó sau từng bước; vẽ lại cùng chuỗi ở mỗi hàng, đổi màu ô theo phần việc của người và AI.
    outcome: Người xem chỉ ra được khâu đang làm chậm và việc nào giao cho AI, thay vì đọc ra các chặng của một con đường.
  - need: Câu chốt nói ba giải pháp trả lời bốn vấn đề ở phần trước.
    action: object là bốn vấn đề với đúng số và tên đã nêu; change là đường nối từ từng vấn đề tới giải pháp trả lời nó; question hỏi giải pháp nào trả lời một vấn đề cụ thể.
    outcome: Người xem không phải tự nhớ giải pháp nào dành cho vấn đề nào.
  - need: Agent xem ảnh trả lời sai câu hỏi của một slide.
    action: So câu trả lời với hình để tìm chỗ hình nói khác, sửa hàm vẽ của riêng slide đó rồi soát lại.
    outcome: Hình nói đúng ý trước khi slide tới người xem thật.

anti_patterns:
  - Chọn một khuôn có sẵn vì đẹp rồi đổ nội dung vào, hoặc sửa câu chốt cho khớp hình.
  - Tra thư viện trước khi viết sáu ý, hoặc đọc cả thư viện thay vì tra theo câu hỏi.
  - Ghi bằng chứng của một mẫu bằng lời mình tự đặt thay vì chữ chép từ nội dung nguồn.
  - Thử khuôn hay khối mới bằng nội dung giả định ngắn thay vì nội dung thật.
  - Vẽ trước khi Giám đốc duyệt bảng phác hình.
  - Đặt câu hỏi mà tiêu đề đã trả lời sẵn, khiến bài kiểm người xem không đo được hình.
  - Đưa đáp án, câu chốt hoặc deck.json cho agent xem ảnh.
  - Báo slide đạt chỉ vì check_geometry.py sạch; máy không biết hình có nói đúng ý hay không.
  - Agent sửa tay PPTX rồi để deck.json và figures.js cũ.
  - Dựng lại đè lên file PPTX Giám đốc đã sửa tay.
  - Coi slide là đã duyệt khi Giám đốc chỉ không nhắc tới nó, hoặc khi người xem thử trả lời đúng.
  - Cất cả file hay ảnh của một bộ slide làm mẫu; lần sau nội dung cũ sẽ lẫn vào bài mới.
  - Thêm khối vào deck_kit.js khi chưa có slide thật cần đến.
  - Đặt số đo ở nơi khác lên hình của đơn vị mình mà không ghi số đó đo ở đâu.
  - Đặt số cùng chủ đề cạnh câu chốt để slide trông có bằng chứng.
```
