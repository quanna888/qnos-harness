"""Bộ đề cho rules/ Đợt 4 — bài học bước 0: rule cấp project KHÔNG có frontmatter
`paths:` sẽ không được nạp (khác cấp user), nên mọi file rules/ bắt buộc khai paths;
manifest phải phủ đủ và đóng dấu generated_from; máy chấm rule_matcher phải bóc được
khối tra-trước từ chỗ ở mới .claude/rules/."""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import rule_matcher

REPO = Path(__file__).resolve().parents[2]


def _frontmatter_block(text: str) -> str:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    return m.group(1) if m else ""


def test_moi_file_rules_vault_area_deu_co_paths():
    files = sorted((REPO / "rules" / "vault").glob("*.md")) + \
            sorted((REPO / "rules" / "area").glob("*.md"))
    assert len(files) == 16, "phải đúng 16 file luật (8 vault + 8 vùng — 05 Skills đã giải thể, luật cấp repo AI Brain đã vào vault)"
    for f in files:
        fm = _frontmatter_block(f.read_text(encoding="utf-8"))
        assert "paths:" in fm, f"{f.name}: rule cấp project không có paths sẽ KHÔNG nạp"


def test_luat_chung_gate_glob_toan_cuc_luat_area_gate_dung_thu_muc():
    for f in (REPO / "rules" / "vault").glob("*.md"):
        assert '"**/*"' in _frontmatter_block(f.read_text(encoding="utf-8")), \
            f"{f.name}: luật chung phải gate **/*"
    for f in (REPO / "rules" / "area").glob("*.md"):
        fm = _frontmatter_block(f.read_text(encoding="utf-8"))
        assert re.search(r'- "[^"]+/\*\*"', fm), f"{f.name}: luật vùng phải gate <vùng>/**"


# Hub bối cảnh cấp vault KHÔNG vật hóa: file đó mang danh tính và chiến lược của chủ
# nhân vault nên bản thật sống trong vault và sửa tay ở đó; repo chỉ giữ bản mẫu
# (status: template). Vật hóa nó sẽ đè mất bản thật — đây là ca loại trừ duy nhất.
KHONG_VAT_HOA = {"rules/qn-os/CLAUDE.md"}


def test_manifest_phu_du_rules_va_dong_dau():
    data = json.loads((REPO / "manifests" / "files.json").read_text(encoding="utf-8"))
    by_src = {e["src"]: e for e in data["files"]}
    for f in list((REPO / "rules").rglob("*.md")):
        src = str(f.relative_to(REPO))
        if src.startswith("rules/user/"):
            continue  # cả thư mục vật hóa bằng một mục dir; test_rules_user.py kiểm mục đó
        if src in KHONG_VAT_HOA:
            assert src not in by_src, f"{src}: bản mẫu, cấm đưa vào manifest kẻo đè bản thật"
            continue
        assert src in by_src, f"manifest thiếu {src}"
        assert by_src[src].get("stamp"), f"{src}: rules vật hóa phải đóng dấu generated_from"
    assert "rules/ai-brain/CLAUDE.md" not in by_src, "AI Brain chỉ chứa QN OS: luật cấp repo nằm trong luật vault"


def test_ban_mau_hub_khong_mang_danh_tinh_that():
    """Ca hồi quy của lần mở mã nguồn: bản mẫu hub phải khai status template và không
    mang lại danh tính/chiến lược cụ thể — repo công khai thì đây là đường rò dễ tái phát."""
    for src in KHONG_VAT_HOA:
        text = (REPO / src).read_text(encoding="utf-8")
        assert "status: template" in _frontmatter_block(text), f"{src}: phải khai status template"


def test_luat_boc_duoc_khoi_lookup_first_tu_cho_o_moi():
    chuan = (REPO / "rules" / "vault" / "c-file-standard.md").read_text(encoding="utf-8")
    ea = (REPO / "rules" / "area" / "07-ea-artifacts.md").read_text(encoding="utf-8")
    assert len(rule_matcher.rules_from_text(chuan)) == 3, "khối tra-trước luật chung phải ra 3 luật"
    assert len(rule_matcher.rules_from_text(ea)) == 1, "khối tra-trước luật EA phải ra 1 luật"


def test_stamp_generated_from_giu_nguyen_frontmatter():
    from install.install import _stamp_generated_from
    src = REPO / "rules" / "vault" / "goals.md"
    out = _stamp_generated_from(src.read_text(encoding="utf-8"), src)
    fm = _frontmatter_block(out)
    assert "generated_from: qnos-harness/rules/vault/goals.md" in fm
    assert "paths:" in fm, "đóng dấu không được phá khối paths"
    assert out.count("---\n") >= 2


def test_khong_ten_ham_bi_bien_che_khuat():
    """Trong một module, tên hàm không được dùng lại làm tên biến — bị che khuất thì
    lời gọi hàm nổ ở runtime mà bộ đề không thấy (ca đã trả giá: đợt đổi tên định danh
    làm `has_objective` vừa là hàm vừa là set trong wikilink_adjacency)."""
    import ast

    for d in ("llmops", "hooks", "gates", "install"):
        for f in sorted((REPO / d).rglob("*.py")):
            if "__pycache__" in f.parts:
                continue
            tree = ast.parse(f.read_text(encoding="utf-8"))
            ham = {n.name for n in tree.body
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
            gan = {n.id for node in ast.walk(tree) for n in ast.walk(node)
                   if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
            che = ham & gan
            assert not che, f"{f.name}: tên hàm bị biến che khuất: {sorted(che)}"
