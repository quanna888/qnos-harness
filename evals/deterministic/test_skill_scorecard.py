"""Bài kiểm bảng điểm từng skill (llmops/skill_scorecard.py).

Bảng điểm nối tín hiệu với bốn luật ra quyết định ở mục "Tầng tự cải tiến" của
bản thiết kế sáu tầng (vault: tasks/to-chuc-harness-sau-tang/assets/thiet-ke-sau-tang.md).
"""
from __future__ import annotations

from llmops import skill_scorecard as sc

SKILLS = {"write-document", "track-signals", "review-c-file", "research-technology"}


def _bai(hoat_dong="", cau_phan="", tieu_de="x", ngay="2026-12-12", tang=""):
    return {"title": tieu_de, "date": ngay, "fix_target": cau_phan, "layer": tang,
            "activity": sc.parse_activity(hoat_dong)}


SINH = {"write-document": "2026-12-11", "track-signals": "2026-07-23",
        "review-c-file": "2026-07-23", "research-technology": "2026-07-22"}
TODAY = "2026-12-14"


def test_ten_cu_doi_ve_ten_moi():
    assert sc.canonical("review-document") == "review-c-file"
    assert sc.canonical("write-report") == "write-document"
    assert sc.canonical("write-document") == "write-document"


def test_dem_luot_bat_chi_tinh_skill_cua_harness_va_gop_ten_cu():
    turns = [{"ts": "2026-12-01T01:00:00Z", "skills": ["review-document", "eli5:eli5"]},
             {"ts": "2026-12-03T01:00:00Z", "skills": ["review-c-file"]}]
    kq = sc.count_triggers(turns, SKILLS)
    assert kq == {"review-c-file": {"turns": 2, "last": "2026-12-03T01:00:00Z"}}


def test_dem_lan_chay_do_thi_va_lan_khong_xong():
    ev = [{"event": "start", "run_id": "a", "skill": "track-signals"},
          {"event": "end", "run_id": "a", "status": "ok"},
          {"event": "start", "run_id": "b", "skill": "track-signals"},
          {"event": "end", "run_id": "b", "status": "failed"},
          {"event": "start", "run_id": "c", "skill": "write-document"}]
    kq = sc.count_runs(ev)
    assert kq["track-signals"] == {"runs": 2, "not_ok": 1}
    assert kq["write-document"] == {"runs": 1, "not_ok": 1}


def test_luat_nang_cap_khi_hai_bai_hoc_cung_mot_nut():
    bai = [_bai("Tạo mới — write-document/check-numbers"),
           _bai("Tạo mới — write-document/check-numbers"),
           _bai("Tạo mới — write-document/state-purpose")]
    de_xuat = sc.propose(sc.lesson_signals(bai, SKILLS, SINH), {}, {}, SKILLS, span_days=10)
    nang_cap = [d for d in de_xuat if d["rule"] == "upgrade"]
    assert [d["target"] for d in nang_cap] == ["write-document/check-numbers"]


def test_bai_hoc_co_truoc_khi_do_thi_ra_doi_khong_tinh_cho_nut():
    bai = [_bai("Tạo mới — write-document/check-numbers", ngay="2026-11-25"),
           _bai("Tạo mới — write-document/check-numbers", ngay="2026-12-12")]
    de_xuat = sc.propose(sc.lesson_signals(bai, SKILLS, SINH), {}, {}, SKILLS, span_days=10)
    assert not any(d["rule"] == "upgrade" for d in de_xuat)


def test_luat_nang_cap_tinh_ca_bai_hoc_chi_ghi_ten_skill_o_cau_phan_phai_sua():
    bai = [_bai(cau_phan="Điều khiển — skill `write-tech-research`; Ngữ cảnh"),
           _bai(cau_phan="Hành động — skill `research-technology`, bước 2")]
    de_xuat = sc.propose(sc.lesson_signals(bai, SKILLS, SINH), {}, {}, SKILLS, span_days=10)
    assert ("upgrade", "research-technology") in {(d["rule"], d["target"]) for d in de_xuat}


def test_luat_doi_quy_trinh_khi_hai_bai_hoc_dieu_khien_cung_hoat_dong():
    bai = [_bai("Nghiên cứu", "Điều khiển — thứ tự bước", tang="Quy trình"),
           _bai("Nghiên cứu", "Điều khiển — điểm dừng", tang="Quy trình mẫu"),
           _bai("Tạo mới", "Điều khiển — nội dung skill"),
           _bai("Tạo mới", "Điều khiển — nội dung skill"),
           _bai("chung", "x", tang="Quy trình"),
           _bai("chung", "y", tang="Quy trình")]
    de_xuat = sc.propose(sc.lesson_signals(bai, SKILLS, SINH), {}, {}, SKILLS, span_days=10)
    doi = [d["target"] for d in de_xuat if d["rule"] == "change-workflow"]
    assert doi == ["Nghiên cứu"]


def test_luat_bat_sai_khi_hai_bai_hoc_tro_vao_description():
    bai = [_bai(cau_phan="Ngữ cảnh — `description` của skill `review-c-file`"),
           _bai(cau_phan="Ngữ cảnh — `description` của skill `write-document`")]
    de_xuat = sc.propose(sc.lesson_signals(bai, SKILLS, SINH), {}, {}, SKILLS, span_days=10)
    assert any(d["rule"] == "add-router" for d in de_xuat)


def test_luat_xoa_chi_chay_khi_du_mot_quy_du_lieu():
    thieu = sc.propose(sc.lesson_signals([], SKILLS, SINH), {}, {}, SKILLS, span_days=52)
    assert not any(d["rule"] == "retire" for d in thieu)


def test_luat_xoa_bo_qua_skill_moi_sinh_va_skill_chay_qua_workflow():
    du = sc.propose(sc.lesson_signals([], SKILLS, SINH), {}, {}, SKILLS, span_days=95,
                    born=SINH, today=TODAY, in_workflow={"track-signals"})
    assert {d["target"] for d in du if d["rule"] == "retire"} == {"review-c-file", "research-technology"}


def test_bao_cao_noi_ro_khi_chua_du_quy_du_lieu():
    lines = sc.render([], {}, {}, sc.lesson_signals([], SKILLS, SINH), SKILLS, span_days=52)
    assert any("52 ngày" in ln and "chưa xét luật xóa" in ln for ln in lines)


def test_so_ngay_phu_nhan_thoi_diem_khong_mui_gio():
    # Ca đêm truyền datetime.now() không múi giờ; vết lượt ghi giờ UTC có "Z".
    # Đêm 15/12/2026 hai bảng điểm hỏng vì trừ hai loại giờ này.
    from datetime import datetime
    from llmops.skill_scorecard import _span_days
    assert _span_days([{"ts": "2026-12-01T00:00:00Z"}], datetime(2026, 12, 15, 2, 17)) == 13
