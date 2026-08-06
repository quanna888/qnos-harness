"""Bộ đề máy cho đội thợ + skill — soát khuôn hợp đồng 7 mục, frontmatter,
phần khai cho máy của skill, và manifest cài đủ nguồn."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import hop_dong

REPO = Path(__file__).resolve().parents[2]


def _frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    assert m, "thiếu frontmatter"
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "-")):
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip().strip("'\"")
    return fm


THO_7_MUC = {"ea-writer", "researcher", "strategy-talk-writer", "report-writer"}


def test_moi_agent_du_hop_dong_7_muc_va_frontmatter():
    files = [f for f in sorted((REPO / "agents").glob("*.md"))
             if f.stem in THO_7_MUC]  # rubric + agent ngoài đội thợ có khuôn riêng
    assert {f.stem for f in files} == THO_7_MUC
    for f in files:
        text = f.read_text(encoding="utf-8")
        fm = _frontmatter(text)
        assert fm.get("name") == f.stem, f"{f.name}: name lệch tên file"
        assert fm.get("description") and fm.get("tools"), f"{f.name}: thiếu description/tools"
        for muc in range(1, 8):
            assert re.search(rf"^## {muc}\. ", text, re.MULTILINE), \
                f"{f.name}: thiếu mục hợp đồng số {muc}"


def test_whitelists_nhan_du_doi_tho():
    wl = hop_dong.whitelists()
    assert "Edit" in wl["strategy-talk-writer"] and "Bash" in wl["report-writer"]
    assert "Write" not in wl["researcher"] and "Edit" not in wl["researcher"]


def test_skill_khai_du_phan_cho_may():
    can = {"write-strategy-talk": "co", "write-ops-report": "khong"}
    for ten, vong in can.items():
        text = (REPO / "skills" / ten / "SKILL.md").read_text(encoding="utf-8")
        fm = _frontmatter(text)
        assert fm.get("name") == ten and fm.get("description")
        assert fm.get("vong_nghien_cuu") == vong, f"{ten}: khai vòng nghiên cứu sai"
        assert fm.get("agent_thi_cong"), f"{ten}: thiếu agent thi công"
        assert "nap_bat_buoc" in text and "gates" in text


def test_skill_khai_agent_thi_cong_co_that():
    ten_agent = {f.stem for f in (REPO / "agents").glob("*.md")}
    for skill_dir in (REPO / "skills").iterdir():
        f = skill_dir / "SKILL.md"
        if not f.exists():
            continue
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        for truong in ("agent_thi_cong", "agent_nghien_cuu"):
            if fm.get(truong):
                assert fm[truong] in ten_agent, \
                    f"{skill_dir.name}: {truong}={fm[truong]} không có trong agents/"


def test_manifest_cai_du_nguon_ton_tai():
    from install.install import FILES
    for src, dst in FILES:
        assert src.exists(), f"manifest trỏ nguồn không tồn tại: {src}"
        assert "/QN OS/.claude/" in str(dst) \
            or dst.name in {"CLAUDE.md", "(C) Chuẩn văn bản.md"}
    ten_dich = {dst.name for _, dst in FILES} | {dst.parent.name for _, dst in FILES}
    for can in ("researcher.md", "strategy-talk-writer.md", "report-writer.md",
                "write-strategy-talk", "write-ops-report"):
        assert can in ten_dich, f"manifest thiếu {can}"
