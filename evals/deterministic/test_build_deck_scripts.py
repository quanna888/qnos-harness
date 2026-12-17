"""Bộ đề cho các script của skill build-deck.

`check_deck.py` chặn bảng phác hình sai trước khi vẽ; `check_geometry.py` soát chữ tràn, chữ nhỏ,
chữ chồng và vật thể ra ngoài khổ trên file PPTX.
Ca ghép PPTX chỉ chạy khi máy đã cài bộ công cụ Node của skill.
Dữ liệu tổng hợp; nội dung slide thật không đưa vào repo công khai.
"""

import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "build-deck"
sys.path.insert(0, str(SKILL / "scripts"))

import check_deck as cd  # noqa: E402
import check_geometry as cg  # noqa: E402
import pick_pattern as pp  # noqa: E402
import render_preview as rp  # noqa: E402

SAMPLE = SKILL / "samples" / "sample-deck" / "deck.json"
TOOLS = Path(os.environ.get("QNOS_DECK_TOOLS", Path.home() / "Tools" / "build-deck"))
HAS_NODE = (TOOLS / "node_modules" / "pptxgenjs").exists()


def _slide(**kw):
    s = {"id": "chain", "kind": "figure", "message": "Khâu kiểm tra làm chậm cả chuỗi", "title": "Một khâu đang làm chậm cả chuỗi",
         "sketch": {"object": "chuỗi bốn khâu từ nhận việc tới bàn giao", "change": "khâu kiểm tra đỏ và lâu nhất",
                    "relation": "mũi tên nối khâu trước sang khâu sau", "focus": "khâu kiểm tra",
                    "question": "Khâu nào làm chậm cả chuỗi?", "answer": "Khâu kiểm tra",
                    "pattern": {"id": "none", "reason": "bộ thử không tra thư viện"}}}
    s.update(kw)
    return s


def _deck(tmp_path, *slides, figures="module.exports = { chain: (kit, a) => {} };"):
    (tmp_path / "figures.js").write_text(figures, encoding="utf-8")
    deck = {"title": "Bộ thử", "figures": "figures.js", "slides": list(slides)}
    f = tmp_path / "deck.json"
    f.write_text(json.dumps(deck, ensure_ascii=False), encoding="utf-8")
    return deck, f


def _loi(tmp_path, *slides, **kw):
    deck, f = _deck(tmp_path, *slides, **kw)
    return cd.check(deck, f.parent)


# ------------------------------------------------------------- check_deck


def test_slide_hinh_du_ban_phac_khong_co_loi(tmp_path):
    assert _loi(tmp_path, _slide()) == []


def test_bo_mau_hop_le():
    deck = json.loads(SAMPLE.read_text(encoding="utf-8"))
    assert cd.check(deck, SAMPLE.parent) == []
    assert {s["kind"] for s in deck["slides"]} == set(cd.KINDS)


def test_chan_slide_hinh_thieu_cau_chot_hoac_ban_phac(tmp_path):
    loi = _loi(tmp_path, _slide(message=" ", sketch={"object": "x", "change": "", "question": "q"}))
    assert any("message" in e for e in loi) and any("change" in e for e in loi) and any("answer" in e for e in loi)


def test_chan_loai_slide_la_va_ma_slide_sai_dang(tmp_path):
    assert any("kind" in e for e in _loi(tmp_path, _slide(kind="pie")))
    assert any("id" in e for e in _loi(tmp_path, _slide(id="Chuỗi 1")))


def test_chan_ma_slide_trung_nhau(tmp_path):
    assert any("trùng" in e for e in _loi(tmp_path, _slide(), _slide()))


def test_chan_slide_hinh_chua_co_ham_ve(tmp_path):
    assert any("figures.js" in e and "chain" in e for e in _loi(tmp_path, _slide(), figures="module.exports = {};"))


def test_truoc_khi_ve_bang_phac_duoc_soat_va_in_khi_chua_co_ham_ve(tmp_path):
    _, f = _deck(tmp_path, _slide(), figures="module.exports = {};")
    assert cd.main(["check", str(f)]) == 1
    assert cd.main(["check", str(f), "--sketch-only"]) == 0 and cd.main(["table", str(f)]) == 0


def test_ham_ve_phai_dung_ma_va_khong_nam_trong_chu_thich(tmp_path):
    assert any("chain" in e for e in _loi(tmp_path, _slide(), figures="module.exports = { barchain: () => {} };"))
    assert any("chain" in e for e in _loi(tmp_path, _slide(), figures="// chain: chưa vẽ\nmodule.exports = {};"))
    assert _loi(tmp_path, _slide(), figures="module.exports = {\n  'chain': (kit, a) => {},\n};") == []


@pytest.mark.parametrize("content", [None, {}, {"rows": []}, {"rows": [{"page": 1}]}, "chữ"])
def test_muc_luc_sai_khuon_bi_chan_truoc_khi_ghep(tmp_path, content):
    assert any("content" in e for e in _loi(tmp_path, {"kind": "contents", "title": "Nội dung", "content": content}))


def test_chan_dap_an_nam_san_trong_tieu_de(tmp_path):
    s = _slide(sketch={**_slide()["sketch"], "answer": "một khâu"})
    assert any("tiêu đề" in e for e in _loi(tmp_path, s))


def test_trang_cau_truc_khong_can_ban_phac(tmp_path):
    bia = {"kind": "cover", "title": "Bộ thử"}
    chu = {"kind": "statement", "message": "Một câu", "title": "Một câu", "content": {"text": "Một câu lớn"}}
    assert _loi(tmp_path, bia, chu) == []
    assert any("content" in e for e in _loi(tmp_path, {**chu, "content": {}}))


@pytest.mark.parametrize("deck", [[], None, {}, {"slides": ["x"]}, {"title": "x", "slides": []}, {"title": "x", "slides": [None]}])
def test_hinh_dang_sai_thi_bao_loi_chu_khong_vo(deck, tmp_path):
    assert cd.check(deck, tmp_path)
    f = tmp_path / "d.json"
    f.write_text(json.dumps(deck), encoding="utf-8")
    for lenh in (["check", str(f)], ["table", str(f)]):
        assert cd.main(lenh) in (1, 2)


def test_file_hong_va_readings_sai_khuon_bao_loi(tmp_path):
    f = tmp_path / "d.json"
    f.write_bytes(b"\xff\xfe\x00")
    assert cd.main(["check", str(f)]) == 2
    _, f = _deck(tmp_path, _slide())
    r = tmp_path / "r.json"
    for sai in ([1], {"1": "chữ"}):
        r.write_text(json.dumps(sai), encoding="utf-8")
        assert cd.main(["compare", str(f), "--readings", str(r)]) == 2


def test_bang_duyet_dat_cau_hoi_canh_dap_an_va_cau_nguoi_xem_tra_loi(tmp_path):
    deck, _ = _deck(tmp_path, _slide())
    bang = cd.table(deck)
    assert "chuỗi bốn khâu từ nhận việc tới bàn giao" in bang and "Khâu nào làm chậm cả chuỗi?" in bang
    doc = cd.compare_table(deck, {"1": {"reading": "Một chuỗi bốn khâu", "answer": "Kiểm tra", "first": "thanh đỏ cuối trang", "links": "nguyên nhân", "q2": False}})
    assert "| Khâu kiểm tra | Kiểm tra |" in doc and "không đạt" in doc
    assert "| khâu kiểm tra | thanh đỏ cuối trang |" in doc and "| mũi tên nối khâu trước sang khâu sau | nguyên nhân |" in doc
    assert "chưa soát" in cd.compare_table(deck, {})


def test_cau_hoi_cho_nguoi_xem_khong_lo_dap_an(tmp_path):
    deck, _ = _deck(tmp_path, _slide(), {"kind": "cover", "title": "Bìa"})
    hoi = cd.questions(deck)
    assert hoi == {"1": "Khâu nào làm chậm cả chuỗi?"} and "kiểm tra\"" not in json.dumps(hoi)


def test_ban_phac_phai_noi_nghia_duong_noi_va_thu_can_noi_nhat(tmp_path):
    thieu = {k: v for k, v in _slide()["sketch"].items() if k not in ("relation", "focus")}
    loi = _loi(tmp_path, _slide(sketch=thieu))
    assert any("relation" in e for e in loi) and any("focus" in e for e in loi)


def test_day_tieu_de_chi_co_tieu_de_theo_thu_tu(tmp_path):
    deck, _ = _deck(tmp_path, {"kind": "cover", "title": "Bìa"}, _slide())
    assert cd.titles(deck) == "1. Bìa\n2. Một khâu đang làm chậm cả chuỗi"


def _co_nguon(tmp_path, slide, nguon="Khâu kiểm tra giữ việc **9 ngày**, lâu nhất chuỗi."):
    (tmp_path / "nguon.md").write_text(nguon, encoding="utf-8")
    deck, f = _deck(tmp_path, slide)
    return cd.check({**deck, "source_doc": "nguon.md"}, f.parent)


def test_so_tren_slide_phai_khai_kem_cau_nguon(tmp_path):
    s = _slide(bar="Khâu kiểm tra giữ việc 9 ngày")
    assert any("9" in e and "facts" in e for e in _co_nguon(tmp_path, s))
    du = {"value": "9 ngày", "kind": "thực tế", "quote": "giữ việc 9 ngày, lâu nhất chuỗi"}
    assert _co_nguon(tmp_path, {**s, "facts": [du]}) == []


def test_cau_nguon_khong_co_trong_van_ban_hoac_khong_chua_so_thi_bi_chan(tmp_path):
    s = _slide(bar="Giữ việc 9 ngày")
    bia = {"value": "9 ngày", "kind": "thực tế", "quote": "kiểm tra mất 9 ngày mỗi đợt"}
    assert any("không có trong" in e for e in _co_nguon(tmp_path, {**s, "facts": [bia]}))
    lech = {"value": "9 ngày", "kind": "thực tế", "quote": "lâu nhất chuỗi"}
    assert any("không chứa" in e for e in _co_nguon(tmp_path, {**s, "facts": [lech]}))
    assert any("kind" in e for e in _co_nguon(tmp_path, {**s, "facts": [{**bia, "kind": "số"}]}))
    assert any("facts" in e for e in _co_nguon(tmp_path, {**s, "facts": "9 ngày"}))


@pytest.mark.parametrize("chu,so", [
    ("việc nằm lại lâu gấp ba", ["gấp ba"]), ("tăng 26% và 4.867 kỹ sư", ["26%", "4.867"]), ("579 → 0", ["579"]),
    ("Vấn đề 01, năm 2027, Đội 1: cách làm tốt", []), ("3", []), ("giữ việc 9 ngày", ["9"])])
def test_nhan_ra_so_lieu_va_bo_qua_nam_va_so_thu_tu(chu, so):
    assert cd.numbers(chu) == so


def test_so_chi_xuat_hien_tren_hinh_cung_bi_bat(tmp_path):
    deck, f = _deck(tmp_path, _slide())
    pptx = _pptx(tmp_path, _sp("text", 1, 1, 8, 1, "việc nằm lại lâu gấp ba"), _sp("note", 1, 5, 2, 1, "12"))
    assert any("gấp ba" in e for e in cd.undeclared(deck, pptx))
    assert cd.main(["facts", str(f), "--pptx", str(pptx)]) == 1
    deck["slides"][0]["facts"] = [{"value": "gấp ba", "kind": "bên ngoài", "quote": "lâu gấp ba"}]
    assert cd.undeclared(deck, pptx) == []


# ------------------------------------------------------------- pick_pattern

NGUON = "Việc đi qua nhận việc, thực hiện, kiểm tra rồi bàn giao. Khâu kiểm tra giữ việc 9 ngày."
CHUOI = {"id": "step-chain", "evidence": {"các bước theo thứ tự": ["nhận việc", "thực hiện", "kiểm tra", "bàn giao"],
                                           "bước đáng chú ý": ["Khâu kiểm tra giữ việc 9 ngày"]}}


def test_thu_vien_hop_le_va_moi_cau_hoi_chi_co_vai_mau():
    lib = pp.load()
    assert pp.library_errors(lib) == []
    assert all(2 <= len(pp.candidates(lib, q)) <= 6 for q in lib["questions"])


def test_thu_vien_sai_khuon_bi_bao():
    lib = pp.load()
    bad = {**lib["patterns"][0], "question": "khong-co", "needs": [], "checks": [], "sources": ["khong-co"]}
    errors = pp.library_errors({**lib, "patterns": [bad, bad]})
    assert all(any(w in e for e in errors) for w in ("question", "needs", "checks", "sources", "trùng"))


def test_mau_da_duyet_xep_truoc_va_mau_bi_bac_nhieu_hon_thi_xep_cuoi():
    base = {"question": "q", "approved": 0, "rejected": 0}
    lib = {"patterns": [{**base, "id": "new"}, {**base, "id": "bad", "approved": 1, "rejected": 2}, {**base, "id": "good", "approved": 2}]}
    assert [p["id"] for p in pp.candidates(lib, "q")] == ["good", "new", "bad"]


def test_mau_tra_loi_hai_cau_hoi_hien_o_ca_hai_va_chi_in_mot_lan(capsys):
    lib = pp.load()
    assert all("one-step-share" in [p["id"] for p in pp.candidates(lib, q)] for q in ("whole", "flow"))
    assert pp.main(["find", "--question", "whole", "--question", "flow"]) == 0
    assert capsys.readouterr().out.count("one-step-share:") == 1


def test_chon_mau_phai_co_du_bang_chung_lay_tu_noi_dung():
    lib = pp.load()
    assert pp.choice_errors(CHUOI, lib, pp.plain(NGUON)) == []
    thieu = {**CHUOI, "evidence": {**CHUOI["evidence"], "các bước theo thứ tự": ["nhận việc", "kiểm tra"]}}
    assert any("cần ít nhất 3" in e for e in pp.choice_errors(thieu, lib, pp.plain(NGUON)))
    trung = {**CHUOI, "evidence": {**CHUOI["evidence"], "các bước theo thứ tự": ["nhận việc", "nhận việc", "Nhận việc"]}}
    assert any("cần ít nhất 3" in e for e in pp.choice_errors(trung, lib, pp.plain(NGUON)))
    bia = {**CHUOI, "evidence": {**CHUOI["evidence"], "các bước theo thứ tự": ["nhận việc", "thực hiện", "nghiệm thu"]}}
    assert any("nghiệm thu" in e for e in pp.choice_errors(bia, lib, pp.plain(NGUON)))


def test_mau_can_so_thi_bang_chung_phai_co_so():
    choice = {"id": "ranked-bar", "evidence": {"mục kèm số, cùng đơn vị": ["nhận việc", "thực hiện", "kiểm tra"]}}
    assert any("con số" in e for e in pp.choice_errors(choice, pp.load(), pp.plain(NGUON)))


@pytest.mark.parametrize("choice", [None, "step-chain", {}, {"id": "khong-co"}, {"id": "none"}, {"id": "none", "reason": " "},
                                    {"id": "step-chain"}, {"id": "step-chain", "evidence": [["a"]]}, {"id": "step-chain", "evidence": {"bước đáng chú ý": ["a"]}},
                                    {"id": "step-chain", "evidence": {"các bước theo thứ tự": 3, "bước đáng chú ý": "a"}}])
def test_lua_chon_sai_khuon_bi_chan(choice):
    assert pp.choice_errors(choice, pp.load(), None)


def test_khong_mau_nao_khop_thi_ghi_ly_do_la_qua():
    assert pp.choice_errors({"id": "none", "reason": "nội dung chỉ có một ý, không có quan hệ"}, pp.load(), None) == []


def test_ban_phac_thieu_mau_bi_chan_va_bang_duyet_ghi_cach_bay(tmp_path):
    khong = _slide()
    khong["sketch"] = {k: v for k, v in khong["sketch"].items() if k != "pattern"}
    assert any("pattern" in e for e in _loi(tmp_path, khong))
    co = _slide()
    co["sketch"] = {**co["sketch"], "pattern": CHUOI}
    assert _co_nguon(tmp_path, co, NGUON) == []
    assert any("không có trong" in e for e in _co_nguon(tmp_path, co, "Văn bản khác."))
    deck = {"slides": [co]}
    assert "Chuỗi bước" in cd.table(deck) and "Luồng theo làn vai trò" in cd.table(deck)


def test_cau_kiem_cua_mau_di_tu_thu_vien_toi_bang_so_sanh(tmp_path, capsys):
    co, moi = _slide(), _slide(id="new")
    co["sketch"] = {**co["sketch"], "pattern": CHUOI}
    deck, f = _deck(tmp_path, co, moi, figures="module.exports = { chain: 1, new: 1 };")
    cau = pp.by_id(pp.load(), "step-chain")["checks"]
    assert cd.pattern_checks(deck) == {"1": cau}
    assert not any(c in json.dumps(cd.questions(deck), ensure_ascii=False) for c in cau)

    def so(checks):
        r = tmp_path / "r.json"
        r.write_text(json.dumps({"1": {"checks": checks}}), encoding="utf-8")
        return cd.main(["compare", str(f), "--readings", str(r)]), capsys.readouterr().out

    ma, bang = so([True] * len(cau))
    assert ma == 0 and "slide vẽ mới" in bang
    ma, bang = so([True, False])
    assert ma == 1 and f"sai: {cau[1]}" in bang and f"chưa soát: {cau[2]}" in bang and cau[0] not in bang
    assert so("đạt hết")[0] == 1


def test_ghi_ket_qua_duyet_tang_so_dem_va_giu_nguyen_phan_con_lai(tmp_path, capsys):
    f = tmp_path / "patterns.json"
    f.write_text(pp.LIBRARY.read_text(encoding="utf-8"), encoding="utf-8")
    before = pp.load(f)
    assert pp.main(["record", "--id", "funnel", "--verdict", "rejected", "--library", str(f)]) == 0
    after = pp.load(f)
    changed = [(a, b) for a, b in zip(before["patterns"], after["patterns"]) if a != b]
    assert [(b["id"], b["rejected"]) for _, b in changed] == [("funnel", 1)]
    assert len(f.read_text(encoding="utf-8").splitlines()) == len(pp.LIBRARY.read_text(encoding="utf-8").splitlines())
    assert pp.main(["record", "--id", "khong-co", "--verdict", "approved", "--library", str(f)]) == 1
    assert pp.main(["find", "--question", "flow"]) == 0
    assert "Phễu rơi rụng" in capsys.readouterr().out


# ------------------------------------------------------------- check_geometry

NS = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"')


def _sp(name, x, y, w, h, text="", size=20):
    e = 914400
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="{name}"/></p:nvSpPr><p:spPr><a:xfrm>'
            f'<a:off x="{int(x*e)}" y="{int(y*e)}"/><a:ext cx="{int(w*e)}" cy="{int(h*e)}"/></a:xfrm></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:p><a:r><a:rPr sz="{size*100}"/><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>')


def _pptx(tmp_path, *sps):
    f = tmp_path / "t.pptx"
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("ppt/presentation.xml", f'<p:presentation {NS}><p:sldSz cx="{20*914400}" cy="{int(11.25*914400)}"/></p:presentation>')
        z.writestr("ppt/slides/slide1.xml", f'<p:sld {NS}><p:cSld><p:spTree>{"".join(sps)}</p:spTree></p:cSld></p:sld>')
    return f


def _ma(f):
    return {x["code"] for x in cg.check(f)}


def test_slide_gon_khong_co_loi(tmp_path):
    assert cg.check(_pptx(tmp_path, _sp("text", 1, 1, 8, 1, "Một dòng ngắn"))) == []


def test_bat_chu_tran(tmp_path):
    assert "overflow" in _ma(_pptx(tmp_path, _sp("text", 1, 1, 2, 0.4, "Một câu dài hơn hẳn chỗ chứa của ô chữ này")))


def test_bat_chu_nho_nhung_tha_dong_nguon_va_so_trang(tmp_path):
    assert "small-text" in _ma(_pptx(tmp_path, _sp("text", 1, 1, 8, 1, "nhỏ", 12)))
    assert _ma(_pptx(tmp_path, _sp("note", 1, 1, 8, 1, "Nguồn", 12))) == set()


def test_bat_vat_the_ra_ngoai_kho(tmp_path):
    assert "off-canvas" in _ma(_pptx(tmp_path, _sp("shape", 18, 1, 4, 1)))


def test_bat_hai_o_chu_chong_nhau(tmp_path):
    assert "text-overlap" in _ma(_pptx(tmp_path, _sp("text", 1, 1, 6, 1, "một"), _sp("text", 1.2, 1.1, 6, 1, "hai")))


def test_o_chu_canh_nhau_khong_tinh_la_chong(tmp_path):
    assert _ma(_pptx(tmp_path, _sp("text", 1, 1, 4, 1, "một"), _sp("text", 5, 1, 4, 1, "hai"))) == set()


def test_bat_chu_chay_vao_duoi_mot_khoi_hinh(tmp_path):
    chu = _sp("text", 1, 1, 4, 1.5, "Xem xét lại cả chuỗi từ nhu cầu kinh doanh đến khách hàng")
    assert "text-shape-overlap" in _ma(_pptx(tmp_path, chu, _sp("shape", 4.2, 1, 2, 1)))


def test_chu_nam_gon_trong_khoi_hoac_canh_khoi_khong_bi_bao(tmp_path):
    assert _ma(_pptx(tmp_path, _sp("shape", 1, 1, 4, 1), _sp("text", 1.1, 1, 3.8, 1, "Yêu cầu"))) == set()
    assert _ma(_pptx(tmp_path, _sp("shape", 1, 1, 4, 1), _sp("text", 5.2, 1, 3, 1, "Nhãn bên cạnh"))) == set()


def test_pptx_hong_bao_loi_ma_thoat_2(tmp_path, monkeypatch):
    f = tmp_path / "h.pptx"
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("ppt/presentation.xml", "<p:presentation")
    monkeypatch.setattr(sys, "argv", ["check_geometry.py", str(f)])
    assert cg.main() == 2


# ------------------------------------------------------------- render_preview


def test_dua_mot_slide_len_dau_giu_nguyen_thu_tu_con_lai():
    xml = '<p><p:sldIdLst><p:sldId id="1" r:id="a"/><p:sldId id="2" r:id="b"></p:sldId><p:sldId id="3" r:id="c"/></p:sldIdLst><x/></p>'
    assert rp.slide_count(xml) == 3
    moi = rp.slide_first(xml, 2)
    assert [moi.index(f'r:id="{k}"') for k in "cab"] == sorted(moi.index(f'r:id="{k}"') for k in "cab")
    assert moi.endswith("</p:sldIdLst><x/></p>") and len(moi) == len(xml)

# ------------------------------------------------------------- ghép PPTX thật


@pytest.mark.skipif(not HAS_NODE, reason="chưa cài bộ công cụ Node của build-deck")
def test_ghep_bo_mau_ra_pptx_sach(tmp_path):
    out = tmp_path / "sample.pptx"
    r = subprocess.run(["node", str(SKILL / "scripts" / "assemble_deck.js"), str(SAMPLE), str(out)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert cg.check(out) == []
    with zipfile.ZipFile(out) as z:
        assert len([n for n in z.namelist() if n.startswith("ppt/slides/slide")]) == len(json.loads(SAMPLE.read_text(encoding="utf-8"))["slides"])


@pytest.mark.skipif(not HAS_NODE, reason="chưa cài bộ công cụ Node của build-deck")
def test_ghep_mot_slide_theo_ma_va_bao_ro_ham_ve_thieu(tmp_path):
    out = tmp_path / "one.pptx"
    deck = json.loads(SAMPLE.read_text(encoding="utf-8"))
    one = next(s["id"] for s in deck["slides"] if s["kind"] == "figure")
    r = subprocess.run(["node", str(SKILL / "scripts" / "assemble_deck.js"), str(SAMPLE), str(out), "--only", one],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    with zipfile.ZipFile(out) as z:
        assert len([n for n in z.namelist() if n.startswith("ppt/slides/slide")]) == 1
    _, f = _deck(tmp_path, _slide(), figures="module.exports = {};")
    r = subprocess.run(["node", str(SKILL / "scripts" / "assemble_deck.js"), str(f), str(out)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 1 and "chain" in r.stderr


@pytest.mark.skipif(not HAS_NODE, reason="chưa cài bộ công cụ Node của build-deck")
def test_bia_co_ky_tu_dac_biet_van_dung_duoc(tmp_path):
    _, f = _deck(tmp_path, {"kind": "cover", "title": 'A & B < C > "D"'})
    out = tmp_path / "o.pptx"
    r = subprocess.run(["node", str(SKILL / "scripts" / "assemble_deck.js"), str(f), str(out)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert cg.check(out) == []
