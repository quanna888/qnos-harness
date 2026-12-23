"""Bộ đề cho ca đêm tất định (hạng mục 2 ticket Nhịp bảo trì đêm) — các hàm
thuần: marker idempotent, đường file báo cáo theo tháng journal, thân báo cáo
máy-sinh, và hàng rào cấu trúc manifest cho hook chạy bù."""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.night_shift import should_run, report_path, write_report

REPO = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 8, 2, 2, 17)


# ------------------------------------------------------------ marker idempotent

def test_chua_co_marker_thi_chay():
    assert should_run(NOW, None) is True


def test_marker_hom_nay_thi_khong_chay_lai():
    assert should_run(NOW, {"date": "2026-08-02"}) is False


def test_marker_hom_qua_thi_chay_bu():
    assert should_run(NOW, {"date": "2026-08-01"}) is True


def test_marker_hong_thi_van_chay():
    assert should_run(NOW, {"wrong_key": 1}) is True


# ------------------------------------------------------------- đường báo cáo

def test_duong_bao_cao_theo_thang_journal():
    p = report_path(NOW)
    assert p.name == "(C) 2026-08-02 — Ca đêm harness.md"
    assert p.parent.name == "08 August"
    assert p.parent.parent.name == "2026 Journals"
    assert p.parts[-4] == "01 Journals"


# ------------------------------------------------------------- thân báo cáo

def test_bao_cao_la_file_may_sinh_va_du_muc():
    text = write_report(
        NOW,
        steps={"gom vết + chấm": "0 — xong", "chưng vòng học": "0 — xong",
              "lint toàn vault": "2 file lỗi"},
        red_flags=["lượt 2026-08-01 21:05 — vi phạm tra-trước-viết",
               "(C) x.md — 3 lỗi lint"],
        stats={"turns_24h": 5, "turns_violating": 1, "lint_failed_files": 2},
    )
    assert "do_not_edit: true" in text
    assert "generated_from: qnos-harness/llmops/night_shift.py" in text
    assert "# Ca đêm harness — 2026-08-02" in text
    assert "## Cờ đỏ cần Giám đốc" in text
    assert "vi phạm tra-trước-viết" in text
    assert "## Điểm mù" in text


def test_bao_cao_co_muc_diem_mu_khi_truyen_vao():
    text = write_report(NOW, steps={}, red_flags=[], stats={},
                        blind_spots=["[liên kết gãy] (C) x.md — trỏ [[y]] — không tồn tại"])
    assert "[liên kết gãy] (C) x.md" in text


def test_bao_cao_khong_co_do_ghi_sach():
    text = write_report(NOW, steps={"lint toàn vault": "0 file lỗi"},
                        red_flags=[], stats={})
    assert "SẠCH" in text


# ------------------------------------------------- hàng rào cấu trúc manifest

def test_manifest_co_hook_chay_bu_va_script_ton_tai():
    data = json.loads((REPO / "manifests" / "hooks.json").read_text(encoding="utf-8"))
    hook = next((h for h in data["hooks"] if h["id"] == "catch-up-night-shift"), None)
    assert hook is not None, "manifest thiếu hook catch-up-night-shift"
    assert hook["event"] == "SessionStart"
    assert (REPO / "hooks" / hook["script"]).exists()


def test_plist_ca_dem_dung_khoa_bat_buoc():
    text = (REPO / "workflows" / "com.qnos.night-shift.plist").read_text(encoding="utf-8")
    for key in ("com.qnos.night-shift", "RunAtLoad", "StartCalendarInterval",
                 "llmops.night_shift", "/opt/homebrew/bin/python3"):
        assert key in text, f"plist thiếu {key}"


# ------------------------------------------------- bước dựng dashboard trong ca

def _chay_ca_dem(monkeypatch, tmp_path, env=None, ontology=None):
    """Chạy main() với mọi việc nặng bị chặn; trả về danh sách (module, env) đã gọi."""
    from llmops import night_shift

    calls: list[tuple[list[str], dict]] = []

    def fake_module(mod_args, env_extra=None):
        calls.append((mod_args, dict(env_extra or {})))
        return "exit 0 — giả lập"

    monkeypatch.setattr(night_shift, "_chay_module", fake_module)
    monkeypatch.setattr(night_shift, "_lint_whole_vault", lambda: ("0 file lỗi", []))
    monkeypatch.setattr(night_shift, "_red_flags_from_trace", lambda now, turns=None: [])
    monkeypatch.setattr(night_shift, "turns_in_window", lambda now: [])
    # Hai máy này đọc/ghi vault và traces thật — chặn để bộ đề không đụng dữ liệu sống
    monkeypatch.setattr("llmops.blind_spots.scan", lambda now: [])
    monkeypatch.setattr("llmops.maturity_scale.run", lambda now: ({}, [], []))
    monkeypatch.setattr("llmops.skill_corrections.run", lambda now: [])  # không đọc transcript thật, không gọi model
    monkeypatch.setattr("llmops.ontology_health.run", ontology or (lambda now: ([], "giả lập")))
    monkeypatch.setattr(night_shift, "MARKER_FILE", tmp_path / "marker.json")
    monkeypatch.setattr(night_shift, "TRACES_DIR", tmp_path)
    monkeypatch.setattr(night_shift, "report_path", lambda now: tmp_path / "report.md")
    monkeypatch.setattr(sys, "argv", ["night_shift"])
    for k, v in (env or {}).items():
        monkeypatch.setenv(k, v)
    night_shift.main()
    return calls


def test_ca_dem_dung_dashboard_ngay_sau_khi_gom_vet(monkeypatch, tmp_path):
    """Ca đêm phải tự dựng lại HTML — nếu không, trang mở bằng file:// đứng im
    dù vết vẫn tươi (ca đã trả giá: dashboard cũ hơn vết một ngày)."""
    calls = _chay_ca_dem(monkeypatch, tmp_path)
    modules = [c[0][0] for c in calls]
    assert "llmops.dashboard" in modules, "ca đêm không dựng lại dashboard"
    assert modules.index("llmops.dashboard") == modules.index("llmops.turn_traces") + 1


def test_dashboard_trong_ca_dem_sinh_recap_moi():
    """_chay_module ép QNOS_RECAP=0 cho mọi bước; bước dashboard phải ghi đè lại,
    không thì phiên mới không bao giờ có recap."""
    from llmops import night_shift

    text = (REPO / "llmops" / "night_shift.py").read_text(encoding="utf-8")
    assert '{"QNOS_RECAP": "1"}' in text
    assert "env_extra" in text and callable(night_shift._chay_module)


def test_tat_qnos_night_llm_thi_dashboard_van_dung_bang_cache(monkeypatch, tmp_path):
    """QNOS_NIGHT_LLM=0 tắt token, KHÔNG tắt việc dựng trang."""
    calls = _chay_ca_dem(monkeypatch, tmp_path, {"QNOS_NIGHT_LLM": "0"})
    dashboard = next(c for c in calls if c[0][0] == "llmops.dashboard")
    assert dashboard[1].get("QNOS_JUDGE") == "0"
    assert dashboard[1].get("QNOS_RECAP") != "1"
    assert not any(c[0][0] == "llmops.distill_transcript" for c in calls)


def test_may_kiem_ontology_hong_khong_lam_sap_ca_dem(monkeypatch, tmp_path):
    def broken(now):
        raise RuntimeError("thiếu .venv")
    _chay_ca_dem(monkeypatch, tmp_path, ontology=broken)
    assert "lỗi: thiếu .venv" in (tmp_path / "report.md").read_text(encoding="utf-8")


def _turn_gate(target, missing, session="p1", stt=1):
    return {"session": session, "seq": stt,
            "gate": [{"verdict": "violations", "target": target, "missing": [missing]}]}


def test_luat_violations_lap_moi_thanh_co_do():
    """Vi phạm một lần chưa thành nếp; lặp từ 2 lượt mới báo cho Giám đốc."""
    from llmops import night_shift

    one_time = night_shift._repeated_rule_violations([_turn_gate("06 Ontology/", "_registry.md")])
    assert one_time == []

    repeated = night_shift._repeated_rule_violations([
        _turn_gate("06 Ontology/", "_registry.md", stt=1),
        _turn_gate("06 Ontology/", "_registry.md", stt=2),
    ])
    assert len(repeated) == 1
    assert "06 Ontology/" in repeated[0] and "_registry.md" in repeated[0]
    assert "2 lượt" in repeated[0]


def test_co_do_gom_ca_luat_violations_lap():
    """Cờ đỏ trong báo cáo phải gộp cả vi phạm luật tra-trước-viết lặp."""
    from llmops import night_shift

    assert "_repeated_rule_violations(" in (REPO / "llmops" / "night_shift.py").read_text(encoding="utf-8")
    assert callable(night_shift._repeated_rule_violations)


def test_dem_theo_luot_khong_dem_theo_file_ghi():
    """Một lượt ghi ba file thiếu cùng nguồn = MỘT lần quên, không phải ba."""
    from llmops import night_shift

    three_files_one_turn = [{
        "session": "p1", "seq": 1,
        "gate": [{"verdict": "violations", "target": "(C) *", "missing": ["chuan.md"]}] * 3,
    }]
    assert night_shift._repeated_rule_violations(three_files_one_turn) == []

    two_turns = [
        {"session": "p1", "seq": 1,
         "gate": [{"verdict": "violations", "target": "(C) *", "missing": ["chuan.md"]}] * 3},
        {"session": "p1", "seq": 2,
         "gate": [{"verdict": "violations", "target": "(C) *", "missing": ["chuan.md"]}]},
    ]
    ra = night_shift._repeated_rule_violations(two_turns)
    assert len(ra) == 1 and "2 lượt" in ra[0]


def test_bao_cao_sang_co_muc_bang_diem_tung_skill():
    from datetime import datetime
    from llmops.night_shift import write_report
    body = write_report(datetime(2026, 12, 14, 3, 0), {"x": "ok"}, [], {}, [], None, None,
                        ["- Nâng cấp skill: `write-document`"])
    assert "## Bảng điểm từng skill" in body and "`write-document`" in body
    assert "## Bảng điểm từng skill" not in write_report(datetime(2026, 12, 14, 3, 0), {}, [], {})


def test_bao_cao_sang_co_muc_bang_diem_tung_file_luat():
    from datetime import datetime
    from llmops.night_shift import write_report
    body = write_report(datetime(2026, 12, 14, 3, 0), {"x": "ok"}, [], {}, [], None, None, None,
                        rule_lines=["- Chuyển sang nạp theo điều kiện: `common/testing.md`"])
    assert "## Bảng điểm từng file luật" in body and "`common/testing.md`" in body
    assert "## Bảng điểm từng file luật" not in write_report(datetime(2026, 12, 14, 3, 0), {}, [], {})


def test_lint_vault_dem_tham_chieu_tran_ma_khong_tinh_thanh_loi(tmp_path, monkeypatch):
    """Phép kiểm 15 và 16 chạy ở chế độ đếm trong ca đêm: số đếm vào dòng kết quả,
    không vào danh sách file lỗi (không chặn, không thành cờ đỏ)."""
    from llmops import night_shift
    f = tmp_path / "(C) Mẫu.md"
    f.write_text("---\nobjective: \"mẫu\"\nstatus: nháp\nloai: so-song\n---\n\n"
                 "Xem ADR-12 để biết thêm.\n\n"
                 "Việc này đã chốt (xem ticket 3 trong kho wayfinder).\n", encoding="utf-8")
    monkeypatch.setattr(night_shift, "VAULT_QN_OS", tmp_path)
    base = night_shift.lint(str(f))
    tong = night_shift.lint(str(f), quet_tham_chieu=True)
    so_dem = len(tong) - len(base)
    assert so_dem >= 2, "file mẫu phải có ít nhất một lỗi mỗi phép kiểm"
    ket_qua, loi = night_shift._lint_whole_vault()
    assert "tham chiếu" in ket_qua and str(so_dem) in ket_qua
    assert len(loi) == (1 if base else 0)
