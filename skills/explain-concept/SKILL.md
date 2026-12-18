---
name: explain-concept
description: Giúp Giám đốc tìm hiểu một thứ mới (khái niệm, cơ chế, khung, sản phẩm, đoạn tài liệu) mà đáp án đã có sẵn trong nguồn, biên dịch theo AIP thành đồ thị sáu nút của hoạt động Tìm hiểu. Xác định Giám đốc hỏi gì và đã biết gì, đọc nguồn và ghi tên tệp cùng tên mục cho từng ý, định khung một câu, giải thích theo thứ tự khái niệm, nguyên tắc, cơ chế với một ví dụ đi xuyên và đoạn ELI5 cho phần phức tạp, đặt một câu kiểm hiểu, rồi đề xuất đăng ký thuật ngữ mới quay lại nhiều lần. Dùng khi user nói "tôi chưa hiểu X", "X là như nào", "X là gì", "X hoạt động ra sao", "tìm hiểu X", "giải thích chi tiết", "giải thích kỹ", "giải thích cặn kẽ", "đoạn này nghĩa là gì", "phân tích giúp tôi đoạn này", "explain in detail", "walk me through this". KHÔNG dùng cho câu hỏi tra cứu một dòng, cho yêu cầu viết code, cho việc đáp án chưa có sẵn và phải gom nhiều nguồn để tự kết luận (đi research-technology), hay khi user xin minh họa khái niệm bằng hình (đi anatomy).
vong_nghien_cuu: khong
gates: []
techniques: [mayer-multimedia-principles, worked-example-effect, ai-assisted-skill-formation, bloom-taxonomy]
inputs:
  - "câu hỏi của Giám đốc về một thứ chưa hiểu, kèm nguồn được chỉ nếu có (tệp, mục, đường link)"
compatibility: Claude Code; chạy ở mọi phiên vì được cài ra ~/.claude/skills.
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Đồ thị của hoạt động Tìm hiểu: người cần đổi khi xong việc là Giám đốc, từ chưa hiểu thành tự
  giải thích lại được. Tách khỏi Nghiên cứu bằng ba phép thử: đáp án đã nằm sẵn trong nguồn
  (Tìm hiểu) hay phải gom nhiều nguồn rồi tự kết luận (Nghiên cứu); xong việc thì sự hiểu của
  Giám đốc đổi (Tìm hiểu) hay vault có thêm một kết luận có nguồn (Nghiên cứu); bậc Bloom nhắm tới
  là Nhớ và Hiểu (Tìm hiểu) hay Phân tích, Đánh giá, Sáng tạo (Nghiên cứu). Lỗi cần chặn: đưa
  thẳng bảng dữ liệu dày thuật ngữ chưa định nghĩa, trích nguồn chỉ bằng số phụ lục hay số mục.
  Khuôn viết từng lớp ở references/explain-format.md; bài mẫu ở references/example-agent-versioning.md.

trigger_when:
  - Giám đốc hỏi "là gì", "là như nào", "chưa hiểu", "hoạt động ra sao" về một thứ mới.
  - Việc đang làm là đọc hiểu một khung, sản phẩm, quy trình hay tài liệu mới.
  - Giám đốc xin giải thích chi tiết một đoạn tài liệu hay một cơ chế.

do_not_use_when:
  - Câu hỏi tra cứu một dòng (tên, số, ngày). Trả lời thẳng.
  - Đáp án chưa có trong nguồn nào, phải gom và so nhiều nguồn để tự kết luận. Dùng research-technology.
  - Giám đốc cần chọn giữa các phương án. Đó là Hỗ trợ quyết định.
  - Giám đốc xin minh họa bằng hình. Dùng anatomy.

scope_and_approval: >
  Chỉ trả lời trong chat hoặc dựng trang giải thích khi Giám đốc xin. Không ghi file vault.
  Thuật ngữ mới chỉ được đề xuất đăng ký; ghi vào 06 Ontology khi Giám đốc đồng ý.

steps:
  - name: scope-question
    description: >
      Viết một câu: Giám đốc đang hỏi về thứ gì, để làm việc gì đang dở. Ghi Giám đốc đã biết những
      gì trong cuộc trò chuyện, để neo phần giải thích vào việc Giám đốc đã quen. Câu hỏi chỉ cần
      một dòng tra cứu thì trả lời thẳng và dừng đồ thị.
    outputs:
      - name: question
        type: string
      - name: known
        type: string

  - name: read-source
    description: >
      Đọc nguồn Giám đốc chỉ, hoặc nguồn gốc của thứ đang hỏi. Mỗi ý định dùng ghi đủ tên tệp
      nguyên văn, số và tên mục nguyên văn, trang nếu có. Đáp án không có trong nguồn nào mà phải
      gom nhiều nguồn rồi tự kết luận thì dừng, nói với Giám đốc đây là việc Nghiên cứu và hỏi có
      chạy research-technology không.
    depends_on: [scope-question]
    outputs:
      - name: cited_facts
        type: list[string]

  - name: frame
    description: >
      Một câu định khung: thứ đó là gì và giải bài toán gì. Thứ có từ ba bộ phận tác động lẫn nhau,
      hoặc người mới đọc một lần chưa hiểu, thì viết thêm một đoạn ELI5 có nhãn rõ: lời đời thường,
      không thuật ngữ, so với một việc Giám đốc đã quen. Phép so sánh chỉ nằm trong đoạn này.
    depends_on: [read-source]

  - name: explain-layers
    description: >
      Viết ba lớp theo thứ tự. Khái niệm: bảng ba cột thuật ngữ, nghĩa, ví dụ, đặt trước đoạn đầu
      tiên dùng thuật ngữ. Nguyên tắc: mỗi luật một câu kèm lý do luật đó tồn tại. Cơ chế: nó chạy
      thế nào từ đầu vào tới đầu ra, kể bằng một ví dụ có người làm việc cụ thể đi xuyên mọi bước,
      kèm sơ đồ hoặc bảng bước. Cơ chế cần hình thì gọi skill anatomy. Khuôn viết từng phần:
      references/explain-format.md. Dữ liệu chi tiết (bảng dài) đặt sau ba lớp, không thay chúng.
      Căn cứ áp ở nút này: khóa `mayer-multimedia-principles` (dạy từ khóa trước, chia đoạn) và
      `worked-example-effect` (một ví dụ giải trọn qua mọi bước).
    depends_on: [frame]

  - name: check-understanding
    description: >
      Đặt một câu kiểm hiểu ở bậc Hiểu của Bloom (Giám đốc phải áp quy tắc vào một ca mới, không
      chỉ nhắc lại), kèm đáp án ngay dưới. Thêm một cặp khái niệm dễ nhầm đặt cạnh nhau. Tiêu
      chuẩn xong của cả đồ thị: Giám đốc trả lời được câu kiểm hoặc tự giải thích lại được.
      Căn cứ áp ở nút này: khóa `ai-assisted-skill-formation` (người học phải tự giải thích được,
      không chỉ nhận đáp án) và `bloom-taxonomy` (bậc đã chọn có động từ quan sát được).
    depends_on: [explain-layers]

  - name: register-terms
    description: >
      Thuật ngữ mới quay lại từ lần thứ hai trong công việc của Giám đốc thì đề xuất một dòng đăng
      ký: tên thực thể vào 06 Ontology/entity-names.md, term nghiệp vụ tài chính vào
      06 Ontology/domain-glossary.md. Chỉ ghi khi Giám đốc đồng ý. Không có thuật ngữ nào như vậy
      thì bỏ qua nút này.
    depends_on: [check-understanding]

integrations:
  - partner: anatomy
    body: Khuôn hình của hoạt động Tìm hiểu, gọi ở explain-layers khi cơ chế cần hình.
  - partner: research-technology
    body: Nhận việc khi read-source phát hiện đáp án chưa có sẵn trong nguồn.

scenarios:
  - need: Giám đốc hỏi "nền tảng công cụ ở phụ lục 5 là như nào, Tập đoàn triển khai hay chỉ là hướng dẫn mềm?"
    action: read-source trích PL05_Nền tảng công cụ AI_DLC.pdf mục I, III, VIII kèm trang; explain-layers định nghĩa nhóm năng lực, harness, MCP trước khi dùng; check-understanding hỏi một nhóm năng lực cụ thể do ai dựng.
    outcome: Giám đốc tự nói được phần nào bắt buộc, phần nào chỉ là tham chiếu.
  - need: Giám đốc hỏi một sản phẩm thị trường mà chưa có tài liệu nào tổng hợp.
    action: read-source thấy phải gom nhiều nguồn và tự kết luận, dừng và hỏi chuyển sang research-technology.
    outcome: Không lẫn việc Tìm hiểu với việc Nghiên cứu.

anti_patterns:
  - Đưa bảng dữ liệu dài trước khi định nghĩa thuật ngữ trong bảng.
  - Trích nguồn bằng số phụ lục hay số mục trơ, không tên tệp và tên mục.
  - Mô tả cơ chế bằng câu chung, không có ví dụ đi qua từng bước.
  - Dùng ẩn dụ làm danh từ mang nghĩa trong thân bài thay vì đặt trong đoạn ELI5.
```
