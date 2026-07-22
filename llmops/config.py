"""Đường dẫn và hằng số dùng chung cho toàn bộ llmops.

Mọi module khác import từ đây — không hardcode đường dẫn rải rác.
"""

from __future__ import annotations

from pathlib import Path

HOME = Path.home()

# Vault QN OS — nơi harness phục vụ
VAULT_ROOT = HOME / "Projects" / "AI Brain"
VAULT_QN_OS = VAULT_ROOT / "QN OS"
LINTER = VAULT_ROOT / "QN OS" / "05 Skills" / "lint-van-ban" / "lint_van_ban.py"
# Artifact D = nguồn sự thật danh mục hệ thống + Bộ giải pháp (cho ea_lint)
EA_D_PATH = VAULT_ROOT / "QN OS" / "07 EA Artifacts" / "(C) D — Applications Map.md"
EA_DIR_SEGMENT = "/07 EA Artifacts/"

# Bản ghi phiên Claude Code (transcript JSONL) — nguồn vết chính
TRANSCRIPT_DIRS = [
    HOME / ".claude" / "projects" / "-Users-nguyenquan-Projects-AI-Brain",
    HOME / ".claude" / "projects" / "-Users-nguyenquan-Projects-AI-Brain-QN-OS",
]

REPO_ROOT = Path(__file__).resolve().parent.parent
# Hợp đồng agent (frontmatter tools/model) — nguồn cho máy chấm hợp đồng 7 mục
AGENTS_DIR = REPO_ROOT / "agents"
TRACES_DIR = REPO_ROOT / "traces"
TRACE_FILE = TRACES_DIR / "luot-viec.jsonl"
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
# (khối tra-truoc-viet), máy chấm bóc từ vết lượt qua llmops/luat.py.

# Tool ghi file / đọc-tra trong transcript
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob", "Bash"}

# Lệnh CLI có sẵn của Claude Code — không phải skill của vault, lọc khỏi ô Procedural
SKIP_CMDS = {"compact", "model", "clear", "help", "status", "context",
             "resume", "rewind", "cost", "doctor", "init", "config"}

# Số phiên tối đa hiện trong bộ chọn của dashboard
MAX_PICKER = 20
