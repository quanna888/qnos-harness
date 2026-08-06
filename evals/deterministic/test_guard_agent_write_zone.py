"""Bộ đề cho hook guard-agent-write-zone — hàng rào vùng ghi của agent (hạng mục 1
ticket Nhịp bảo trì đêm): agent có hợp đồng chỉ được Write/Edit trong vùng đã
khai `writes_to:`; phiên chính và agent ngoài danh sách hợp đồng không bị chặn;
thư mục tạm luôn ghi được. Bằng chứng nền: payload PreToolUse của lần ghi từ
subagent mang trường `agent_type` (probe hooktest), phiên chính không mang."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hooks.guard_agent_write_zone import boc_writes_to, phan_quyet
from llmops.config import VAULT_ROOT

REPO = Path(__file__).resolve().parents[2]
GOC = str(VAULT_ROOT)

KHAI = {
    "ea-writer": ["QN OS/07 EA Artifacts/"],
    "ea-reviewer": [],
    "chua-khai": None,
}


# ------------------------------------------------------------- bóc frontmatter

def test_boc_writes_to_co_khai():
    text = "---\nname: tho\nwrites_to:\n  - \"QN OS/07 EA Artifacts/\"\n  - \"QN OS/00 Notes/\"\ntools: Read\n---\nthân"
    assert boc_writes_to(text) == ["QN OS/07 EA Artifacts/", "QN OS/00 Notes/"]


def test_boc_writes_to_danh_sach_rong():
    text = "---\nname: tho\nwrites_to: []\ntools: Read\n---\nthân"
    assert boc_writes_to(text) == []


def test_boc_writes_to_khong_khai():
    text = "---\nname: tho\ntools: Read\n---\nthân"
    assert boc_writes_to(text) is None


# ------------------------------------------------------------------ phán quyết

def test_phien_chinh_khong_agent_type_cho_qua():
    verdict, _ = phan_quyet(None, f"{GOC}/QN OS/GOALS.md", KHAI)
    assert verdict == "qua"


def test_agent_ngoai_danh_sach_hop_dong_cho_qua():
    verdict, _ = phan_quyet("general-purpose", f"{GOC}/QN OS/GOALS.md", KHAI)
    assert verdict == "qua"


def test_contract_chua_khai_writes_to_cho_qua():
    verdict, _ = phan_quyet("chua-khai", f"{GOC}/QN OS/GOALS.md", KHAI)
    assert verdict == "qua"


def test_agent_ghi_trong_vung_khai_cho_qua():
    verdict, _ = phan_quyet(
        "ea-writer", f"{GOC}/QN OS/07 EA Artifacts/(C) D — Applications Map.md", KHAI)
    assert verdict == "qua"


def test_agent_ghi_ngoai_vung_khai_bi_chan():
    verdict, ly_do = phan_quyet(
        "ea-writer", f"{GOC}/QN OS/02 Chess Moves (Long-Term Planning)/(C) x.md", KHAI)
    assert verdict == "blocked"
    assert "ea-writer" in ly_do and "writes_to" in ly_do


def test_agent_chi_doc_ghi_dau_cung_bi_chan():
    verdict, _ = phan_quyet("ea-reviewer", f"{GOC}/QN OS/00 Notes/x.md", KHAI)
    assert verdict == "blocked"


def test_thu_muc_tam_luon_cho_qua():
    for tmp in ("/tmp/a.txt", "/private/tmp/b/c.md", "/var/folders/x/y.json"):
        verdict, _ = phan_quyet("ea-reviewer", tmp, KHAI)
        assert verdict == "qua", tmp


def test_duong_dan_lach_bang_dau_cham_van_bi_chan():
    verdict, _ = phan_quyet(
        "ea-writer", f"{GOC}/QN OS/07 EA Artifacts/../02 Chess Moves (Long-Term Planning)/x.md", KHAI)
    assert verdict == "blocked"


# ------------------------------------------- hàng rào cấu trúc trên hợp đồng thật

def test_moi_hop_dong_co_tool_ghi_phai_khai_writes_to():
    """Agent nào frontmatter tools có Write/Edit thì bắt buộc khai writes_to."""
    import re
    for f in sorted((REPO / "agents").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
        fm = m.group(1) if m else ""
        if "name:" not in fm:
            continue  # file tri thức đi kèm, không phải hợp đồng agent
        tools = next((l for l in fm.splitlines() if l.startswith("tools:")), "")
        if "Write" in tools or "Edit" in tools:
            assert boc_writes_to(text) is not None, \
                f"{f.name}: có tool ghi mà chưa khai writes_to"
