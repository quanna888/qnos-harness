"""Bộ đề máy cho đội thợ + skill — soát khuôn hợp đồng 7 mục, frontmatter,
phần khai cho máy của skill, và manifest cài đủ nguồn."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import contract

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
    wl = contract.whitelists()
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


# --- Luật đặt tên (chuẩn Agent Skills + luật vault) ---

TEN_HOP_LE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
TU_KHOA_CAM = ("claude", "anthropic")


def test_ten_skill_dung_chuan():
    """Tên thư mục skill và trường name: chữ thường + gạch ngang, ≤64 ký tự,
    không chứa từ khóa dành riêng, và name phải trùng tên thư mục
    (nguồn: platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)."""
    for skill_dir in sorted((REPO / "skills").iterdir()):
        f = skill_dir / "SKILL.md"
        if not f.exists():
            continue
        ten = skill_dir.name
        assert TEN_HOP_LE.match(ten), f"tên thư mục sai chuẩn: {ten}"
        assert len(ten) <= 64, f"tên dài quá 64 ký tự: {ten}"
        for tu in TU_KHOA_CAM:
            assert tu not in ten, f"{ten}: chứa từ khóa dành riêng '{tu}'"
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        assert fm.get("name") == ten, \
            f"{ten}: trường name ({fm.get('name')}) lệch tên thư mục"


def test_ten_agent_dung_chuan():
    """Tên agent: chữ thường + gạch ngang, không chứa dấu hai chấm
    (nguồn: code.claude.com/docs/en/sub-agents, bảng frontmatter)."""
    for f in sorted((REPO / "agents").glob("*.md")):
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        ten = fm.get("name")
        if not ten:
            continue
        assert TEN_HOP_LE.match(ten), f"tên agent sai chuẩn: {ten}"
        assert ten == f.stem, f"{f.name}: name ({ten}) lệch tên file"


def test_skill_nhap_tu_ngoai_khai_nguon():
    """Skill nhập từ GitHub giữ nguyên tên gốc, nên phải khai xuất xứ để máy
    phân biệt với skill tự viết — hiện tại: markitdown, html-anything,
    grill-with-ontology."""
    nhap_tu_ngoai = set()
    for skill_dir in sorted((REPO / "skills").iterdir()):
        f = skill_dir / "SKILL.md"
        if not f.exists():
            continue
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        if fm.get("source") or fm.get("upstream"):
            nhap_tu_ngoai.add(skill_dir.name)
    assert {"markitdown", "html-anything", "grill-with-ontology"} <= nhap_tu_ngoai, \
        f"skill nhập từ ngoài mất field source/upstream: {nhap_tu_ngoai}"


# --- Luật tổ chức thư mục skill (CLAUDE.md điều 7) ---

THU_MUC_CON_HOP_LE = {"scripts", "references", "templates", "workflows"}
DUOI_SCRIPT = {".py", ".js", ".sh"}
# signal-brief chạy theo lịch launchd: đường dẫn nằm trong plist đã cài + run.sh,
# dồn script vào scripts/ là một đợt riêng có sửa plist kèm.
NGOAI_LE_SCRIPT_O_GOC = {"signal-brief"}


def _nhap_tu_ngoai(skill_dir) -> bool:
    f = skill_dir / "SKILL.md"
    fm = _frontmatter(f.read_text(encoding="utf-8"))
    return bool(fm.get("source") or fm.get("upstream"))


def test_thu_muc_con_cua_skill_dung_quy_uoc():
    """Thư mục con của skill phải nói đúng vai: scripts / references / templates /
    workflows. Skill nhập từ ngoài giữ layout bản gốc nên được miễn."""
    for skill_dir in sorted((REPO / "skills").iterdir()):
        if not (skill_dir / "SKILL.md").exists() or _nhap_tu_ngoai(skill_dir):
            continue
        for con in sorted(p for p in skill_dir.iterdir() if p.is_dir()):
            if con.name.startswith(".") or con.name == "__pycache__":
                continue  # .venv, __pycache__: rác chạy máy, không phải quyết định thiết kế
            assert con.name in THU_MUC_CON_HOP_LE, \
                f"{skill_dir.name}/{con.name}: tên thư mục con không thuộc quy ước " \
                f"{sorted(THU_MUC_CON_HOP_LE)}"


def test_script_khong_de_lac_o_goc_skill():
    """Script chạy được phải nằm trong scripts/, không để lạc ở gốc thư mục skill."""
    for skill_dir in sorted((REPO / "skills").iterdir()):
        if not (skill_dir / "SKILL.md").exists() or _nhap_tu_ngoai(skill_dir):
            continue
        if skill_dir.name in NGOAI_LE_SCRIPT_O_GOC:
            continue
        lac = [p.name for p in skill_dir.iterdir()
               if p.is_file() and p.suffix in DUOI_SCRIPT]
        assert not lac, f"{skill_dir.name}: script để lạc ở gốc, phải vào scripts/: {lac}"


def test_skill_khai_du_file_kem():
    """SKILL.md phải nhắc mọi file kèm (script + thư mục mẫu) — file không được
    nhắc thì phiên sau không biết nó tồn tại."""
    for skill_dir in sorted((REPO / "skills").iterdir()):
        f = skill_dir / "SKILL.md"
        if not f.exists() or _nhap_tu_ngoai(skill_dir):
            continue
        than = f.read_text(encoding="utf-8")
        for p in sorted(skill_dir.rglob("*")):
            if not p.is_file() or p.name == "SKILL.md" or p.suffix not in DUOI_SCRIPT:
                continue
            if any(seg.startswith(".") or seg == "__pycache__" for seg in p.parts):
                continue  # .venv, __pycache__: rác chạy máy
            assert p.name in than, \
                f"{skill_dir.name}: SKILL.md không nhắc file kèm {p.relative_to(skill_dir)}"
