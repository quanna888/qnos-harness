"""Chẩn đoán theo nhóm: bảng mắt xích có đối chứng, khuôn kết luận, trần hàng chờ phiếu sửa."""
from datetime import datetime, timezone

from llmops import diagnosis as dg
from llmops import error_groups as eg
from llmops import signals

NOW = datetime(2026, 12, 23, tzinfo=timezone.utc)
TYPE = {"activity": "Tạo mới", "product": "file", "skill": "write-document", "no_graph": False}


def _job(jid, verdict, session="s1", **kw):
    turn = {"violations": [{"kind": "luật chưa nạp"}], "hook_blocks": [{"hook": "check_reply"}], "loaded": ["a.md"]}
    return {"id": jid, "title": "Viết báo cáo tháng", "sessions": [session], "skills": ["write-document"],
            "files": ["/v/a.md"], "commits": 1, "n_turns": 3, "type": TYPE, "verdict": verdict, "started": jid,
            "signals": [{"kind": "dấu #sua"}] if verdict == signals.FAIL else [],
            "requests": [{"turns": [turn]}], **kw}


def _group(n=3, **kw):
    cases = [{"id": f"c{i}", "job": f"f-{i}", "at": "2026-12-20", "text": "Claude báo số chưa kiểm"} for i in range(n)]
    return {"id": "nhom-1", "name": "Báo số chưa kiểm", "description": "", "status": eg.OPEN, "cases": cases,
            "cause": None, "ticket": None, **kw}


def test_lan_chay_do_thi_gom_theo_phien():
    events = [{"event": "start", "run_id": "r1", "session": "s1", "skill": "write-document"},
              {"event": "step", "run_id": "r1", "node": "goal"}, {"event": "step", "run_id": "r1", "node": "draft"},
              {"event": "step", "run_id": "r2", "node": "x"}]
    assert dg.runs_by_session(events) == {"s1": [{"session": "s1", "skill": "write-document", "nodes": ["goal", "draft"]}]}


def test_mot_viec_trai_ra_tam_mat_xich():
    row = dg.link_row(_job("f-0", signals.FAIL), {"s1": [{"skill": "write-document", "nodes": ["goal", "draft"]}]})
    assert row[dg.LINKS[1]] == "write-document" and row[dg.LINKS[2]] == "write-document: goal → draft"
    assert "1 lần luật chưa nạp" in row[dg.LINKS[4]] and "hook check_reply chặn 1 lần" in row[dg.LINKS[5]]
    assert row[dg.LINKS[7]].startswith(signals.FAIL)
    assert len([k for k in row if k in dg.LINKS]) == 8


def test_bang_gom_ca_hong_va_viec_dat_cung_loai():
    jobs = [_job("f-0", signals.FAIL), _job("f-1", signals.FAIL), _job("p-1", signals.PASS),
            _job("p-2", signals.PASS, type={**TYPE, "activity": "Nghiên cứu"})]
    table = dg.build_table(_group(), jobs, {})
    assert [r["viec"] for r in table["hong"]] == ["f-0", "f-1", "f-2"] and "ghi_chu" in table["hong"][2]
    assert [r["viec"] for r in table["dat"]] == ["p-1"] and table["loai_viec"] == "Tạo mới · file"


def test_ket_luan_phai_dung_khuon_va_la_take_cho_toi_khi_xac_nhan():
    good = '{"loai": "lỗi harness", "mat_xich": 3, "co_doi_chung": true, "bang_chung": "3 trên 3", "nguyen_nhan": "Đồ thị không có bước kiểm số."}'
    cause = dg.parse_cause(good, True, "now")
    assert cause["link"] == 3 and cause["confirmed"] is False and cause["has_control"]
    assert dg.parse_cause(good, False, "now")["has_control"] is False
    assert dg.parse_cause('{"loai": "máy soát không bắt", "nguyen_nhan": "x"}', True, "now") is None
    assert dg.parse_cause("không phải json", True, "now") is None


def test_phieu_sua_xep_cach_chua_theo_thang_chua():
    out = ('{"cach_chua": [{"bac": "lời dặn", "lam_gi": "thêm câu", "duoc": "nhanh", "mat": "dễ quên"},'
           ' {"bac": "cấu trúc", "lam_gi": "thêm bước", "duoc": "chắc", "mat": "tốn công"}, {"bac": "lạ"}], "khuyen_nghi": 0}')
    ticket = dg.parse_ticket(out, 3, "now")
    assert [r["rung"] for r in ticket["remedies"]] == ["cấu trúc", "lời dặn"] and ticket["status"] == "chờ"
    assert dg.parse_ticket('{"cach_chua": []}', 3, "now") is None


def test_hang_cho_du_tran_thi_khong_viet_phieu_moi():
    confirmed = {"confirmed": True, "statement": "x"}
    pending = [_group(id=f"p{i}", cause=confirmed, ticket={"status": "chờ"}) for i in range(dg.MAX_TICKETS)]
    waiting = _group(id="w", cause=confirmed)
    fresh = [_group(id=f"d{i}") for i in range(5)]
    to_diagnose, to_ticket = dg.plan({"groups": pending + [waiting] + fresh, "unsorted": []}, NOW)
    assert len(to_diagnose) == dg.MAX_DIAGNOSES and to_ticket == []
    _, to_ticket = dg.plan({"groups": pending[:1] + [waiting], "unsorted": []}, NOW)
    assert to_ticket == ["w"]


def test_nhom_chua_du_ca_thi_khong_chan_doan():
    assert dg.plan({"groups": [_group(n=2)], "unsorted": []}, NOW) == ([], [])


def test_lua_chon_ghi_trong_luc_goi_model_khong_bi_ghi_de(monkeypatch):
    # Chẩn đoán gọi model nhiều phút; Giám đốc ghi phiếu tuần trong lúc đó thì sổ phải giữ lựa chọn ấy.
    from datetime import datetime, timezone
    cases = [{"id": f"j{i}|x", "job": f"j{i}", "at": "2026-12-20", "text": "x"} for i in range(3)]
    disk = {"groups": [{"id": "nhom-1", "name": "a", "description": "", "status": eg.OPEN, "cases": cases, "cause": None,
                        "ticket": None}], "unsorted": [{"id": "c9"}], "dropped": []}
    saved = {}
    monkeypatch.setattr(eg, "load", lambda *a: disk)
    monkeypatch.setattr(eg, "save", lambda ledger, *a: saved.update(ledger))
    monkeypatch.setattr(dg.jobs_mod, "load", lambda *a: [])

    def slow_model(prompt):
        disk["unsorted"], disk["dropped"] = [], ["c9"]            # Giám đốc bấm bỏ ca c9 giữa chừng
        return '{"loai": "lỗi harness", "mat_xich": 3, "bang_chung": "3 trên 3", "nguyen_nhan": "Đồ thị thiếu bước"}'

    stats = dg.run(datetime(2026, 12, 23, tzinfo=timezone.utc), call_fn=slow_model)
    assert stats["chan_doan"] == 1 and saved["groups"][0]["cause"]["statement"] == "Đồ thị thiếu bước"
    assert saved["unsorted"] == [] and saved["dropped"] == ["c9"]
