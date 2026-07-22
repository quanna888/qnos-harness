"""Bộ vật hóa — cài hook + agent + skill + rules của harness vào vault theo manifest.

Materialized: nguồn ở qnos-harness; lệnh này SINH bản vào vault, KHÔNG sửa trong vault.
  - hook  → merge vào QN OS/.claude/settings.json (giữ permissions + hook khác, idempotent)
  - file  → chép theo manifests/files.json; mục stamp=true được đóng dấu generated_from
            vào frontmatter (hook chan-sua-de-file-goc chặn sửa tay bản trong vault)
  - trạng thái cài → QN OS/.claude/qnos-harness.install-state.json (lệnh gỡ đối chiếu)
Chỉ đụng đúng mục của harness, không động ea-reviewer / skill khác / hook khác của vault.

Manifest sống ở manifests/hooks.json + manifests/files.json — sửa danh mục thì sửa JSON,
không hard-code lại vào file này. Chạy: make install · gỡ: make uninstall.
Danh sách hook + quyền + phạm vi: hooks/README.md (bản gốc quyết định là ticket
thiết kế trong vault, thư mục Harness vận hành vault).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import VAULT_ROOT

REPO = Path(__file__).resolve().parents[1]
HOOKS_DIR = REPO / "hooks"
MANIFESTS = REPO / "manifests"
# Điểm vào phiên chuẩn của vault = QN OS (Obsidian/Claudian và phiên terminal đều mở tại
# đây; .claude ở gốc AI Brain đã giải thể). Claude Code chỉ đọc project settings của cwd.
SETTINGS_TARGETS = [
    VAULT_ROOT / "QN OS" / ".claude" / "settings.json",
]
STATE = VAULT_ROOT / "QN OS" / ".claude" / "qnos-harness.install-state.json"


def _load_hook_manifest() -> list[tuple[str, str, str, str, int]]:
    data = json.loads((MANIFESTS / "hooks.json").read_text(encoding="utf-8"))
    return [(h["id"], h["event"], h["matcher"], h["script"], h["timeout"])
            for h in data["hooks"]]


def _load_files_manifest() -> list[tuple[Path, Path, bool]]:
    data = json.loads((MANIFESTS / "files.json").read_text(encoding="utf-8"))
    return [(REPO / f["src"], VAULT_ROOT / f["dst"], bool(f.get("stamp")))
            for f in data["files"]]


HOOK_MANIFEST = _load_hook_manifest()
_FILES_STAMPED = _load_files_manifest()
# Tương thích bộ đề: FILES = (nguồn, đích) không kèm cờ stamp
FILES = [(src, dst) for src, dst, _ in _FILES_STAMPED]


def _stamp_generated_from(text: str, src: Path) -> str:
    """Đóng dấu generated_from vào frontmatter bản vật hóa (thêm trường nếu chưa có)."""
    marker = f"generated_from: qnos-harness/{src.relative_to(REPO)}"
    if text.startswith("---\n"):
        head, _, tail = text[4:].partition("\n---")
        if "generated_from:" in head:
            head = re.sub(r"generated_from:.*", marker, head, count=1)
        else:
            head = f"{marker}\n{head}"
        return f"---\n{head}\n---{tail}"
    return f"---\n{marker}\n---\n\n{text}"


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
    skills_root = VAULT_ROOT / "QN OS" / ".claude" / "skills"
    for src, dst, stamp in _FILES_STAMPED:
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
        text = src.read_text(encoding="utf-8")
        if stamp:
            text = _stamp_generated_from(text, src)
        dst.write_text(text, encoding="utf-8")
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
