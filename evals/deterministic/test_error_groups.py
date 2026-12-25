"""Sổ nhóm lỗi: loại việc theo skill, ca vào nhóm hoặc hàng chưa xếp, khâu của nhóm."""
from llmops import error_groups as eg
from llmops import signals

SKILLS = {"write-document", "revise-from-feedback", "explain-concept"}


def _job(skills=(), files=True, jid="a-1", verdict=signals.FAIL, sigs=None):
    return {"id": jid, "title": "Viết báo cáo", "skills": list(skills), "has_file_product": files, "started": "1",
            "verdict": verdict, "signals": sigs if sigs is not None else [
                {"kind": "dấu #sua", "grader": signals.HUMAN, "at": "2026-12-20", "item": "s:k1", "text": "Claude báo số chưa kiểm"}]}


def test_loai_viec_lay_theo_dong_tu_cua_skill():
    t = eg.classify(_job(["write-document"]), SKILLS)
    assert t == {"activity": "Tạo mới", "product": "file", "skill": "write-document", "no_graph": False}
    assert eg.classify(_job(["qnos:explain-concept"], files=False), SKILLS)["product"] == eg.CHAT


def test_mo_link_giua_viec_khong_doi_loai_viec():
    t = eg.classify(_job(["fetch-web-page", "write-document"]), SKILLS | {"fetch-web-page"})
    assert t["activity"] == "Tạo mới" and t["skill"] == "write-document"


def test_viec_khong_skill_mang_co_khong_qua_do_thi():
    t = eg.classify(_job(["simplify"]), SKILLS, lambda j: "Nghiên cứu")
    assert t["no_graph"] and t["activity"] == "Nghiên cứu"
    assert eg.classify(_job(), SKILLS, lambda j: "ngoài danh sách")["activity"] == eg.NO_ACTIVITY
    assert eg.classify(_job(), SKILLS)["activity"] == eg.NO_ACTIVITY


def test_moi_dong_tu_cua_skill_trong_kho_co_hoat_dong():
    verbs = {s.split("-")[0] for s in eg.harness_skills()} - {"run", "route", "html", "markitdown", "fetch"}   # điều phối, hai skill chuyển định dạng và skill lấy trang web (bước phụ của việc khác) nằm ngoài bảng động từ
    assert verbs <= set(eg.ACTIVITY_BY_VERB), verbs - set(eg.ACTIVITY_BY_VERB)


def test_xep_loai_dung_bo_nho_va_co_tran():
    calls = []
    jobs = [_job(jid="a-1"), _job(jid="a-2")]
    out, cache = eg.classify_all(jobs, {"a-1": "Tìm hiểu"}, lambda p: calls.append(p) or '{"hoat_dong": "Nghiên cứu"}', cap=1)
    assert [j["type"]["activity"] for j in out] == ["Tìm hiểu", "Nghiên cứu"] and len(calls) == 1
    assert cache == {"a-1": "Tìm hiểu", "a-2": "Nghiên cứu"}


def test_chi_tin_hieu_da_xac_nhan_thanh_ca():
    ai = [{"kind": "câu sửa do model nhận", "grader": signals.AI, "at": "1", "item": "s:k2", "text": "x"}]
    assert eg.cases_from([_job(verdict=signals.SUSPECT, sigs=ai)]) == []
    cases = eg.cases_from([_job()])
    assert cases[0]["id"] == "a-1|s:k1" and cases[0]["text"] == "Claude báo số chưa kiểm"


def test_ca_khop_thi_vao_nhom_khong_khop_thi_cho_xep():
    ledger = eg.new_group({"groups": [], "unsorted": []}, "Báo số chưa kiểm", "Claude báo một con số mà chưa chạy lệnh kiểm")
    cases = eg.cases_from([_job(), _job(jid="b-1")])
    answers = iter(['{"nhom": "nhom-1"}', '{"nhom": ""}'])
    out, stats = eg.absorb(ledger, cases, lambda p: next(answers))
    assert [c["id"] for c in out["groups"][0]["cases"]] == ["a-1|s:k1"] and [c["id"] for c in out["unsorted"]] == ["b-1|s:k1"]
    assert stats == {"ca_moi": 2, "vao_nhom": 1, "chua_xep": 1}
    again, stats = eg.absorb(out, cases, lambda p: 1 / 0)
    assert again == out and stats["ca_moi"] == 0
    assert ledger["groups"][0]["cases"] == []          # sổ cũ không bị sửa tại chỗ


def test_muc_so_bai_hoc_ghi_ten_nhom_thi_khong_goi_model():
    ledger = eg.new_group({"groups": [], "unsorted": []}, "Báo số chưa kiểm")
    case = {**eg.cases_from([_job()])[0], "hint": "nhom-1"}
    assert eg.match(case, ledger, lambda p: 1 / 0) == "nhom-1"


def test_khau_cua_nhom_theo_so_ca_nguyen_nhan_va_phieu():
    g = {"id": "nhom-1", "status": eg.OPEN, "cases": [1, 2], "cause": None, "ticket": None}
    assert eg.stage(g) == "đang gom ca"
    g3 = {**g, "cases": [1, 2, 3]}
    assert eg.stage(g3) == "chờ chẩn đoán"
    assert eg.stage({**g3, "cause": {"confirmed": False}}) == "chờ xác nhận nguyên nhân"
    assert eg.stage({**g3, "cause": {"confirmed": True}}) == "chờ viết phiếu sửa"
    rejected = {**g3, "cause": {"confirmed": True}, "ticket": {"status": "bác", "cases_at_reject": 3}}
    assert eg.stage(rejected) == "phiếu bị bác, chờ thêm ca"
    assert eg.stage({**rejected, "cases": [1, 2, 3, 4, 5, 6]}) == "chờ viết phiếu sửa"
    assert eg.stage(g3, watching={"nhom-1"}) == "đang theo dõi bản sửa"


def test_nap_nhom_khoi_dau_khong_nap_trung():
    rows = [{"name": "Báo kết quả khó hiểu", "description": "Thiếu ca cụ thể", "cases": ["x-1", "x-2"]},
            {"name": "Việc nghiệp vụ", "status": eg.CLOSED, "note": "không phải lỗi harness"}]
    ledger = eg.seed({"groups": [], "unsorted": []}, rows, "2026-12-23")
    assert [len(g["cases"]) for g in ledger["groups"]] == [2, 0] and ledger["groups"][1]["status"] == eg.CLOSED
    assert eg.seed(ledger, rows, "2026-12-24") == ledger


def test_so_nhom_loi_hong_thi_nem_loi_khong_doc_thanh_so_rong(tmp_path):
    import pytest
    assert eg.load(tmp_path / "chua-co.json") == {"groups": [], "unsorted": [], "dropped": []}
    broken = tmp_path / "hong.json"
    broken.write_text('{"groups": [', encoding="utf-8")
    with pytest.raises(ValueError):
        eg.load(broken)
