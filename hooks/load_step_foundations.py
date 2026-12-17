"""Hook PostToolUse (Bash) — nạp phép thử căn cứ cho bước kế tiếp của skill dạng đồ thị.

Skill dạng đồ thị AIP ghi vết từng bước bằng `skill_run_log.py start|step`. Ngay sau
lệnh đó, hook này tìm các bước kế tiếp trong SKILL.md, lấy phép thử của các khóa căn
cứ được gọi tên ở những bước ấy từ `06 Ontology/foundations.md`, rồi đưa vào ngữ cảnh
của model qua additionalContext. Mỗi lần nạp ghi một dòng vào traces/step-foundations.jsonl
để đo về sau: phép thử đã nạp có được áp thật trong sản phẩm hay không.

Lệnh không phải skill_run_log, skill không có bước gọi tên khóa, thiếu kho, hook tự lỗi
→ thoát 0 không in gì (fail open, không cản việc).
Đây là bản MÁY-SINH: sửa ở qnos-harness rồi chạy `make install` lại, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

HOOK_ID = "load-step-foundations"
TRACES = REPO / "traces"
# cùng đường mặc định với skills/*/scripts/skill_run_log.py (ghi tuyệt đối vào repo harness)
HARNESS_TRACES = Path.home() / "Projects" / "qnos-harness" / "traces"


def _runs_file() -> Path:
    env = os.environ.get("QNOS_SKILL_RUNS")
    return Path(env).expanduser() if env else HARNESS_TRACES / "skill-runs.jsonl"


def _log(skill: str, done: str, delivered: list[tuple[str, str]], session: str | None) -> None:
    TRACES.mkdir(exist_ok=True)
    with (TRACES / "step-foundations.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": datetime.now().astimezone().isoformat(timespec="seconds"),
                             "session": session, "skill": skill, "after": done,
                             "delivered": [{"step": s, "key": k} for s, k in delivered]},
                            ensure_ascii=False) + "\n")


def main() -> None:
    from hooks import hook_switch
    from llmops import step_foundations as S
    from llmops.config import VAULT_QN_OS

    if not hook_switch.enabled(HOOK_ID):
        sys.exit(0)
    data = hook_switch.read_stdin()
    parsed = S.parse_log_command((data.get("tool_input") or {}).get("command", ""))
    if not parsed:
        sys.exit(0)
    kind, a, b = parsed
    skill = a if kind == "start" else S.skill_of_run(a, _runs_file())
    skill_md = REPO / "skills" / (skill or "") / "SKILL.md"
    kho = VAULT_QN_OS / "06 Ontology" / "foundations.md"
    if not skill or not skill_md.exists() or not kho.exists():
        sys.exit(0)
    text = skill_md.read_text(encoding="utf-8")
    done = S.first_step(S.parse_steps(text)) if kind == "start" else b
    if not done:
        sys.exit(0)
    msg, delivered = S.render_for_done(skill, text, done, S.kho_tests(kho.read_text(encoding="utf-8")))
    if not msg:
        sys.exit(0)
    _log(skill, done, delivered, data.get("session_id"))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": msg}}, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
