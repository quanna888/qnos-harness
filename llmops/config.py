"""Đường dẫn và hằng số dùng chung cho toàn bộ llmops.

Mọi module khác import từ đây — không hardcode đường dẫn rải rác.
"""

from __future__ import annotations

import re
from pathlib import Path

HOME = Path.home()

# Vault QN OS — nơi harness phục vụ
VAULT_ROOT = HOME / "Projects" / "AI Brain"
VAULT_QN_OS = VAULT_ROOT / "QN OS"
LINTER = Path(__file__).resolve().parents[1] / "gates" / "lint_document.py"
# Artifact D = nguồn sự thật danh mục hệ thống + Bộ giải pháp (cho lint_ea_artifact)
EA_D_PATH = VAULT_ROOT / "QN OS" / "07 EA Artifacts" / "(C) D — Applications Map.md"
EA_DIR_SEGMENT = "/07 EA Artifacts/"


def _project_slug(p: Path) -> str:
    """Tên thư mục transcript của Claude Code = đường dẫn project với mọi ký tự
    không phải chữ-số đổi thành '-'. Suy từ đường dẫn thật chứ không viết cứng
    tên máy: mỗi người cài một chỗ khác nhau, và repo không mang username."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(p))


# Bản ghi phiên Claude Code (transcript JSONL) — nguồn vết chính
TRANSCRIPT_DIRS = [
    HOME / ".claude" / "projects" / _project_slug(VAULT_ROOT),
    HOME / ".claude" / "projects" / _project_slug(VAULT_QN_OS),
]

# Dữ liệu riêng của người dùng — sống NGOÀI repo, cùng chỗ với secret (~/.config/qnos):
# kho instinct là vết học từ phiên thật, không phải mã nguồn nên không vào git.
CONFIG_HOME = HOME / ".config" / "qnos"
INSTINCT_STORE = CONFIG_HOME / "instincts" / "instinct-store.jsonl"

REPO_ROOT = Path(__file__).resolve().parent.parent
# Hợp đồng agent (frontmatter tools/model) — nguồn cho máy chấm hợp đồng 7 mục
AGENTS_DIR = REPO_ROOT / "agents"
TRACES_DIR = REPO_ROOT / "traces"
TRACE_FILE = TRACES_DIR / "turn-traces.jsonl"
# Sổ từ vựng đã có nhà trong vault (ca đêm dựng, máy soát văn đọc)
GLOSSARY_FILE = TRACES_DIR / "prose-glossary.json"
DASHBOARD_DIR = REPO_ROOT / "dashboard"
DASHBOARD_FILE = DASHBOARD_DIR / "index.html"

DEFAULT_DAYS = 7

# Thư mục miễn lint theo luật viết nội dung (ghi chép theo thời gian + ADR + template gốc)
EXEMPT_SEGMENTS = [
    "/00 Notes/",
    "/01 Journals/",
    "/04 Reviews/",
    "/98 Ignore/",
    "/99 Templates/",
    "/ADR/",
]

# Dấu hiệu chạm vùng cấm (so khớp chữ thường)
SENSITIVE_MARKERS = ["98 ignore", "credentials.json"]

# Luật tra-trước-viết KHÔNG khai ở đây — luật sống trong CLAUDE.md của vault
# (khối tra-truoc-viet), máy chấm bóc từ vết lượt qua llmops/rule_matcher.py.

# Tool ghi file / đọc-tra trong transcript
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob", "Bash"}

# Lệnh CLI có sẵn của Claude Code — không phải skill của vault, lọc khỏi ô Procedural
SKIP_CMDS = {"compact", "model", "clear", "help", "status", "context",
             "resume", "rewind", "cost", "doctor", "init", "config"}

# Số phiên tối đa hiện trong bộ chọn của dashboard
MAX_PICKER = 20
