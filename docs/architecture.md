# Kiến trúc qnos-harness — bản đồ tổng

File này là bản đồ của cả sản phẩm: harness để làm gì, gồm những khối nào, việc chảy qua các khối ra sao, luật nào áp cho mọi khối. Thiết kế chi tiết của từng khối nằm cạnh mã của khối đó; file này chỉ trỏ tới. Luật đặt tài liệu ở điều 5 của `CLAUDE.md` ở gốc kho.

Số đếm và danh sách (skill, hook, agent, luật) không ghi ở đây. Chúng đọc từ mã: `skills/`, `agents/`, `manifests/hooks.json`, `manifests/files.json`.

## Harness để làm gì

Harness là bộ công cụ bọc quanh Claude Code để việc Claude làm cho Giám đốc trong vault đúng chuẩn mà không dựa vào lời dặn. Nó phải đạt tám thuộc tính:

| Thuộc tính | Nghĩa một câu | Khối giữ |
|---|---|---|
| Định tuyến | Việc vào được xếp đúng loại; mỗi loại một quy trình chuẩn | `skills/` |
| Nạp tri thức | Mỗi loại việc có danh sách nguồn phải đọc trước khi làm | `rules/`, `skills/`, `hooks/` |
| Cổng kiểm cưỡng bức | Máy kiểm tự chạy khi ghi file và trước khi kết phiên; trượt là phải sửa | `hooks/`, `gates/` |
| Vết theo lượt | Mỗi lượt để lại một dòng ghi: làm gì, cổng nào chạy, đạt hay trượt, file nào đổi | `llmops/`, `traces/` |
| Vòng học | Lỗi bị bắt thành bài học và ca kiểm hồi quy; đổi luật hay skill phải qua bộ đề và Giám đốc duyệt | `llmops/`, `instincts/`, `evals/`, `install/` |
| Thợ chuyên biệt | Mỗi loại việc lặp lại có skill và agent riêng, khai khuôn và quyền dùng công cụ | `skills/`, `agents/` |
| Kho riêng, vault nhận bản máy sinh | Kho này là bản gốc của mọi máy móc; vault chỉ nhận bản vật hóa và sản phẩm đầu ra | `install/`, `manifests/` |
| Đo trước, dựng thợ sau | Vết, dashboard và phép chấm có trước; thợ mới được đo ngay từ lần chạy đầu | `llmops/` |

Năm nguyên tắc mà mọi thiết kế trong kho phải quy về được:

1. **Cỗ máy chính là Claude Code, dùng nguyên sức.** Không có chương trình trung gian gọi model. Mọi cấu phần là đồ chính hãng của Claude Code (skill, subagent, hook) cộng script Python thuần.
2. **Quản trị bằng cơ chế, không bằng lời dặn.** Luật muốn có hiệu lực phải thành file, script hoặc hook chạy được. Phần không ép cứng được thì phát hiện qua vết.
3. **Kiểm tất định tách khỏi giám khảo.** Thứ máy kiểm được thì script kiểm và chặn. Thứ phải đọc hiểu thì một phiên riêng không mang ngữ cảnh của người viết chấm sau.
4. **Vault chỉ nhận bản máy sinh.** Sửa ở kho này rồi `make release`; bản trong vault mang `generated_from:` và bị hook chặn sửa tay.
5. **Một file hai độc giả.** Quy trình cho model và dữ liệu cho máy chấm nằm cùng một file skill, không nuôi hai nguồn song song.

Phạm vi: harness phục vụ phiên Giám đốc ra lệnh và hai việc chạy theo lịch (ca đêm, theo dõi tín hiệu).

## Các khối

Mỗi khối là một thư mục cấp một. Cột "Tài liệu thiết kế" là nơi đọc tiếp.

| Khối | Trách nhiệm | Tài liệu thiết kế |
|---|---|---|
| `rules/` | Bản gốc luật của vault và luật cá nhân, nạp vào ngữ cảnh theo `paths:` | `CLAUDE.md` gốc kho, điều 1 |
| `skills/` | Quy trình từng loại việc. Skill dạng đồ thị có nút script, nút phán đoán và điểm dừng hỏi Giám đốc | `skills/<tên>/source/README.md` |
| `agents/` | Hợp đồng của từng thợ: vai, quy trình, bảo mật, format, tiêu chí dừng, quyền dùng công cụ, cách xử lý khi thiếu dữ liệu | Từng file trong `agents/` |
| `hooks/` | Máy chạy theo sự kiện của Claude Code: chặn, nhắc, nạp, chấm ngay trong phiên | `hooks/README.md` |
| `gates/` | Máy kiểm chạy trên một file sản phẩm | `gates/README.md` |
| `llmops/` | Gom vết theo lượt, chấm, dashboard, ca đêm, bảng điểm skill và luật | `llmops/README.md` |
| `instincts/` | Mẫu kho bài học; kho thật nằm ngoài git ở `~/.config/qnos/instincts/` | `docs/learning-loop.md` |
| `evals/` | Bộ đề máy (`deterministic/`), bộ đề giám khảo (`judged/`), ca hồi quy từ lỗi thật (`dataset/`); ba ngăn tách hẳn | `evals/dataset/README.md`, `evals/judged/README.md` |
| `install/`, `manifests/` | Vật hóa kho vào vault theo danh mục; nghi thức phát hành | `install/README.md` |
| `workflows/` | Việc máy tự chạy: pre-commit chạy bộ đề, lịch ca đêm | `workflows/README.md` |
| `tools/` | Script tiện ích của kho | `tools/README.md` |
| `traces/` | Vết chạy, không vào git | `llmops/README.md` |

Mức ép của hợp đồng agent: ba mục ép cứng được (quyền dùng công cụ do Claude Code chặn theo khai báo, đường dẫn cấm do hook chặn, format do hook lint và hook kết phiên). Bốn mục còn lại (đúng thứ tự quy trình, nạp đủ tri thức, tiêu chí dừng, xử lý thiếu dữ liệu) máy phát hiện qua vết và giám khảo chấm sau.

## Một việc chảy qua các khối

```
Giám đốc gõ lệnh
  → hook nạp bài học khớp câu lệnh        hooks/
  → skill của loại việc nạp nguồn phải đọc skills/, rules/
  → agent làm việc trong vault            agents/
  → mỗi lần ghi file: hook lint, trượt
    thì trả lỗi cho model tự sửa          hooks/, gates/
  → kết phiên: hook tổng kiểm             hooks/
  → sản phẩm vào vault

Sau phiên
  → gom vết theo lượt, chấm               llmops/
  → ca đêm: chưng bài học, lint toàn
    vault, báo cáo sáng                   llmops/
  → Giám đốc duyệt đề xuất → sửa kho
    → bộ đề xanh → make release           evals/, install/
```

Loại việc có vòng nghiên cứu thì agent nghiên cứu chạy trước, agent viết chỉ viết từ bản tóm có nguồn. Skill không gọi skill khác; chuỗi nhiều skill do `skills/run-workflow` xâu theo file YAML trong `skills/run-workflow/workflows/`.

## Ba mặt tổ chức mọi việc

Mọi việc được xếp theo ba mặt độc lập, mỗi mặt quyết một phần của harness:

| Mặt | Câu hỏi | Quyết phần nào |
|---|---|---|
| Hoạt động | Claude làm việc theo trình tự nào? | Đồ thị skill nào chạy |
| Sản phẩm | Claude làm ra thứ gì? | Bộ khuôn nào được nạp |
| Lĩnh vực nghiệp vụ | Việc thuộc mảng nào? | Ngữ cảnh và nguồn bằng chứng được nạp, qua `CLAUDE.md` của project trong vault |

Một hoạt động trên một sản phẩm chỉ có một cách làm. Bảng hoạt động, động từ và đối tượng của tên skill ở điều 8 của `CLAUDE.md` gốc kho; luật "một việc, một cách làm" ở điều 9, thi hành bằng skill `improve-harness`.

## Các cơ chế chạy qua nhiều khối

| Cơ chế | Đi qua | Tài liệu |
|---|---|---|
| Vòng học | Sổ bài học của vault, `llmops/`, `instincts/`, `hooks/`, ca đêm | `docs/learning-loop.md` |
| Ba đồ thị | `skills/`, vết lần chạy skill, script nạp Neo4j | `docs/three-graphs.md` |

## Luật áp cho mọi khối

- **Ranh giới ghi Neo4j.** Chỉ script nạp được ghi vào Neo4j. Agent chỉ đọc qua MCP chỉ đọc. Chi tiết ở `docs/three-graphs.md`.
- **Kho công khai.** Không câu văn, số liệu hay tên người thật của vault trong kho. Phần riêng tư của một skill nằm ở `skills/<tên>/learned/`, bị `.gitignore` chặn.
- **Secret.** Khóa và token nằm ở `~/.config/qnos/`, ngoài mọi kho; `mcp-configs/` chỉ giữ khuôn có chỗ điền biến môi trường.
- **Phát hành.** Bộ đề xanh và Giám đốc xác nhận rồi mới vật hóa vào vault. Ca đêm và mọi máy khác chỉ đề xuất.
- **Tên.** Định danh máy bằng tiếng Anh, nhãn hiển thị bằng tiếng Việt; dạng tên theo vai, ở điều 8 của `CLAUDE.md` gốc kho.
