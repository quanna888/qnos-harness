# Hooks

Hook là các automation chạy theo sự kiện — kích hoạt trước hoặc sau khi Claude Code thực thi một tool trong phiên làm việc ở vault. Hook cưỡng chế luật vault bằng cơ chế thay vì lời dặn: bắt lỗi ngay lúc ghi file, chặn hành vi cấm trước khi nó xảy ra, và không cho kết phiên khi sản phẩm còn lỗi máy.

Khuôn tài liệu và quy ước vận hành chép từ hooks/README.md của repo everything-claude-code (ECC); thân kiểm là gate riêng của harness này.

**Quan hệ materialized:** thư mục này là BẢN GỐC của mọi hook. `make install` sinh cấu hình vào `.claude/settings.json` của vault kèm nhãn generated. Muốn sửa hook: sửa ở đây rồi chạy `make install` lại — cấm sửa bản máy-sinh trong vault.

## Cách hook chạy

```
Giám đốc gõ lệnh → Claude chọn tool → PreToolUse hook → tool chạy → PostToolUse hook → … → Stop hook khi kết phiên
```

- **PreToolUse** — chạy TRƯỚC khi tool thực thi. Được quyền chặn (exit code 2 → tool không chạy) hoặc chỉ nhắc (stderr, exit 0).
- **PostToolUse** — chạy SAU khi tool xong. Không hủy được việc đã xảy ra; exit code 2 đưa nguyên văn lỗi về cho model xử lý ngay trong phiên (vòng tự sửa).
- **Stop** — chạy khi Claude định kết thúc lượt trả lời. Exit code 2 chặn kết phiên, buộc model quay lại sửa.
- **SessionStart** — chạy khi phiên mở; stdout của hook được đưa vào NGỮ CẢNH phiên — harness dùng để tiêm instinct từ kho vòng học (bài không có từ khóa kích hoạt).
- **UserPromptSubmit** — chạy khi Giám đốc gõ mỗi câu lệnh, trước khi model đọc; stdout được đưa vào ngữ cảnh của chính lượt đó — harness dùng để tiêm bài học có từ khóa kích hoạt khớp câu lệnh. **SessionEnd / PreCompact** chưa dùng.

Bản thiết kế các hook (danh sách, quyền, phạm vi) sống ở vault: `QN OS/03 Projects/Harness vận hành vault/(C) Ticket — Áp quy ước everything-claude-code vào Đợt 2 harness.md` — lệch nhau thì ticket thắng, file này sửa theo.

## Cài đặt

```bash
make install     # sinh cấu hình hook + agent + skill vào .claude/ của vault, ghi file trạng thái cài
```

Lệnh cài đọc manifest (cái-gì-cài-đi-đâu) và ghi file trạng thái để lệnh gỡ đối chiếu — gỡ xong `.claude/` của vault sạch bản máy-sinh. Không copy tay từng file.

## Hook PreToolUse

| Hook | Matcher | Hành vi | Exit code | Trạng thái |
|------|---------|---------|-----------|------------|
| `block-generated-file-edit` | `Write\|Edit` | Chặn sửa ĐÈ file đang tồn tại trong `99 Templates/` (template gốc) và file máy-sinh có `do_not_edit: true` / `generated_from:` trong frontmatter. Tạo file mới không chặn. | 2 (chặn) | Có sẵn |
| `warn-no-read-zone` | `Read` | Nhắc luật khi đọc `98 Ignore/` (thùng rác mềm — không nạp context từ đây). Không chặn cứng: Giám đốc chỉ định trực tiếp là ngoại lệ hợp lệ mà máy không phân biệt được. | 0 (nhắc) | Có sẵn |
| `guard-agent-write-zone` | `Write\|Edit` | Agent có hợp đồng trong `agents/` chỉ được ghi trong vùng khai `writes_to:` của hợp đồng (nhận diện qua trường `agent_type` trong payload — chỉ có ở lần ghi từ subagent). Phiên chính, agent ngoài danh sách hợp đồng và thư mục tạm không chặn. Hợp đồng khai `writes_to: []` = agent chỉ đọc, chặn mọi lần ghi. | 2 (chặn) | Có sẵn |

## Hook PostToolUse

| Hook | Matcher | Hành vi | Exit code | Trạng thái |
|------|---------|---------|-----------|------------|
| `lint-on-write` | `Write\|Edit` | File `(C)*.md` trong vault: chạy `lint_document.py` (chuẩn văn bản chung). Lỗi → trả nguyên văn cho model tự sửa, tối đa ba vòng. | 2 (ép sửa) | Có sẵn — `lint_on_write.py` |
| `lint-ea-artifact-on-write` | `Write\|Edit` | File trong `07 EA Artifacts/` (trừ artifact D): chạy thêm `gates/lint_ea_artifact.py` (mã hệ / bộ giải pháp khớp danh mục D). | 2 (ép sửa) | Có sẵn — `lint_on_write.py` |

Hai hook trên chung một script: `lint_on_write.py` chạy hai gate nối tiếp trong một lần gọi. Danh sách miễn lint: `00 Notes/` · `01 Journals/` · `04 Reviews/` · `99 Templates/` · `98 Ignore/` · ADR · file wayfinder (frontmatter `wayfinder:`) — theo phạm vi áp của chuẩn văn bản.

## Hook vòng đời phiên

| Hook | Sự kiện | Hành vi | Exit code | Trạng thái |
|------|---------|---------|-----------|------------|
| `check-session-end` | `Stop` | Chạy lại hai gate lint với MỌI file `(C)` đã đổi trong phiên. Còn lỗi máy → chặn kết phiên. | 2 (chặn) | Có sẵn |
| `check-reply` | `Stop` | Cho một model rẻ đọc lại câu trả lời cuối lượt (từ 600 ký tự) với vai người đọc lần đầu. Model đọc hai lượt cùng lúc; đoạn mà cả hai lượt cùng nêu là người đọc không nắm được ý chính → chặn, bắt viết lại đoạn đó; đoạn chỉ một lượt nêu và cờ nhẹ chỉ ghi sổ `~/.config/qnos/check-reply/log.jsonl`. Từ Giám đốc đã quen khai ở `known-terms.txt` cạnh sổ. `QNOS_CHECK_REPLY_MODE=count` thì chỉ đếm; `QNOS_CHECK_REPLY_VOTES=1` thì quyết từ một lượt. | 2 (chặn) | Có sẵn |
| `load-instincts` | `SessionStart` | Tiêm instinct sống có tin cậy ≥ 0.7 và KHÔNG có từ khóa kích hoạt từ kho vòng học (`~/.config/qnos/instincts/instinct-store.jsonl`) vào ngữ cảnh đầu phiên, tối đa 6, xoay vòng: bài lâu chưa được nạp đứng trước (sổ `session-injected.json` cùng thư mục kho), mở lại phiên cũ thì nạp lại đúng bộ cũ. Bài mang nhãn hiệu quả `no_effect`/`hurt` không nạp. Kho rỗng → im lặng. | 0 (tiêm ngữ cảnh) | Có sẵn |
| `load-instincts-for-prompt` | `UserPromptSubmit` | Đọc câu lệnh vừa gõ; tiêm tối đa 3 instinct có từ khóa kích hoạt nằm trong câu lệnh (cùng ngưỡng tin cậy, cùng luật loại nhãn), mỗi bài một lần trong một phiên (sổ đã nạp ở `~/.config/qnos/instincts/prompt-injected/<session>.json`, tự dọn sau 7 ngày). Không khớp → im lặng. | 0 (tiêm ngữ cảnh) | Có sẵn |
| `load-step-foundations` | `PostToolUse` (Bash) | Sau lệnh `skill_run_log.py start` hoặc `step`, tìm các bước kế tiếp trong SKILL.md của skill đang chạy; tiêm phép thử (lấy từ `06 Ontology/foundations.md`) của các khóa căn cứ được gọi tên ở những bước đó, ghi mỗi lần tiêm vào `traces/step-foundations.jsonl`. Bước kế không gọi tên khóa nào → im lặng. | 0 (tiêm ngữ cảnh) | Có sẵn |

## Ranh giới phạm vi chặn

Ba ranh giới để hook không chặn nhầm việc hợp lệ:

1. **Chặn sửa tay, không chặn sinh lại** — hook chỉ bắt tool Write/Edit của model. Script sinh file chạy qua Bash không thuộc phạm vi, nên file máy-sinh vẫn được sinh lại bình thường; thứ bị chặn là vá tay lên bản sinh.
2. **`99 Templates/` chỉ chặn sửa đè** — sửa template gốc là phá template; tạo template MỚI theo lệnh vẫn ghi được.
3. **`98 Ignore/` chỉ bảo vệ chiều đọc** — di chuyển file cũ vào thùng rác mềm là thao tác hợp lệ, không hook nào chặn chiều ghi.

## Tùy biến

Điều khiển lúc chạy bằng biến môi trường (chép quy ước ECC, đổi tiền tố):

- `QNOS_HOOK_PROFILE` — `minimal` | `standard` (mặc định) | `strict`
  - `minimal`: chỉ hook an toàn (`block-generated-file-edit`)
  - `standard`: thêm hai hook lint + tổng kiểm kết phiên
  - `strict`: thêm hook nhắc (`warn-no-read-zone`)
- `QNOS_DISABLED_HOOKS` — danh sách id hook muốn tắt, phân cách bằng dấu phẩy. Ví dụ: `QNOS_DISABLED_HOOKS=warn-no-read-zone,check-session-end`

Tắt hẳn một hook: xóa khỏi manifest rồi `make install` lại — đừng sửa `.claude/settings.json` trong vault.

## Viết hook mới

Hook là script Python thuần stdlib, nhận JSON qua stdin, nói chuyện bằng stderr + exit code. Khuôn tối thiểu (theo `lint_on_write.py`):

```python
import json, sys

def main() -> None:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)                      # đầu vào hỏng → fail open

    tool  = data.get("tool_name", "")
    fp    = (data.get("tool_input") or {}).get("file_path", "")

    # ... gọi gate trong gates/ hoặc llmops/, KHÔNG tự viết logic kiểm ở đây ...

    if loi:
        print("Lý do chặn, viết cho model đọc và tự sửa được", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)

if __name__ == "__main__":
    main()
```

**Exit code:**

- `0` — cho qua; chữ trên stderr (nếu có) hiện cho model như lời nhắc.
- `2` — PreToolUse: chặn tool chạy · PostToolUse: đưa lỗi về model, vòng tự sửa · Stop: chặn kết phiên.
- Khác — hook tự lỗi: ghi log, không chặn (fail open — hook hỏng không được cản việc).

**Ba nguyên tắc:**

1. Thân hook chỉ gọi gate có sẵn (`gates/` · `lint_document`) — hook là người gọi, gate là thân kiểm; gate là hàm thuần để bộ đề `evals/deterministic/` kiểm được.
2. Thông điệp chặn viết cho HAI độc giả: chặn đứng hành động (máy) và chỉ rõ bước sửa kế tiếp (model).
3. Fail open: hook gặp lỗi nội bộ thì exit 0 — thà lọt một lỗi format còn hơn khóa cứng cả phiên vì hook hỏng.

## Schema đầu vào

```
{
  "tool_name":  "Write" | "Edit" | "Read" | "Bash" | ...,
  "tool_input": { "file_path": ..., "command": ..., "old_string": ..., "new_string": ..., "content": ... },
  "tool_output": ...   // chỉ có ở PostToolUse
}
```

## Ghi chú

- Mọi lần hook chạy đều để vết trong transcript (`hook_success` / `hookEvent`) — bộ gom `llmops/turn_traces.py` đọc được, quyết định chặn hiện trên dashboard khám nghiệm theo lượt.
- Nghiệm thu mỗi hook = một ca kiểm trong `evals/deterministic/` + một ca chạy thật ghi trong ticket thiết kế.

## Liên quan

- Ticket thiết kế (nguồn quyết định): `QN OS/03 Projects/Harness vận hành vault/(C) Ticket — Áp quy ước everything-claude-code vào Đợt 2 harness.md`
- Kiến trúc thi công: `docs/architecture.md`
- Khuôn gốc: [everything-claude-code — hooks/README.md](https://github.com/affaan-m/ECC/blob/main/hooks/README.md)
