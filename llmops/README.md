# Khối llmops — gom vết, chấm, báo cáo

Khối này đọc vết các phiên làm việc, chấm từng lượt, và sinh dashboard cùng báo cáo sáng của ca đêm. File này là tài liệu thiết kế của khối; bản đồ cả sản phẩm ở `docs/architecture.md`, cơ chế vòng học ở `docs/learning-loop.md`.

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

## Quy ước code

- Python thuần stdlib, không thư viện ngoài; hàm chấm là hàm thuần để bộ đề trong `evals/deterministic/` kiểm được.
- Đường dẫn/hằng số chỉ khai ở `llmops/config.py`; riêng LUẬT không khai ở config — luật sống trong CLAUDE.md vault.
- Nhãn hiển thị trên dashboard bằng tiếng Việt đầy đủ, không mã tự chế.

## Máy dò trên quan hệ giữa nhiều file

Hai máy làm việc trên cả vault thay vì một file lúc ghi. `wikilink_adjacency.py` dựng bảng lân cận wikilink từ nội dung để dò file mồ côi và file cô lập hai chiều (`make adjacency`). `standard_ledger.py` giữ sổ dấu chuẩn ngoài vault để dò file từng chấm sạch dưới bộ chuẩn nay đã đổi (`make standard`).

## Ca đêm

Việc theo lịch dùng hai tầng: launchd giữ giờ cố định, hook đầu phiên chạy bù có dấu chống chạy trùng; không dùng cron. `night_shift.py` chạy lúc 02:17 qua launchd (`workflows/com.qnos.night-shift.plist`), chạy bù lúc đăng nhập bằng hook `catch_up_night_shift`. Thứ tự: gom vết và chấm, chưng vòng học, lint toàn vault, gieo dấu chuẩn, viết báo cáo sáng vào nhật ký của vault. Bước lint toàn vault chạy thêm hai phép kiểm tham chiếu trần và xuất xứ lẫn trong thân bài ở chế độ đếm: số đếm vào dòng kết quả, không vào danh sách file lỗi. Ca đêm chỉ đề xuất; nó không commit và không phát hành.
