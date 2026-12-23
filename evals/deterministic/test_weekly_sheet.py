"""Trang phiếu tuần: gom mục chờ quyết, dựng trang, ghi lựa chọn của Giám đốc vào các sổ."""
from datetime import datetime, timezone

import pytest

from llmops import error_groups as eg
from llmops import signals
from llmops import weekly_sheet as ws

NOW = datetime(2026, 12, 23, 8, tzinfo=timezone.utc)
TICKET = {"status": "chờ", "recommended": 0, "chosen": None,
          "remedies": [{"rung": "cấu trúc", "what": "thêm bước kiểm số", "gain": "chắc", "loss": "tốn công"},
                       {"rung": "lời dặn", "what": "thêm câu vào luật", "gain": "nhanh", "loss": "dễ quên"}]}
CAUSE = {"kind": "lỗi harness", "link": 3, "has_control": True, "evidence": "3 trên 3", "statement": "Đồ thị thiếu bước kiểm số.",
         "confirmed": False}


def _group(gid, **kw):
    return {"id": gid, "name": f"Nhóm {gid}", "description": "", "status": eg.OPEN, "note": "",
            "cases": [{"id": f"{gid}-c{i}", "job": "x", "at": "2026-12-20", "text": "t"} for i in range(3)],
            "cause": None, "ticket": None, **kw}


def _ledger():
    return {"groups": [_group("nhom-1", cause=CAUSE), _group("nhom-2", cause={**CAUSE, "confirmed": True}, ticket=TICKET)],
            "unsorted": [{"id": "j-1|x", "job": "j-1", "at": "2026-12-22", "text": "Claude <b>bỏ</b> bước tra nguồn",
                          "source": "dấu #sua", "type": "Tạo mới · file"}]}


def _jobs():
    turns = [{"seq": 1, "at": "2026-12-22T08:00:00Z", "prompt": "Viết báo cáo", "reply": "Đây là báo cáo"},
             {"seq": 2, "at": "2026-12-22T08:05:00Z", "prompt": "Số này sai", "reply": "Đã sửa", "step_key": "k1"}]
    sig = [{"kind": "câu sửa do model nhận", "grader": signals.AI, "at": "2026-12-22T08:05:00Z", "item": "s:k1", "text": "báo số sai"}]
    return [{"id": "j-1", "title": "Viết báo cáo", "started": "2026-12-22T08:00:00+00:00", "verdict": signals.SUSPECT,
             "signals": sig, "type": {"activity": "Tạo mới", "product": "file"}, "requests": [{"turns": turns}]},
            {"id": "j-2", "title": "Việc đạt", "started": "2026-12-21T08:00:00+00:00", "verdict": signals.PASS, "signals": [],
             "type": {"activity": "Tạo mới", "product": "file"}, "requests": []}]


def _data():
    return ws.build_data(_jobs(), _ledger(), [], [], NOW)


def test_trang_gom_du_bon_loai_muc_va_danh_so():
    data = _data()
    assert [(i["n"], i["kind"]) for i in data["items"]] == [(1, "soat"), (2, "ca"), (3, "nguyen_nhan"), (4, "phieu_sua")]
    assert data["sheet"] == "2026-W52" and data["pass_rates"][0] == {"type": "Tạo mới · file", "passed": 1, "n": 1, "prev_passed": 0, "prev_n": 0}


def test_trang_html_thoat_ky_tu_va_co_nut_gom_cau_lenh():
    page = ws.render(_data())
    assert "&lt;b&gt;bỏ&lt;/b&gt;" in page and "<b>bỏ</b>" not in page
    assert "Gom câu lệnh" in page and 'name="i4" value="chon:1"' in page and "(khuyến nghị)" in page


def test_doc_cau_lenh_giam_doc_gui():
    sheet, choices = ws.parse_command("Ghi phiếu tuần 2026-W52: 1=dung; 2=nhom:nhom-1; 4=bac đã có luật này rồi")
    assert sheet == "2026-W52" and choices == {1: ("dung", ""), 2: ("nhom:nhom-1", ""), 4: ("bac", "đã có luật này rồi")}


def test_ghi_lua_chon_vao_so_soat_va_so_nhom_loi():
    data, ledger = _data(), _ledger()
    reviews, out, notes = ws.apply("Ghi phiếu tuần 2026-W52/23080000: 1=dung; 2=mo; 3=dung; 4=chon:1", data, [], ledger, "now")
    assert reviews == [{"sheet": "2026-W52", "item": "s:k1", "verdict": "dung", "at": "now"}]
    assert out["unsorted"] == [] and out["groups"][2]["cases"][0]["id"] == "j-1|x"
    assert out["groups"][0]["cause"]["confirmed"] is True
    assert out["groups"][1]["ticket"]["status"] == "duyệt" and out["groups"][1]["ticket"]["chosen"] == 1
    assert len(notes) == 4 and ledger["groups"][0]["cause"]["confirmed"] is False


def test_bac_phieu_ghi_ly_do_va_so_ca_luc_bac():
    _, out, _ = ws.apply("Ghi phiếu tuần 2026-W52/23080000: 3=nham; 4=bac đã có luật này rồi", _data(), [], _ledger(), "now")
    assert out["groups"][1]["ticket"]["reason"] == "đã có luật này rồi" and out["groups"][1]["ticket"]["cases_at_reject"] == 3
    assert eg.stage(out["groups"][1]) == "phiếu bị bác, chờ thêm ca"
    assert out["groups"][0]["cause"] is None and eg.stage(out["groups"][0]) == "nguyên nhân bị bác, chờ thêm ca"


def test_cau_lenh_cua_phieu_khac_thi_tu_choi():
    with pytest.raises(ValueError):
        ws.apply("Ghi phiếu tuần 2026-W51: 1=dung", _data(), [], _ledger(), "now")
    _, _, notes = ws.apply("Ghi phiếu tuần 2026-W52/23080000: 9=dung; 1=chon:0", _data(), [], _ledger(), "now")
    assert "không hợp" in notes[0] and "không có trên phiếu" in notes[1]


def test_dong_mo_phien_chi_in_khi_co_viec_cho():
    line = ws.status_line(_data(), ["ca đêm hỏng ở bước gom hồ sơ việc"])
    assert line.startswith("LLMops: 1 cờ đỏ") and "1 phiếu sửa" in line and "1 cặp chờ soát" in line
    empty = ws.build_data([], {"groups": [], "unsorted": []}, [], [], NOW)
    assert ws.status_line(empty, []) == ""


def test_cau_lenh_cua_lan_dung_cu_thi_tu_choi():
    # Trang dựng lại trong tuần đánh số mục lại: câu lệnh bấm từ trang cũ không được ghi vào mục mới.
    with pytest.raises(ValueError):
        ws.apply("Ghi phiếu tuần 2026-W52/22080000: 1=dung", _data(), [], _ledger(), "now")
    with pytest.raises(ValueError):
        ws.apply("Ghi phiếu tuần 2026-W52: 1=dung", _data(), [], _ledger(), "now")


def test_ma_phieu_theo_gio_may_giong_nhau_o_ca_dem_va_luc_dung_trang():
    local = datetime(2026, 12, 21, 2, 17)                      # thứ Hai 02:17 giờ máy, ca đêm truyền giờ không múi
    assert ws.sheet_id(local) == ws.sheet_id(local.astimezone(timezone.utc)) == "2026-W52"


def test_ca_da_bam_bo_khong_quay_lai_dem_sau():
    _, out, _ = ws.apply("Ghi phiếu tuần 2026-W52/23080000: 2=bo", _data(), [], _ledger(), "now")
    case = _ledger()["unsorted"][0]
    assert out["unsorted"] == [] and out["dropped"] == [case["id"]]
    again, stats = eg.absorb(out, [case])
    assert stats["ca_moi"] == 0 and again["unsorted"] == []
