# Kiến trúc thi công — ghi chú kỹ thuật

Tài liệu này ghi cách hiện thực; quyết định thiết kế (intent 8 thuộc tính, 6 mảnh, 3 đợt) sống ở bản thiết kế trong vault — lệch nhau thì bản trong vault thắng.

## Nguồn dữ liệu của LLMops

- **Transcript JSONL của Claude Code** (`~/.claude/projects/<slug dự án>/*.jsonl`): mỗi phiên một file, mỗi dòng một sự kiện — máy ghi, không phải model tự khai. Hai slug đang quét khai ở `llmops/config.py`.
- **Thư mục con của phiên** `<phiên>/subagents/`: mỗi subagent một cặp `agent-*.jsonl` + `agent-*.meta.json`; nối với lượt cha qua `toolUseId`.
- Các trường giàu tín hiệu đã dùng: `entrypoint`/`version`/`permissionMode` (cửa vào) · attachment `nested_memory` (CLAUDE.md nạp giữa phiên, kèm toàn văn) · `compactMetadata` + `isCompactSummary` (nén ngữ cảnh: token vứt + bản tóm tắt) · attachment `hook_success`/`async_hook_response` với `hookEvent` (pre/post/stop, cả `PostToolUseFailure`) · `attributionSkill` + attachment `invoked_skills` (skill chạy trong lượt).

## Đơn vị vết = LƯỢT

Một lượt = một lần Giám đốc gõ lệnh, tới khi Claude dừng lại chờ. Ranh giới cắt theo dòng `type=user` không meta / không sidechain / nội dung là chuỗi người gõ. Subagent nhúng làm bản ghi con của lượt; reads/writes/skill của subagent gộp vào lượt cha khi chấm.

## Luật tra-trước-viết — sống ở vault, không sống ở config

- Luật khai thành bảng kẹp giữa cặp dấu `<!-- tra-truoc-viet:start/end -->` trong CLAUDE.md của vault (`QN OS/CLAUDE.md` = luật chung; CLAUDE.md vùng nào giữ luật vùng đó, vd `07 EA Artifacts/CLAUDE.md`). Một file hai độc giả: người đọc thấy bảng thường, máy bóc theo cặp dấu.
- Quy ước ô nguồn: mỗi token backtick là một điều kiện AND · `HOẶC` tách phương án · `skill:tên` = lượt chạy skill đó tính là đã nạp chuẩn.
- `llmops/rule_matcher.py` bóc luật từ HAI phía: (a) ngữ cảnh thật của lượt (khối claudeMd đầu phiên + `nested_memory`, tích lũy cả phiên) và (b) vault hiện hành. Từ đó verdict 3 trạng thái: **đạt** · **vi phạm** (luật nạp mà tra thiếu — lỗi vùng LLM agent) · **luật chưa nạp** (luật hiện hành nhưng không vào ngữ cảnh — lỗi vùng System prompt, sửa cấu hình nạp chứ không sửa model). "Tra" tính đến TRƯỚC lần ghi đầu vào mỗi (file × luật); tra sau khi viết không tính.

## Đường ống

```
turn_traces.py  đọc transcript + subagents MỘT LẦN → traces/turn-traces.jsonl
              (mỗi dòng MỘT LƯỢT: dữ liệu từng ô sơ đồ + hooks + nén ngữ cảnh
               + luật đã nạp + gate verdict + 4 phép chấm + subagent nhúng)
turn_checks.py     4 phép chấm mức lượt: bảo mật · format (lint_document) ·
              tra-trước-viết (qua rule_matcher.py) · mã EA (gates/lint_ea_artifact theo artifact D)
session_recap.py      sinh recap 2–3 câu mỗi phiên bằng Haiku (`claude -p`) lúc build —
              cache traces/session-recap.json theo (phiên, số lượt); phiên không đổi
              không tốn token lại; QNOS_RECAP=0 tắt sinh mới (chỉ dùng cache)
dashboard.py  → dashboard/index.html (tự chứa, mở local, make serve → :9831)
```

## Dashboard — bàn khám nghiệm theo lượt

- **Mục đích:** Giám đốc cầm một lỗi, lần ngược ra lượt gây lỗi, khoanh vùng nguyên nhân trên sơ đồ để chọn giải pháp đúng vùng.
- **Cửa chính:** ô tìm trên thanh đầu — dán câu văn sai, máy quét nội dung các lần Edit/Write của mọi lượt đã gom (kể cả trong subagent) → bấm kết quả nhảy thẳng vào lượt.
- **Điều hướng ba tầng:** nav phiên → dải lượt ngang (vạch xanh = có ghi file · đỏ = có cờ) → sơ đồ đổ số của MỘT lượt đang chọn; bấm subagent trong ô Agentic Tools thì sơ đồ đổi chủ thể (breadcrumb + nút quay ra).
- **Sơ đồ:** bản vẽ tọa độ tĩnh 1300×900, giữ bố cục ba khung (đỏ Harness · cam Loop · xanh LLM Ops). Khác bản phiên cũ: thêm ô **Hooks** (pre/post/stop + lần báo lỗi) trong khung Loop · **Reply đổi thành Result** (file ghi, đoạn cũ so đoạn mới) · Gateway chỉ nói cửa vào (`entrypoint · version · permissionMode`) · Deterministic = 4 phép chấm. Tên ô cố định, số liệu đứng SAU tên.
- **Luật gắn nhãn (đã chốt):** theo CƠ CHẾ — mỗi sự kiện đúng một nhà (mọi tool call ở Agentic Tools); ô vay mượn không giữ log, chỉ hiện chỉ số suy ra (Retrieval Gate = verdict của rule_matcher.py). LLM-as-judge · Gate · Release vẽ mờ "chưa lắp" (Đợt 2–3).

## Giới hạn hiện tại — biết mà không giấu

- Phiên trước ngày khối luật vào vault chấm ra "luật chưa nạp" (đúng sự thật lịch sử), không ra "vi phạm".
- Phép format lint TRẠNG THÁI HIỆN TẠI của file — file đã được phiên sau sửa sạch thì không còn tính lỗi.
- Vi phạm bảo mật chỉ khoanh vùng; Giám đốc chỉ định trực tiếp là ngoại lệ hợp lệ mà máy không phân biệt được.
- Log mỗi ô có trần số mục (khai ở `turn_traces.CAP`) — log đầy đủ vẫn nằm trong transcript gốc.
- Tra cứu của subagent gộp vào cuối chuỗi reads của lượt cha tại điểm gọi — đủ đúng cho chấm "trước/sau", chưa xếp xen kẽ tuyệt đối khi nhiều agent chạy song song.

## Vòng học — khuôn bản ghi và hai cửa nạp

Thiết kế sống ở ticket «Khuôn bài học có từ khóa kích hoạt và nhãn hiệu quả» trong vault (project Harness vận hành vault); mục này chỉ ghi cách hiện thực. Khuôn mượn giao thức phản tỉnh của Harness² (Google Research, arXiv 2610.14224, hàm `experience()` trong `harness2/core/prompts.py`): bài học phải có tình huống kích hoạt, bằng chứng và nhãn hiệu quả, không chỉ điểm tin cậy.

- **Bản ghi** (`~/.config/qnos/instincts/instinct-store.jsonl`, khóa tiếng Anh): `content` · `cue` (danh sách từ khóa kích hoạt) · `evidence` · `verdict` (`confounded` mặc định · `helped` · `no_effect` · `hurt`) · `verdict_at` · `verdict_note`, cộng sáu trường cũ. `learning_loop.normalize_instinct` bù mặc định lúc đọc nên kho cũ không cần chuyển đổi.
- **Chưng từ sổ** (`learning_loop.distill_from_lessons`): lời dặn lấy từ nhãn «Luật rút ra» hoặc «Suy ra» (kể cả «Suy ra (mốc kích hoạt)»); bằng chứng từ «Lỗi» / «Chuyện xảy ra» / «Bối cảnh»; từ khóa từ «Từ khóa kích hoạt», tách bằng dấu chấm giữa; dòng «TÁI PHẠM» đặt `verdict = no_effect`. Khi trộn vào kho, `cue` và `evidence` theo sổ; `verdict` do người đặt (có `verdict_at`) thì máy không ghi đè.
- **Hai cửa nạp**, cùng ngưỡng 0,7 và cùng luật loại nhãn `no_effect` / `hurt`: `hooks/load_instincts.py` (SessionStart) nạp tối đa 6 bài KHÔNG có `cue`; `hooks/load_instincts_for_prompt.py` (UserPromptSubmit) nạp tối đa 3 bài có một từ khóa nằm trong câu lệnh vừa gõ, mỗi bài một lần trong một phiên (sổ đã nạp ở `~/.config/qnos/instincts/prompt-injected/<session>.json`, tự dọn sau 7 ngày). Thêm từ khóa cho một bài là chuyển nó từ cửa đầu phiên sang cửa theo lệnh.
- **Cửa ra cho nhãn xấu:** `learning_loop.red_flags` liệt kê bài sống mang `no_effect` / `hurt`; `night_shift.py` nối vào mục cờ đỏ của báo cáo sáng. `make learn` khi không có bài mới in «không có bài học mới — kết quả hợp lệ» kèm hai dòng độ phủ (`coverage_lines`).

## Quy ước code

- Python thuần stdlib, không thư viện ngoài; hàm chấm là hàm thuần để bộ đề trong `evals/deterministic/` kiểm được.
- Đường dẫn/hằng số chỉ khai ở `llmops/config.py`; riêng LUẬT không khai ở config — luật sống trong CLAUDE.md vault.
- Nhãn hiển thị trên dashboard bằng tiếng Việt đầy đủ, không mã tự chế.
