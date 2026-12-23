"""Bộ đề cho tools/gen_handbook.py: cẩm nang đọc hiện trạng từ mã, không chép tay."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools import gen_handbook as G  # noqa: E402


def test_trigger_phrases_lay_cau_trong_ngoac_kep_sau_dung_khi():
    desc = ('Viết văn bản. Dùng khi user nói "viết báo cáo", "soạn TTr", hoặc "xin kinh phí". '
            'KHÔNG dùng cho "vẽ hình" (đi skill khác).')
    assert G.trigger_phrases(desc) == ["viết báo cáo", "soạn TTr", "xin kinh phí"]


def test_trigger_phrases_rong_khi_mo_ta_khong_co_cau_dung_khi():
    assert G.trigger_phrases("Chuyển PDF sang Markdown.") == []


def test_make_commands_doc_chu_thich_hai_dau_thang():
    text = "eval:             ## chạy bộ đề máy\n\tpytest\nrelease:  ## phát hành\nfoo:\n\techo\n"
    assert G.make_commands(text) == [{"name": "eval", "what": "chạy bộ đề máy"},
                                     {"name": "release", "what": "phát hành"}]


def test_step_kind_phan_biet_script_diem_dung_va_phan_doan():
    assert G.step_kind("    script: scripts/a.py\n", "Chạy script a.") == "script"
    assert G.step_kind("", "Điểm dừng thứ nhất. Hỏi sáu thứ.") == "stop"
    assert G.step_kind("    script: scripts/a.py\n", "Điểm dừng thứ hai.") == "stop"
    assert G.step_kind("", "Đọc nguồn rồi ghi ý.") == "judgment"
    assert G.step_kind("", "Dựng bảng. Hỏi một câu: duyệt hay sửa.") == "stop"
    assert G.step_kind("", "Trình bảng.", "approve-table") == "stop"
    assert G.step_kind("", "Ghi vết ngay ở điểm dừng, không gom cuối.") == "judgment"


def test_step_description_doc_ca_mo_ta_mot_dong_va_mo_ta_gap_dong():
    assert G.step_description('  - name: a\n    description: "Bước 1, kéo số."\n    script: x\n') == "Bước 1, kéo số."
    assert G.step_description("  - name: a\n    description: >\n      Dòng một\n      dòng hai.\n    script: x\n") == "Dòng một dòng hai."


def test_frontmatter_giu_ngoac_kep_cuoi_cua_gia_tri_khong_boc_ngoac():
    fm = G.frontmatter('---\ndescription: X. Dùng khi user nói "a", "b"\nname: "y"\n---\n')
    assert G.trigger_phrases(fm["description"]) == ["a", "b"]
    assert fm["name"] == "y"


def test_make_commands_thay_bien_cua_makefile():
    assert G.make_commands("PORT = 9831\nserve: trace  ## chạy tại http://localhost:$(PORT)\n") == [
        {"name": "serve", "what": "chạy tại http://localhost:9831"}]


def test_markdown_table_doc_bang_theo_tieu_de_cot():
    md = "## A\n\n| Khối | Trách nhiệm |\n|---|---|\n| `x/` | Làm x |\n| `y/` | Làm y |\n\nvăn\n"
    assert G.markdown_table(md, "Khối") == [{"Khối": "`x/`", "Trách nhiệm": "Làm x"},
                                             {"Khối": "`y/`", "Trách nhiệm": "Làm y"}]


def test_flow_tach_buoc_va_khoi_tu_khoi_ma():
    block = ("Giám đốc gõ lệnh\n  → hook nạp bài học        hooks/\n"
             "  → mỗi lần ghi file: hook lint, trượt\n    thì trả lỗi            hooks/, gates/\n\n"
             "Sau phiên\n  → gom vết                 llmops/\n")
    flow = G.flow_phases(block)
    assert [p["title"] for p in flow] == ["Giám đốc gõ lệnh", "Sau phiên"]
    assert flow[0]["steps"][1] == {"text": "mỗi lần ghi file: hook lint, trượt thì trả lỗi",
                                   "blocks": ["hooks", "gates"]}
    assert flow[1]["steps"] == [{"text": "gom vết", "blocks": ["llmops"]}]


def test_collect_tren_kho_that_khop_voi_ma():
    data = G.collect(REPO)
    skill_dirs = sorted(p.parent.name for p in (REPO / "skills").glob("*/SKILL.md"))
    assert [s["name"] for s in data["skills"]] == skill_dirs
    hooks = json.loads((REPO / "manifests" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert len(data["hooks"]) == len(hooks)
    assert len(data["agents"]) == len([p for p in (REPO / "agents").glob("*.md")
                                       if "name:" in p.read_text(encoding="utf-8")[:200]])
    assert data["attributes"] and data["principles"] and data["blocks"] and data["flow"]
    assert any(c["name"] == "release" for c in data["commands"])
    assert any(w["name"] == "talk-with-slides" for w in data["workflows"])


def test_collect_moi_canh_cua_do_thi_skill_tro_toi_nut_co_that():
    for skill in G.collect(REPO)["skills"]:
        names = {s["name"] for s in skill["steps"]}
        for step in skill["steps"]:
            assert set(step["depends_on"]) <= names, (skill["name"], step["name"])


def test_collect_khoi_trong_ban_do_la_thu_muc_co_that():
    for block in G.collect(REPO)["blocks"]:
        for d in block["dirs"]:
            assert (REPO / d).is_dir(), d


def test_render_nhung_du_lieu_va_khong_con_cho_dien():
    html = G.render({"skills": [{"name": "a</script>b"}]}, "<html><script>const D=/*__DATA__*/null;</script></html>")
    assert "/*__DATA__*/" not in html
    assert "</script>b" not in html  # chuỗi đóng thẻ phải được thoát
    assert "<!--" not in G.render({"a": "<!--<script>"}, "x/*__DATA__*/null")
    assert '"name"' in html
