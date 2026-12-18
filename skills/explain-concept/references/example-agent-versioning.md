# Bài mẫu đầy đủ: ghim phiên bản agent và điền tham số môi trường

Đây là bài mẫu chuẩn của skill `explain-concept`, giữ nguyên độ dài thật. Nguồn cần giải thích có khoảng 10 thuật ngữ lạ nên thân bài có 10 mục đánh số. Đọc để thấy nhịp: câu định khung, cách hiểu ngắn nhất, ví dụ đầu tiên, các mục hỏi ngây thơ, sơ đồ tổng, một câu chốt, cặp dễ nhầm.

---

Đoạn này mô tả cách Agent Runtime lấy đúng bản phát hành của agent và biến nó thành cấu hình chạy được trong môi trường hiện tại.

Cách hiểu ngắn nhất là:
Agent definition được đóng gói một lần, không sửa lại. Khi chạy ở dev, staging hay prod, hệ thống chỉ điền tham số môi trường vào các placeholder đã định nghĩa sẵn.

Ví dụ agent definition là:

```
agent: support-bot
version: 1.4.2

knowledge: {{KB.MAIN}}
tool: {{TOOL.SEARCH}}
model: {{LLM.DEFAULT}}
environment: {{ENV.NAME}}
secret_ref: {{AGENT.API_SECRET_REF}}
```

Bản này được publish thành `v1.4.2`.

Khi chạy ở production, Runtime có thể resolve thành:

```
knowledge: kb-prod-support
tool: search-prod
model: llama-70b-prod
environment: production
secret_ref: openbao://support/api-key
```

Nhưng file gốc của agent vẫn không bị sửa.

1. "Lấy phiên bản agent đã ghim" là gì?

Giả sử agent có:

```
v1.4.1
v1.4.2
v1.5.0
```

Production được cấu hình:

```
support-agent -> v1.4.2
```

thì Runtime phải lấy đúng:

```
v1.4.2
```

chứ không tự động lấy version mới nhất.

Tức là:

```
Agent Runtime
      |
      | project = support
      v
version-svc
      |
      | pinned_version = 1.4.2
      v
load agent v1.4.2
```

Đó là pinning.

Mục đích: tránh trường hợp hôm qua production chạy `v1.4.2`, hôm nay có `v1.5.0` mới publish và production tự nhiên đổi behavior.

2. "Template DSL" là gì?

DSL = Domain-Specific Language.

Ở đây có thể hiểu là một format riêng để mô tả agent, ví dụ:

```
agent:
  name: support-agent

llm:
  model: "{{LLM.DEFAULT}}"

knowledge:
  collection: "{{KB.MAIN}}"

tools:
  - "{{TOOL.SEARCH}}"
```

Nó không phải code business logic thông thường, mà là một ngôn ngữ cấu hình dành riêng cho agent.

Template nghĩa là nó chứa placeholder:

```
{{KB.*}}
{{TOOL.*}}
{{ENV.*}}
{{LLM.*}}
{{AGENT.*}}
```

3. Các placeholder đó có nghĩa gì?

Ví dụ:

```
{{KB.MAIN}}
```

có thể là knowledge base chính.

```
{{TOOL.SEARCH}}
```

là endpoint hoặc id của search tool.

```
{{ENV.NAME}}
```

là tên môi trường.

```
{{LLM.DEFAULT}}
```

là model hoặc route LLM mặc định.

```
{{AGENT.API_SECRET_REF}}
```

là tham chiếu tới secret.

Ví dụ cùng một agent:

```
{{KB.MAIN}}
```

ở staging có thể resolve thành:

```
kb-support-staging
```

nhưng ở production:

```
kb-support-prod
```

4. "Ký Ed25519, bất biến" nghĩa là gì?

Khi agent `v1.4.2` được publish, nội dung của nó được ký bằng Ed25519.

Ví dụ:

```
agent-v1.4.2.yaml
       |
       v
     hash
       |
       v
Ed25519 signature
```

Runtime có thể kiểm tra:

```
nội dung hiện tại
+
signature
+
public key
```

để xác nhận đây đúng là artifact đã được publish, chưa bị chỉnh sửa.

Bất biến nghĩa là sau khi publish:

```
v1.4.2
```

thì không được sửa nội dung rồi vẫn gọi nó là `v1.4.2`.

Nếu cần thay đổi:

```
v1.4.2 -> v1.4.3
```

5. Postgres cộng object storage WORM dùng để làm gì?

Câu "lưu ở Postgres cộng kho đối tượng chế độ ghi một lần đọc nhiều lần" có thể hiểu là hai lớp lưu trữ.

Postgres giữ metadata:

```
agent_id
version
digest
signature
created_at
status
object_uri
```

Ví dụ:

```
support-agent | 1.4.2 | sha256:abc... | signed | ...
```

Còn object storage giữ artifact thực tế:

```
agent-v1.4.2.tar
agent-v1.4.2.yaml
```

WORM = Write Once Read Many.

Nghĩa là:

```
publish một lần
      |
      v
   không sửa
      |
      v
  đọc nhiều lần
```

Điều này hỗ trợ audit và reproducibility.

6. "Bí mật chỉ lưu tham chiếu" là gì?

Đây là một điểm bảo mật rất quan trọng.

Không nên nhét secret thật vào agent definition:

```
api_key: "sk-abc123..."
```

Thay vào đó:

```
api_key: "{{AGENT.OPENAI_SECRET}}"
```

hoặc sau khi resolve:

```
api_key_ref: "openbao://prod/support/openai-key"
```

Runtime biết secret nằm ở đâu, nhưng artifact không chứa secret thực tế.

Khi chạy trong cluster:

```
Agent Runtime
      |
      | secret reference
      v
OpenBao / secret store
      |
      v
secret thật
```

Như vậy cùng một artifact có thể chạy ở nhiều môi trường mà không chứa credential của môi trường nào.

7. "Chuyển agent giữa môi trường không sửa một chữ" nghĩa là gì?

Đây là mục tiêu chính của thiết kế.

Ví dụ cùng artifact:

```
agent v1.4.2
```

được promote:

```
DEV
 |
 v
STAGING
 |
 v
PRODUCTION
```

Không làm:

```
agent-dev.yaml
agent-staging.yaml
agent-prod.yaml
```

mỗi file lại sửa một chút.

Thay vào đó chỉ có:

```
agent-v1.4.2.template
```

và mỗi môi trường có bindings riêng:

```
DEV bindings
STAGING bindings
PROD bindings
```

Ví dụ:

```
                 agent v1.4.2
                       |
          +------------+------------+
          |            |            |
          v            v            v
        DEV         STAGING        PROD

KB      kb-dev       kb-stg        kb-prod
LLM     model-small  model-test    model-prod
TOOL    tool-dev     tool-stg      tool-prod
```

Agent definition không đổi.

8. Tại sao câu "thứ chạy ở production đúng là thứ đã đánh giá" quan trọng?

Giả sử QA đánh giá:

```
agent v1.4.2
```

và kết luận:

```
PASS
```

Nếu trước khi deploy prod ai đó sửa system prompt một dòng, thì production thực tế không còn chạy thứ QA đã kiểm thử.

Thiết kế immutable artifact tránh điều đó:

```
Build once
   |
   v
Test exact artifact
   |
   v
Approve exact artifact
   |
   v
Deploy exact artifact
```

Không phải:

```
Test version A
   |
   v
sửa config hoặc code
   |
   v
deploy version A'
```

9. "Nối chỗ trống theo biên từ" là gì?

Ý này có vẻ liên quan đến cách substitute placeholder một cách chặt chẽ.

Ví dụ template:

```
model={{LLM.DEFAULT}}
```

Runtime chỉ thay đúng token:

```
{{LLM.DEFAULT}}
```

chứ không làm replace lỏng lẻo theo substring.

Ví dụ nếu có:

```
{{LLM.DEFAULT}}
{{LLM.DEFAULT_FALLBACK}}
```

thì không được replace `"LLM.DEFAULT"` bừa rồi làm hỏng placeholder thứ hai.

Nói cách khác, substitution phải parse placeholder như một token hoàn chỉnh.

10. "Sai một chỗ là dừng ngay" nghĩa là fail-fast

Giả sử template có:

```
knowledge: "{{KB.MAIN}}"
tool: "{{TOOL.SEARCH}}"
model: "{{LLM.DEFAULT}}"
```

nhưng production config thiếu:

```
TOOL.SEARCH
```

Thiết kế không cho chạy kiểu:

```
tool: ""
```

hoặc:

```
tool: null
```

rồi hy vọng hệ thống vẫn hoạt động.

Nó phải fail ngay:

```
Resolve KB.MAIN       -> OK
Resolve LLM.DEFAULT   -> OK
Resolve TOOL.SEARCH   -> NOT FOUND
                         |
                         v
                       STOP
```

Ví dụ lỗi:

```
AgentResolutionError:
Missing required binding TOOL.SEARCH
for agent support-agent@1.4.2
environment=prod
```

Đây gọi là fail closed hoặc fail fast. Nó tốt hơn rất nhiều so với để agent chạy với cấu hình nửa đúng nửa sai.

Toàn bộ cơ chế có thể hình dung như sau

```
                 Agent Runtime
                       |
                       | cần support-agent
                       v
                version-svc
                       |
                       | pinned = v1.4.2
                       v
             immutable artifact
             support-agent@1.4.2
                       |
                       | verify Ed25519
                       v
                  VALID / INVALID
                       |
                       v
                 Resolve template
                       |
        +--------------+--------------+
        |              |              |
     {{KB.*}}       {{LLM.*}}      {{TOOL.*}}
        |              |              |
        v              v              v
   prod bindings   prod bindings  prod bindings
        |
        +--------------+--------------+
                       |
                       v
             resolved agent config
                       |
                       | all placeholders valid?
                 YES --+-- NO
                  |         |
                  v         v
                RUN        STOP
```

Nếu tóm lại bằng một câu:
Agent version là artifact bất biến đã được kiểm thử, môi trường chỉ cung cấp các binding để điền vào placeholder, và Runtime chỉ chạy khi xác minh xong artifact và resolve đủ mọi placeholder.

Điểm quan trọng nhất là phân biệt hai thứ:

```
Agent definition
= logic và cấu hình đã version hóa, bất biến

Environment bindings
= giá trị cụ thể của dev, staging, prod
```

Chính việc tách hai lớp này giúp production chạy đúng artifact đã được review và test, nhưng vẫn dùng đúng KB, tool, LLM endpoint và secret của production.
