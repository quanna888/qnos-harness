"""Bộ vật hóa — cài hook của harness vào vault .claude/settings.json.

Materialized: nguồn hook ở qnos-harness; lệnh này SINH cấu hình hook vào vault,
MERGE (giữ nguyên permissions + hook khác), idempotent (chạy lại không nhân đôi).
Nhận diện hook của harness bằng đường dẫn script → gỡ bản cũ rồi thêm bản mới.

Chạy: make install   (python3 -m install.install)
Gỡ ra: make uninstall (python3 -m install.install --remove)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import VAULT_ROOT

REPO = Path(__file__).resolve().parents[1]
HOOK_SCRIPT = REPO / "install" / "hooks" / "lint_on_write.py"
HOOK_CMD = f'{sys.executable} "{HOOK_SCRIPT}"'
SETTINGS = VAULT_ROOT / ".claude" / "settings.json"
MARKER = "lint_on_write.py"  # nhận diện hook do harness cài


def _strip_ours(post: list) -> list:
    """Bỏ mọi mục PostToolUse do harness từng cài (nhận diện qua marker)."""
    return [h for h in post if MARKER not in json.dumps(h)]


def main() -> None:
    remove = "--remove" in sys.argv
    if not SETTINGS.exists():
        print(f"✗ không thấy {SETTINGS}")
        raise SystemExit(1)

    data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    hooks = data.setdefault("hooks", {})
    post = hooks.setdefault("PostToolUse", [])
    post[:] = _strip_ours(post)  # gỡ bản cũ trước (idempotent)

    if not remove:
        post.append({
            "matcher": "Write|Edit",
            "hooks": [{"type": "command", "command": HOOK_CMD, "timeout": 90}],
        })
    if not post:
        hooks.pop("PostToolUse", None)
    if not hooks:
        data.pop("hooks", None)

    SETTINGS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if remove:
        print(f"✓ đã gỡ hook lint_on_write khỏi {SETTINGS}")
    else:
        print(f"✓ đã cài hook lint_on_write (Write|Edit → lint máy) vào {SETTINGS}")
        print(f"  lệnh hook: {HOOK_CMD}")


if __name__ == "__main__":
    main()
