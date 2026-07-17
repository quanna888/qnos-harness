"""Bộ vật hóa — cài hook + agent + skill của harness vào vault .claude/.

Materialized: nguồn ở qnos-harness; lệnh này SINH bản vào vault, KHÔNG sửa trong vault.
  - hook  → merge vào .claude/settings.json (giữ permissions + hook khác, idempotent)
  - agent → chép agents/ea-writer.md → .claude/agents/ea-writer.md
  - skill → chép skills/sua-artifact-EA/ → .claude/skills/sua-artifact-EA/
Chỉ đụng đúng file của harness, không động ea-reviewer / skill khác của vault.

Chạy: make install   ·   gỡ: make uninstall
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import VAULT_ROOT

REPO = Path(__file__).resolve().parents[1]
HOOK_SCRIPT = REPO / "install" / "hooks" / "lint_on_write.py"
HOOK_CMD = f'{sys.executable} "{HOOK_SCRIPT}"'
SETTINGS = VAULT_ROOT / ".claude" / "settings.json"
MARKER = "lint_on_write.py"

# (nguồn ở harness, đích trong vault) — chỉ những file harness sở hữu
FILES = [
    (REPO / "agents" / "ea-writer.md", VAULT_ROOT / ".claude" / "agents" / "ea-writer.md"),
    (REPO / "skills" / "sua-artifact-EA" / "SKILL.md",
     VAULT_ROOT / ".claude" / "skills" / "sua-artifact-EA" / "SKILL.md"),
]


def _install_hook(remove: bool) -> None:
    if not SETTINGS.exists():
        print(f"✗ không thấy {SETTINGS}")
        raise SystemExit(1)
    data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    hooks = data.setdefault("hooks", {})
    post = hooks.setdefault("PostToolUse", [])
    post[:] = [h for h in post if MARKER not in json.dumps(h)]  # gỡ bản cũ (idempotent)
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
    print(("✓ gỡ hook lint" if remove else "✓ cài hook lint (Write|Edit → lint máy)") + f" · {SETTINGS}")


def _materialize_files(remove: bool) -> None:
    skills_root = VAULT_ROOT / ".claude" / "skills"
    for src, dst in FILES:
        if remove:
            if dst.exists():
                dst.unlink()
                print(f"✓ gỡ {dst}")
            # dọn thư mục skill rỗng do harness tạo (chỉ khi nằm dưới .claude/skills và đã trống)
            if skills_root in dst.parents and dst.parent != skills_root and dst.parent.exists() \
                    and not any(dst.parent.iterdir()):
                dst.parent.rmdir()
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"✓ vật hóa {dst.name} → {dst}")


def main() -> None:
    remove = "--remove" in sys.argv
    _install_hook(remove)
    _materialize_files(remove)


if __name__ == "__main__":
    main()
