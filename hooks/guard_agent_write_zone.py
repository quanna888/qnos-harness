"""Hook PreToolUse (Write|Edit) — hàng rào vùng ghi của agent: agent có hợp đồng
trong `agents/` chỉ được ghi vào vùng đã khai `writes_to:` trong frontmatter.

Cơ sở nhận diện (probe hooktest, ghi ở evals/deterministic/test_guard_agent_write_zone.py):
payload PreToolUse của lần ghi TỪ SUBAGENT mang trường `agent_type`; lần ghi của
phiên chính không mang trường này. Phạm vi chặn theo ticket Nhịp bảo trì đêm:

  1. Phiên chính (Giám đốc ra lệnh trực tiếp) — KHÔNG chặn.
  2. Agent ngoài danh sách hợp đồng (general-purpose, Explore…) — KHÔNG chặn.
  3. Agent có hợp đồng nhưng chưa khai writes_to — cho qua (chưa áp).
  4. Agent có hợp đồng đã khai writes_to — chỉ ghi được trong vùng khai;
     thư mục tạm (/tmp, /private/tmp, /var/folders) luôn được ghi.

Chặn = exit 2: tool không chạy, lý do trả về agent để nó dừng đúng chỗ. Ngoại lệ
hợp lệ: Giám đốc chỉ định trực tiếp trong chat → chạy lại với
QNOS_DISABLED_HOOKS=guard-agent-write-zone, hoặc nới writes_to qua make release.
Đây là bản MÁY-SINH cấu hình: sửa ở qnos-harness rồi `make install`, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooks import hook_switch
from llmops.config import VAULT_ROOT

HOOK_ID = "guard-agent-write-zone"
REPO_ROOT = Path(__file__).resolve().parents[1]
AI_BRAIN_ROOT = VAULT_ROOT
THU_MUC_TAM = ("/tmp/", "/private/tmp/", "/var/folders/", "/private/var/folders/")


def boc_writes_to(text: str) -> list[str] | None:
    """Bóc danh sách writes_to từ frontmatter hợp đồng agent.
    Trả None nếu không khai; [] nếu khai danh sách rỗng (agent chỉ đọc).
    Hàm thuần trên chuỗi — bộ đề máy kiểm được."""
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return None
    fm = m.group(1)
    if re.search(r"^writes_to:\s*\[\s*\]\s*$", fm, re.MULTILINE):
        return []
    block = re.search(r"^writes_to:\s*\n((?:[ \t]+-[^\n]*\n?)+)", fm, re.MULTILINE)
    if not block:
        return None
    ra = []
    for line in block.group(1).splitlines():
        gia_tri = line.strip().lstrip("-").strip().strip("\"'")
        if gia_tri:
            ra.append(gia_tri)
    return ra


def load_declaration_from_contract() -> dict[str, list[str] | None]:
    """Đọc mọi hợp đồng trong agents/ → map tên agent → writes_to."""
    declared: dict[str, list[str] | None] = {}
    for f in (REPO_ROOT / "agents").glob("*.md"):
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        m = re.search(r"^name:\s*(\S+)\s*$", text[:2000], re.MULTILINE)
        if not m:
            continue  # file tri thức đi kèm, không phải hợp đồng
        declared[m.group(1)] = boc_writes_to(text)
    return declared


def phan_quyet(agent_type: str | None, file_path: str,
               declared: dict[str, list[str] | None]) -> tuple[str, str]:
    """Phán quyết một lần ghi: ("qua"|"blocked", lý do). Hàm thuần — bộ đề kiểm được."""
    if not agent_type:
        return "qua", "phiên chính"
    if agent_type not in declared:
        return "qua", f"agent «{agent_type}» ngoài danh sách hợp đồng"
    zone = declared[agent_type]
    if zone is None:
        return "qua", f"hợp đồng «{agent_type}» chưa khai writes_to"
    fpath = str(Path(file_path).resolve())
    if any(fpath.startswith(t) for t in THU_MUC_TAM):
        return "qua", "thư mục tạm"
    for entry in zone:
        if fpath.startswith(str((AI_BRAIN_ROOT / entry).resolve()) + "/") or \
           fpath == str((AI_BRAIN_ROOT / entry).resolve()):
            return "qua", f"trong vùng khai «{entry}»"
    return "blocked", (f"agent «{agent_type}» ghi ngoài vùng khai writes_to "
                    f"({', '.join(zone) if zone else 'danh sách rỗng — agent chỉ đọc'})")


def main() -> None:
    if not hook_switch.enabled(HOOK_ID):
        sys.exit(0)

    d = hook_switch.read_stdin()
    fp = (d.get("tool_input") or {}).get("file_path", "")
    if not fp:
        sys.exit(0)

    verdict, ly_do = phan_quyet(d.get("agent_type"), fp, load_declaration_from_contract())
    name = Path(fp).name
    if verdict == "blocked":
        print(f"Hàng rào vùng ghi chặn: «{name}» — {ly_do}. "
              "Dừng và báo lại phiên chính. Ngoại lệ hợp lệ duy nhất: Giám đốc "
              "chỉ định trực tiếp trong chat → chạy lại với "
              "QNOS_DISABLED_HOOKS=guard-agent-write-zone, hoặc nới writes_to trong "
              "hợp đồng agent ở repo qnos-harness rồi make release.",
              file=sys.stderr)
        sys.exit(2)

    print(f"[qnos-harness] {HOOK_ID}: đã kiểm «{name}» — cho qua ({ly_do})")
    sys.exit(0)


if __name__ == "__main__":
    main()
