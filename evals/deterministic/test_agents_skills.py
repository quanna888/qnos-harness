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
        for section in range(1, 8):
            assert re.search(rf"^## {section}\. ", text, re.MULTILINE), \
                f"{f.name}: thiếu mục hợp đồng số {section}"


def test_whitelists_nhan_du_doi_tho():
    wl = contract.whitelists()
    assert "Edit" in wl["strategy-talk-writer"] and "Bash" in wl["report-writer"]
    assert "Write" not in wl["researcher"] and "Edit" not in wl["researcher"]


def test_skill_khai_du_phan_cho_may():
    required = {"research-technology": "co"}
    for item_name, vong in required.items():
        text = (REPO / "skills" / item_name / "SKILL.md").read_text(encoding="utf-8")
        fm = _frontmatter(text)
        assert fm.get("name") == item_name and fm.get("description")
        assert fm.get("vong_nghien_cuu") == vong, f"{item_name}: khai vòng nghiên cứu sai"
        assert fm.get("agent_thi_cong"), f"{item_name}: thiếu agent thi công"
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
        assert "/QN OS/.claude/" in str(dst) or str(dst) == str(Path.home() / ".claude" / "rules") \
            or str(dst).startswith(str(Path.home() / ".claude" / "skills") + "/") \
            or dst.name in {"CLAUDE.md", "(C) Chuẩn văn bản.md"}
    ten_dich = {dst.name for _, dst in FILES} | {dst.parent.name for _, dst in FILES}
    for required in ("researcher.md", "strategy-talk-writer.md", "report-writer.md",
                "write-document", "revise-from-feedback"):
        assert required in ten_dich, f"manifest thiếu {required}"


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
        item_name = skill_dir.name
        assert TEN_HOP_LE.match(item_name), f"tên thư mục sai chuẩn: {item_name}"
        assert len(item_name) <= 64, f"tên dài quá 64 ký tự: {item_name}"
        for tu in TU_KHOA_CAM:
            assert tu not in item_name, f"{item_name}: chứa từ khóa dành riêng '{tu}'"
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        assert fm.get("name") == item_name, \
            f"{item_name}: trường name ({fm.get('name')}) lệch tên thư mục"


def test_ten_agent_dung_chuan():
    """Tên agent: chữ thường + gạch ngang, không chứa dấu hai chấm
    (nguồn: code.claude.com/docs/en/sub-agents, bảng frontmatter)."""
    for f in sorted((REPO / "agents").glob("*.md")):
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        item_name = fm.get("name")
        if not item_name:
            continue
        assert TEN_HOP_LE.match(item_name), f"tên agent sai chuẩn: {item_name}"
        assert item_name == f.stem, f"{f.name}: name ({item_name}) lệch tên file"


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

# `source`: thư mục bắt buộc của skill biên dịch theo AIP (Agent Instruction Protocol v0.3a3):
# giữ lược đồ JSON và bản văn xuôi gốc mà thân YAML được biên dịch từ đó.
THU_MUC_CON_HOP_LE = {"scripts", "references", "templates", "workflows", "source", "samples", "learned"}
DUOI_SCRIPT = {".py", ".js", ".sh"}
NGOAI_LE_SCRIPT_O_GOC: set[str] = set()   # không còn skill nào để script lạc ở gốc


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
        stray = [p.name for p in skill_dir.iterdir()
               if p.is_file() and p.suffix in DUOI_SCRIPT]
        assert not stray, f"{skill_dir.name}: script để lạc ở gốc, phải vào scripts/: {stray}"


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


# --- Luật dạng ngữ pháp của tên theo tầng (CLAUDE.md điều 8) ---

# Động từ mở đầu hợp lệ cho hook và cổng kiểm. Thêm động từ mới thì thêm vào đây,
# không đặt tên ngoài danh sách (luật điều 8).
DONG_TU_MO_DAU = ("block", "guard", "warn", "check", "catch_up", "load", "lint", "collect", "gate")


def test_hook_va_gate_bat_dau_bang_dong_tu():
    """Hook và cổng kiểm là thứ máy thi hành, nên tên phải mở đầu bằng động từ."""
    from install.install import HOOK_MANIFEST

    ten_hook = {script[:-3] for _, _, _, script, _ in HOOK_MANIFEST}
    ten_gate = {f.stem for f in (REPO / "gates").glob("*.py") if f.stem != "__init__"}
    for item_name in sorted(ten_hook | ten_gate):
        assert item_name.startswith(DONG_TU_MO_DAU), \
            f"{item_name}: tên hook/gate phải mở đầu bằng động từ {DONG_TU_MO_DAU}"


def test_id_hook_khop_ten_script():
    """Id hook trong manifest phải là chính tên script viết bằng gạch ngang —
    hai chỗ lệch nhau thì đọc log không truy ra file."""
    from install.install import HOOK_MANIFEST

    for hook_id, _, _, script, _ in HOOK_MANIFEST:
        cho_phep = {p.strip() for p in hook_id.split("·")}
        assert script[:-3].replace("_", "-") in cho_phep, \
            f"id '{hook_id}' không khớp script {script}"


def test_ten_agent_la_nguoi_lam():
    """Agent là một người thợ, nên tên kết thúc bằng đuôi chỉ người làm."""
    for f in sorted((REPO / "agents").glob("*.md")):
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        item_name = fm.get("name")
        if not item_name:
            continue
        assert item_name.endswith("er"), f"{item_name}: tên agent phải là người làm (đuôi -er)"


# Động từ mở đầu của tên skill tự viết, theo hoạt động (CLAUDE.md điều 8, mục
# "Chọn động từ và đối tượng cho tên skill"). Một động từ chỉ thuộc một hoạt động.
DONG_TU_SKILL = {
    "write": "Tạo mới", "build": "Tạo mới",
    "revise": "Sửa theo góp ý",
    "review": "Soát và kiểm",
    "research": "Nghiên cứu",
    "fetch": "Lấy nguồn",
    "track": "Theo dõi định kỳ",
    "explain": "Tìm hiểu",
    "solve": "Hỗ trợ quyết định", "grill": "Hỗ trợ quyết định", "present": "Hỗ trợ quyết định",
    "sync": "Đồng bộ dữ liệu",
    "improve": "Cải tiến bộ công cụ",
    "run": "Điều phối", "route": "Điều phối",
}


def _skill_nhap_tu_ngoai(f: Path) -> bool:
    fm = _frontmatter(f.read_text(encoding="utf-8"))
    return bool(fm.get("source") or fm.get("upstream"))


def test_ten_skill_tu_viet_mo_dau_bang_dong_tu_cua_hoat_dong():
    """Skill tự viết không có ngoại lệ về dạng tên: động từ đầu phải thuộc bảng
    DONG_TU_SKILL; skill nhập từ ngoài giữ tên gốc nên được bỏ qua."""
    for f in sorted((REPO / "skills").glob("*/SKILL.md")):
        if _skill_nhap_tu_ngoai(f):
            continue
        dong_tu = f.parent.name.split("-", 1)[0]
        assert dong_tu in DONG_TU_SKILL, \
            f"{f.parent.name}: động từ '{dong_tu}' không thuộc bảng động từ theo hoạt động"
        assert "-" in f.parent.name, f"{f.parent.name}: thiếu đối tượng sau động từ"


def test_thu_muc_learned_cua_skill_khong_vao_git():
    """`learned/` giữ mẫu thật học từ văn bản của Giám đốc (cặp câu, bài học của loại):
    nằm trong harness cho đúng luồng phát hành nhưng không bao giờ lên GitHub."""
    import subprocess
    mau = "skills/write-document/learned/bao-cao-tgd/voice-pairs.jsonl"
    r = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", mau])
    assert r.returncode == 0, "skills/*/learned/ phải nằm trong .gitignore"


# --- Một việc, một cách làm (CLAUDE.md điều 9) ---

def _tach_ten_skill(ten: str) -> tuple[str, str]:
    """`build-deck-from-images` → ("build", "deck"); `revise-from-feedback` → ("revise", "")."""
    dong_tu, _, con_lai = ten.partition("-")
    return dong_tu, con_lai.split("from-", 1)[0].rstrip("-")


def _doi_tuong_da_dang_ky() -> set[str]:
    """Chữ đối tượng trong bảng "Chữ đối tượng | Chỉ thứ gì" của CLAUDE.md."""
    than = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    bang = than.split("| Chữ đối tượng |", 1)[1].split("\n\n", 1)[0]
    cot_dau = [dong.split("|")[1] for dong in bang.splitlines()[2:] if dong.startswith("|")]
    return {t for o in cot_dau for t in re.findall(r"`([a-z0-9-]+)`", o)}


def _vi_pham_mot_viec(ten_moi: str, ten_dang_co: list[str], doi_tuong: set[str]) -> list[str]:
    dong_tu, dt = _tach_ten_skill(ten_moi)
    loi = []
    if dt and dt not in doi_tuong:
        loi.append(f"{ten_moi}: đối tượng '{dt}' chưa có trong bảng đối tượng của CLAUDE.md")
    phu_moi_san_pham = [t for t in ten_dang_co if t != ten_moi and _tach_ten_skill(t) == (dong_tu, "")]
    if phu_moi_san_pham:
        loi.append(f"{ten_moi}: hoạt động '{dong_tu}' đã có {phu_moi_san_pham[0]} phủ mọi sản phẩm; "
                   f"mở rộng skill đó bằng một chế độ, không tạo skill thứ hai")
    return loi


def _skill_tu_viet() -> list[str]:
    return sorted(f.parent.name for f in (REPO / "skills").glob("*/SKILL.md") if not _skill_nhap_tu_ngoai(f))


def test_tach_ten_skill_lay_dong_tu_va_doi_tuong():
    assert _tach_ten_skill("build-deck-from-images") == ("build", "deck")
    assert _tach_ten_skill("revise-from-feedback") == ("revise", "")
    assert _tach_ten_skill("track-work-progress") == ("track", "work-progress")


def test_ca_hoi_quy_skill_trung_viec_bi_bat():
    """Hai ca đã xảy ra: skill riêng cho một loại văn bản đã nhập vào write-document, và
    skill sửa slide theo comment trong khi revise-from-feedback đã sửa mọi sản phẩm."""
    doi_tuong = _doi_tuong_da_dang_ky()
    co_san = _skill_tu_viet()
    assert _vi_pham_mot_viec("write-approval-memo", co_san, doi_tuong)
    assert _vi_pham_mot_viec("revise-deck-from-comments", co_san, doi_tuong)


def test_skill_tu_viet_khong_trung_viec():
    doi_tuong = _doi_tuong_da_dang_ky()
    co_san = _skill_tu_viet()
    for ten in co_san:
        assert not _vi_pham_mot_viec(ten, co_san, doi_tuong), _vi_pham_mot_viec(ten, co_san, doi_tuong)


# --- Dòng mô tả và chỗ trỏ sang skill khác ---

# Giới hạn của Anthropic cho trường description (trang "Skill authoring best practices",
# mục "YAML frontmatter requirements").
DO_DAI_MO_TA_TOI_DA = 1024
_MUC_TRO_SKILL = re.compile(r"^(do_not_use_when|integrations):\n((?:[ \t].*\n|\n)*)", re.MULTILINE)


def _ten_skill_tro_sai(than: str, skill_dang_co: set[str]) -> list[str]:
    """Tên mang dạng skill tự viết (mở đầu bằng một động từ của DONG_TU_SKILL) nằm trong mục
    do_not_use_when và integrations mà không còn skill nào mang tên đó. Tên skill ngoài kho
    (anatomy, humanizer…) không mang động từ của bảng nên không bị soát. Tên nút của chính
    skill đó (dòng "- name:" trong steps) không phải tên skill nên được bỏ qua."""
    dang_ten = re.compile(r"(?<![\w/.-])(?:%s)-[a-z0-9]+(?:-[a-z0-9]+)*(?![\w-]|\.[a-z])" % "|".join(DONG_TU_SKILL))
    ten = {t for _, muc in _MUC_TRO_SKILL.findall(than) for t in dang_ten.findall(muc)}
    ten_nut = set(re.findall(r"^\s*- name: ([a-z0-9-]+)\s*$", than, re.MULTILINE))
    return sorted(ten - skill_dang_co - ten_nut)


def test_ca_hoi_quy_ten_skill_tro_sai_bi_bat():
    """Ca đã xảy ra: write-approval-memo đã nhập vào write-document mà skill khác vẫn trỏ tên cũ."""
    than = ("do_not_use_when:\n  - Viết tờ trình trình ký. Dùng write-approval-memo.\n"
            "  - Cần hình. Dùng anatomy.\n\nsteps:\n  - name: explain-layers\n    description: x\n\n"
            "integrations:\n  - partner: skill write-document\n    body: gọi ở explain-layers\n"
            "    body: chạy scripts/build-deck.py và references/explain-format.md\n\nscenarios:\n"
            "  - need: nhắc revise-deck-from-comments ở đây không tính\n")
    assert _ten_skill_tro_sai(than, {"write-document", "build-deck"}) == ["write-approval-memo"]


def test_mo_ta_skill_tu_viet_khong_qua_gioi_han():
    for f in sorted((REPO / "skills").glob("*/SKILL.md")):
        if _skill_nhap_tu_ngoai(f):
            continue
        mo_ta = _frontmatter(f.read_text(encoding="utf-8")).get("description", "")
        assert len(mo_ta) <= DO_DAI_MO_TA_TOI_DA, \
            f"{f.parent.name}: dòng mô tả dài {len(mo_ta)} ký tự, quá {DO_DAI_MO_TA_TOI_DA}"


def test_than_skill_khong_tro_toi_skill_khong_con():
    skill_dang_co = {f.parent.name for f in (REPO / "skills").glob("*/SKILL.md")}
    for f in sorted((REPO / "skills").glob("*/SKILL.md")):
        if _skill_nhap_tu_ngoai(f):
            continue
        sai = _ten_skill_tro_sai(f.read_text(encoding="utf-8"), skill_dang_co)
        assert not sai, f"{f.parent.name}: do_not_use_when hoặc integrations trỏ tới skill không còn: {sai}"
