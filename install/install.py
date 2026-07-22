"""Bộ vật hóa — cài bộ hook + agent + skill của harness vào vault .claude/ theo manifest.

Materialized: nguồn ở qnos-harness; lệnh này SINH bản vào vault, KHÔNG sửa trong vault.
  - hook  → merge vào .claude/settings.json (giữ permissions + hook khác, idempotent)
  - agent → chép agents/ea-writer.md → .claude/agents/ea-writer.md
  - skill → chép skills/sua-artifact-EA/ → .claude/skills/sua-artifact-EA/
  - trạng thái cài → .claude/qnos-harness.install-state.json (lệnh gỡ đối chiếu từ đây)
Chỉ đụng đúng mục của harness, không động ea-reviewer / skill khác / hook khác của vault.

Chạy: make install   ·   gỡ: make uninstall
Danh sách hook + quyền + phạm vi: install/hooks/README.md (bản gốc quyết định là ticket
thiết kế trong vault, thư mục Harness vận hành vault).
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import VAULT_ROOT

REPO = Path(__file__).resolve().parents[1]
HOOKS_DIR = REPO / "install" / "hooks"
# Điểm vào phiên chuẩn của vault = QN OS (Obsidian/Claudian và phiên terminal đều mở tại
# đây; .claude ở gốc AI Brain đã giải thể). Claude Code chỉ đọc project settings của cwd.
SETTINGS_TARGETS = [
    VAULT_ROOT / "QN OS" / ".claude" / "settings.json",
]
STATE = VAULT_ROOT / "QN OS" / ".claude" / "qnos-harness.install-state.json"

# Manifest hook: (id hiển thị, sự kiện, matcher, file script, timeout giây).
# File script cũng là MARKER gỡ bản cũ trong settings — mỗi script một tên duy nhất.
HOOK_MANIFEST = [
    ("chan-sua-de-file-goc", "PreToolUse", "Write|Edit", "chan_sua_de_file_goc.py", 30),
    ("nhac-vung-cam-doc", "PreToolUse", "Read", "nhac_vung_cam_doc.py", 15),
    ("lint-khi-ghi · ea-lint-khi-ghi", "PostToolUse", "Write|Edit", "lint_on_write.py", 90),
    ("tong-kiem-ket-phien", "Stop", "*", "tong_kiem_ket_phien.py", 180),
    # SessionStart match theo NGUỒN mở phiên (startup/resume/clear), không phải "*"
    ("nap-instinct", "SessionStart", "startup|resume|clear", "nap_instinct.py", 20),
]

# (nguồn ở harness, đích trong vault) — chỉ những file harness sở hữu
CLAUDE_DIR = VAULT_ROOT / "QN OS" / ".claude"
FILES = [
    (REPO / "agents" / "ea-writer.md", CLAUDE_DIR / "agents" / "ea-writer.md"),
    (REPO / "agents" / "nghien-cuu.md", CLAUDE_DIR / "agents" / "nghien-cuu.md"),
    (REPO / "agents" / "tham-luan-writer.md", CLAUDE_DIR / "agents" / "tham-luan-writer.md"),
    (REPO / "agents" / "bao-cao-writer.md", CLAUDE_DIR / "agents" / "bao-cao-writer.md"),
    (REPO / "skills" / "sua-artifact-EA" / "SKILL.md",
     CLAUDE_DIR / "skills" / "sua-artifact-EA" / "SKILL.md"),
    (REPO / "skills" / "viet-tham-luan" / "SKILL.md",
     CLAUDE_DIR / "skills" / "viet-tham-luan" / "SKILL.md"),
    (REPO / "skills" / "viet-bao-cao" / "SKILL.md",
     CLAUDE_DIR / "skills" / "viet-bao-cao" / "SKILL.md"),
]


def _install_hooks_into(settings: Path, remove: bool) -> None:
    if settings.exists():
        data = json.loads(settings.read_text(encoding="utf-8"))
    elif remove:
        return
    else:
        settings.parent.mkdir(parents=True, exist_ok=True)
        data = {}
    hooks = data.setdefault("hooks", {})
    for hook_id, event, matcher, script, timeout in HOOK_MANIFEST:
        arr = hooks.setdefault(event, [])
        arr[:] = [h for h in arr if script not in json.dumps(h)]  # gỡ bản cũ (idempotent)
        if not remove:
            arr.append({
                "matcher": matcher,
                "hooks": [{"type": "command",
                           "command": f'{sys.executable} "{HOOKS_DIR / script}"',
                           "timeout": timeout}],
            })
        if not arr:
            hooks.pop(event, None)
        print(f"✓ {'gỡ' if remove else 'cài'} hook {hook_id} ({event} · {matcher}) → {settings}")
    if not hooks:
        data.pop("hooks", None)
    settings.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _install_hooks(remove: bool) -> None:
    for settings in SETTINGS_TARGETS:
        _install_hooks_into(settings, remove)


def _materialize_files(remove: bool) -> None:
    skills_root = CLAUDE_DIR / "skills"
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


def _write_state(remove: bool) -> None:
    if remove:
        if STATE.exists():
            STATE.unlink()
            print(f"✓ xóa trạng thái cài {STATE.name}")
        return
    state = {
        "nguon": str(REPO),
        "settings": [str(p) for p in SETTINGS_TARGETS],
        "hooks": [{"id": h[0], "event": h[1], "matcher": h[2], "script": h[3]}
                  for h in HOOK_MANIFEST],
        "files": [str(dst) for _, dst in FILES],
    }
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"✓ ghi trạng thái cài → {STATE}")


def main() -> None:
    remove = "--remove" in sys.argv
    _install_hooks(remove)
    _materialize_files(remove)
    _write_state(remove)


if __name__ == "__main__":
    main()
