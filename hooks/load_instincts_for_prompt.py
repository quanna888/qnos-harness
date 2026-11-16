"""Hook UserPromptSubmit — nạp bài học có từ khóa kích hoạt khớp câu lệnh vừa gõ.

Cửa nạp thứ hai của vòng học (cửa đầu phiên là `load_instincts.py`). Claude Code
đưa stdout của hook UserPromptSubmit vào ngữ cảnh của chính lượt đó, nên bài học
hiện ra đúng lúc Giám đốc gõ việc liên quan, thay vì chiếm chỗ từ đầu phiên cho
mọi việc. Chính sách chọn bài nằm ở `llmops.learning_loop.pick_for_prompt`.

Mỗi bài nạp một lần trong một phiên: danh sách id đã nạp ghi ở
`~/.config/qnos/instincts/prompt-injected/<session_id>.json`; file quá bảy ngày
được dọn mỗi lần hook chạy. Không có câu lệnh, kho rỗng, hay không bài nào khớp
thì hook im lặng, không tốn một dòng ngữ cảnh.

Đây là bản gốc; cài vào vault qua `make release`, KHÔNG sửa bản trong vault.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooks import hook_switch
from llmops import learning_loop

HOOK_ID = "load-instincts-for-prompt"
STATE_DIR = learning_loop.STORE_FILE.parent / "prompt-injected"
STATE_TTL_SECONDS = 7 * 24 * 3600


def state_path(session_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", session_id or "no-session")[:80]
    return STATE_DIR / f"{safe}.json"


def read_injected(path: Path) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [str(x) for x in data] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def write_injected(path: Path, ids: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ids), encoding="utf-8")


def prune_old_state(now: float | None = None) -> None:
    """Dọn file phiên cũ — mỗi phiên một file nhỏ, không dọn thì mọc mãi."""
    if not STATE_DIR.exists():
        return
    now = now or time.time()
    for p in STATE_DIR.glob("*.json"):
        try:
            if now - p.stat().st_mtime > STATE_TTL_SECONDS:
                p.unlink()
        except OSError:
            pass


def main() -> None:
    if not hook_switch.enabled(HOOK_ID):
        sys.exit(0)
    payload = hook_switch.read_stdin()
    prompt = str(payload.get("prompt") or "")
    if not prompt.strip():
        sys.exit(0)
    state = state_path(str(payload.get("session_id") or ""))
    done = read_injected(state)
    picked = learning_loop.pick_for_prompt(learning_loop.read_store(), prompt, exclude=set(done))
    if not picked:
        sys.exit(0)
    print(f"[qnos-harness] load-instincts-for-prompt: {len(picked)} bài học khớp từ khóa "
          "trong câu lệnh (các phiên trước đúc lại — áp vào lượt này):")
    for i in picked:
        print(f"- {i['content']} (khớp «{' · '.join(i['matched_cue'])}» · "
              f"nguồn: {i['source']} · tin cậy {i['confidence']:.2f})")
    write_injected(state, done + [i["id"] for i in picked])
    prune_old_state()
    sys.exit(0)


if __name__ == "__main__":
    main()
