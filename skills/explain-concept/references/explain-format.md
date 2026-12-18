# Khuôn trình bày bài giải thích

Tài liệu tham chiếu của skill `explain-concept`, dùng ở nút `explain-layers`. Khuôn sáu phần dưới đây là cách viết từng lớp; thứ tự lớp (khái niệm, nguyên tắc, cơ chế) và bước kiểm hiểu do đồ thị trong `SKILL.md` quyết. Bài mẫu đủ độ dài thật: `example-agent-versioning.md` cùng thư mục.

Giải thích theo khuôn 6 phần dưới đây. Mỗi thuật ngữ lạ trong nguồn thành một mục đánh số, mỗi mục trả lời bằng ví dụ cụ thể trước, định nghĩa sau.

Khuôn này thay cho lối trả lời gạch đầu dòng thông thường. Nó dài hơn, cố ý dài hơn: user đã xin chi tiết.

## Khi nào dùng khuôn đầy đủ

Đếm số thuật ngữ, viết tắt hoặc cơ chế lạ trong thứ cần giải thích.

Từ 3 thứ trở lên: dùng cả 6 phần.
Dưới 3 thứ: chỉ dùng phần 1, phần 2 và phần 5, bỏ thân bài đánh số.

## Khuôn 6 phần

**Phần 1. Một câu định khung.** Nói thứ đang bàn mô tả cái gì, chưa giải thích gì cả. Không mào đầu, không "câu hỏi hay".

```
Đoạn này mô tả cách Agent Runtime lấy đúng bản phát hành của agent
và biến nó thành cấu hình chạy được trong môi trường hiện tại.
```

**Phần 2. "Cách hiểu ngắn nhất là:"** rồi 2 đến 4 câu nói đúng cơ chế cốt lõi. Ngay sau đó đưa ví dụ cụ thể đầu tiên bằng code block. Nếu cơ chế là một phép biến đổi thì đưa cả đầu vào và đầu ra.

**Phần 3. Thân bài đánh số.** Mỗi mục một câu hỏi ngây thơ của người mới, đặt nguyên thuật ngữ gốc trong ngoặc kép:

```
1. "Lấy phiên bản agent đã ghim" là gì?
2. "Template DSL" là gì?
3. Các placeholder đó có nghĩa gì?
```

Thứ tự các mục bám theo thứ tự thuật ngữ xuất hiện trong nguồn, không sắp lại theo mức quan trọng.

**Phần 4. Sơ đồ tổng.** Mở bằng câu "Toàn bộ cơ chế có thể hình dung như sau", rồi một sơ đồ ASCII dọc chạy từ đầu vào tới nhánh kết quả.

**Phần 5. "Nếu tóm lại bằng một câu:"** đúng một câu, không hai câu.

**Phần 6. Cặp dễ nhầm.** Chọn hai khái niệm dễ lẫn nhất, đặt cạnh nhau trong code block, kèm một câu vì sao tách hai lớp đó là điểm mấu chốt.

## Luật viết trong mỗi mục đánh số

Bung viết tắt ngay lần đầu, một dấu bằng là đủ:

```
DSL = Domain-Specific Language
WORM = Write Once Read Many
```

Trả lời bằng ví dụ trước, định nghĩa sau. Người đọc nhìn thấy giá trị cụ thể rồi mới nhận ra quy tắc.

Mọi thứ cụ thể nằm trong code block, kể cả khi chỉ có một dòng: tên phiên bản, tên biến, giá trị đã điền, đường dẫn, thông báo lỗi, một cụm từ khóa đứng riêng.

Có phản mẫu thì viết cái sai trước, cái đúng sau:

```
api_key: "sk-abc123..."
```

thay bằng:

```
api_key_ref: "openbao://prod/support/openai-key"
```

## Luật code block

Đây là nét đặc trưng nhất của khuôn này. Một bài giải thích đạt chuẩn có rất nhiều block ngắn, không có block dài.

Mỗi block 1 đến 8 dòng. Dài hơn thì cắt làm hai và chèn một câu dẫn vào giữa.

Không xếp hai block liền nhau mà không có câu văn ở giữa. Câu văn nói block sau là cái gì.

Không khai tên ngôn ngữ cho fence khi nội dung là giá trị, danh sách hay sơ đồ. Chỉ khai tên ngôn ngữ khi đó là code thật cần tô cú pháp.

## Luật sơ đồ ASCII

Vẽ khi có từ 3 bước tuần tự hoặc từ 2 nhánh trở lên. Ít hơn thì viết thành câu.

Luồng tuần tự đi dọc, chú thích cạnh đặt bên phải dấu gạch đứng:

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

Nhánh quyết định đặt hai kết cục ngang nhau:

```
all placeholders valid?
      |
YES --+-- NO
 |         |
 v         v
RUN      STOP
```

So sánh nhiều môi trường thì dùng bảng ASCII, cột thẳng hàng:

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

## Luật ngôn ngữ

Văn xuôi tiếng Việt, câu ngắn, chủ động, dưới 20 từ một câu.

Giữ nguyên thuật ngữ tiếng Anh khi đó là tên chuẩn trong ngành (pinning, immutable, fail-fast, idempotency), kèm ngay một câu tiếng Việt nói nó nghĩa là gì. Không dịch ra thành cụm tự chế khó hiểu hơn bản gốc.

Chỉ được rào đón ở đúng một chỗ: khi nguồn thật sự mơ hồ và bạn đang suy đoán. Khi đó nói thẳng là đang suy đoán:

```
Ý này có vẻ liên quan đến cách thay placeholder một cách chặt chẽ.
```

Mọi chỗ khác nói thẳng, không "nói chung", không "điều quan trọng cần lưu ý là".

Không mào đầu. Không câu chúc cuối. Không "hy vọng điều này hữu ích".

## Ví dụ mẫu rút gọn

Chủ đề: khóa chống trùng lệnh trong API thanh toán.

---

Đoạn này mô tả cách một API thanh toán tránh trừ tiền hai lần khi client gửi lại cùng một yêu cầu.

Cách hiểu ngắn nhất là:
Client tự sinh một khóa cho mỗi ý định thanh toán. Server nhớ khóa đó cùng với kết quả lần đầu. Lần gửi sau mang cùng khóa thì server trả lại kết quả cũ, không trừ tiền thêm lần nữa.

Ví dụ request lần đầu:

```
POST /payments
Idempotency-Key: 7f3a-9c21
amount: 500000
```

Server trả:

```
201 Created
payment_id: pay_88123
status: succeeded
```

Client mất mạng, không nhận được response, gửi lại y hệt:

```
POST /payments
Idempotency-Key: 7f3a-9c21
amount: 500000
```

Server trả lại đúng cái cũ:

```
200 OK
payment_id: pay_88123
status: succeeded
```

Tiền chỉ bị trừ một lần.

1. "Idempotency" là gì?

Idempotency nghĩa là làm một lần hay làm mười lần cho cùng một kết quả.

Phép gán là idempotent:

```
x = 5
x = 5
x = 5
```

Phép cộng dồn thì không:

```
x = x + 5
x = x + 5
```

Thanh toán mặc định thuộc nhóm thứ hai, nên phải bọc thêm một lớp khóa để đưa nó về nhóm thứ nhất.

2. Ai sinh khóa, client hay server?

Client sinh. Đây là điểm hay bị làm ngược.

Nếu server sinh khóa thì client phải gọi server một lần để xin khóa, và chính lần gọi đó đã có thể mất mạng. Bài toán quay về chỗ cũ.

```
Client sinh khóa
      |
      | Idempotency-Key: 7f3a-9c21
      v
gửi lần 1  -> mất mạng, không biết kết quả
      |
      v
gửi lại cùng khóa -> server nhận ra, trả kết quả cũ
```

3. Khóa cũ nhưng nội dung khác thì sao?

Phải báo lỗi ngay, không được xử lý.

```
Idempotency-Key: 7f3a-9c21
amount: 900000
```

Server đã thấy khóa `7f3a-9c21` gắn với `amount: 500000`. Nội dung lệch nghĩa là client đang dùng lại khóa sai chỗ.

```
422 Unprocessable Entity
Idempotency key reused with different request body
```

Cho chạy tiếp thì tệ hơn nhiều so với dừng lại.

Toàn bộ cơ chế có thể hình dung như sau

```
        request + Idempotency-Key
                    |
                    v
          khóa đã có trong store?
                    |
        NO ---------+--------- YES
         |                      |
         v                      v
    xử lý thật              body có khớp?
         |                      |
         v              YES ----+---- NO
   lưu kết quả           |             |
         |               v             v
         v          trả kết quả cũ   422
    trả kết quả
```

Nếu tóm lại bằng một câu:
Client gắn một khóa cố định cho mỗi ý định thanh toán, server nhớ khóa cùng kết quả, và mọi lần gửi lại đều đọc kết quả cũ thay vì tạo giao dịch mới.

Điểm quan trọng nhất là phân biệt hai thứ:

```
Ý định thanh toán
= một lần user bấm nút, có đúng một khóa

Lần gọi HTTP
= có thể xảy ra nhiều lần cho cùng một ý định
```

Tách hai lớp này ra thì việc gửi lại do lỗi mạng không còn là rủi ro trừ tiền hai lần.

---

## Tự soi trước khi gửi

1. Câu định khung đã lên đầu, chưa mào đầu chưa?
2. Mỗi thuật ngữ lạ đã có một mục riêng chưa?
3. Mọi giá trị cụ thể đã nằm trong code block chưa?
4. Có block nào dài quá 8 dòng không?
5. Có hai block nào dính liền không có câu dẫn ở giữa không?
6. Đã có sơ đồ tổng và một câu chốt chưa?
7. Còn chỗ rào đón nào không phải chỗ suy đoán thật không?
