"""Dữ liệu cho máy dò chuỗi toàn trình: phiên của lần chạy skill, bộ luật có hiệu lực, độ tươi của nhật ký lượt."""
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from llmops import chain  # noqa: E402
from llmops.night_shift import trace_lag_flags  # noqa: E402

RUN_LOGS = sorted((REPO / "skills").glob("*/scripts/skill_run_log.py"))


@pytest.mark.parametrize("path", RUN_LOGS, ids=lambda p: p.parts[-3])
def test_so_chay_tu_ghi_ma_phien_khi_khong_truyen(path, tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(f"srl_{path.parts[-3]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    so = tmp_path / "runs.jsonl"
    monkeypatch.setenv("QNOS_SKILL_RUNS", str(so))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "phien-x")
    assert mod.main(["start", "--skill", "write-document"]) == 0
    assert json.loads(so.read_text(encoding="utf-8"))["session"] == "phien-x"


def test_bo_luat_co_hieu_luc_lay_lan_phat_hanh_gan_nhat_truoc_luot():
    releases = [{"at": "2026-12-14T09:03:24+00:00", "commit": "aaa"},
                {"at": "2026-12-14T11:00:00+00:00", "commit": "bbb"}]
    files = {"aaa": {"common/testing.md": "# T\n", "python/testing.md": "---\npaths:\n  - \"**/*.py\"\n---\n"},
             "bbb": {"common/behavior.md": "# B\n"}}
    got = chain.rules_in_effect("2026-12-14T10:00:00.000Z", releases, files.get)
    assert got == {"commit": "aaa", "always": ["common/testing.md"],
                   "conditional": ["python/testing.md"]}


def test_luot_truoc_moi_lan_phat_hanh_thi_chua_co_ban_luat():
    releases = [{"at": "2026-12-14T09:03:24+00:00", "commit": "aaa"}]
    assert chain.rules_in_effect("2026-12-01T00:00:00Z", releases, lambda c: {}) is None


def test_lan_chay_skill_gom_theo_phien():
    events = [{"event": "start", "run_id": "R1", "skill": "write-document", "session": "S1"},
              {"event": "step", "run_id": "R1", "node": "load-type-package", "branch": "ops-report"},
              {"event": "start", "run_id": "R2", "skill": "track-signals", "session": None}]
    got = chain.runs_by_session(events)
    assert got == {"S1": [{"run_id": "R1", "skill": "write-document",
                           "steps": [{"node": "load-type-package", "branch": "ops-report"}]}]}


def test_ca_dem_bao_co_do_khi_nhat_ky_luot_cu():
    now = datetime(2026, 12, 14, 3, 0, tzinfo=timezone.utc)
    assert len(trace_lag_flags("2026-12-11T11:44:59.992Z", now)) == 1
    assert trace_lag_flags("2026-12-14T01:00:00Z", now) == []
    assert len(trace_lag_flags(None, now)) == 1


# ---------- máy dò chuỗi: chọn việc bị sửa, ghép bài học, hàng chờ phiếu ----------

def _ep(eid, phan_hoi, started="2026-12-14T10:00:00Z", ended="2026-12-14T11:00:00Z"):
    return {"id": eid, "title": "t", "started": started, "ended": ended, "sessions": ["S1"],
            "skills": [], "files": [], "n_corrections": 1,
            "candidates": [{"kind": "sua", "turn": 2, "de": "x", "mau_truot": "a",
                            "phan_hoi": phan_hoi, "mau_dat": "b"}]}


def test_chi_lay_viec_co_cau_sua_that_bo_dong_he_thong():
    eps = [_ep("E1", "thiết kế đang sai rồi"),
           _ep("E2", "<artifact-content-authored-by-others/> The summarized ..."),
           {**_ep("E3", "x"), "candidates": [], "n_corrections": 0}]
    assert [e["id"] for e in chain.corrected_episodes(eps)] == ["E1"]


def test_viec_moi_nhat_dung_truoc():
    eps = [_ep("E1", "sai", ended="2026-12-14T11:00:00Z"),
           _ep("E2", "sai", ended="2026-12-16T11:00:00Z")]
    assert [e["id"] for e in chain.corrected_episodes(eps)] == ["E2", "E1"]


LESSONS = """# Sổ

## 2026-12-13 — Bài cũ hơn

- **Chuyện xảy ra:** a

## 2026-12-14 — Gọi việc theo người nhận

- **Chuyện xảy ra:** b
- **Root cause:** c
"""


def test_bai_hoc_ghep_theo_ngay_cua_viec():
    got = chain.lessons_for(_ep("E1", "sai"), chain.parse_lessons(LESSONS))
    assert [l["title"] for l in got] == ["Gọi việc theo người nhận"]
    assert "Root cause" in got[0]["body"]


def test_hang_cho_khong_mo_lai_phieu_da_co(tmp_path):
    q = tmp_path / "proposals.jsonl"
    chain.enqueue(q, "E1", "# Phiếu")
    chain.enqueue(q, "E1", "# Phiếu khác")
    rows = chain.read_queue(q)
    assert len(rows) == 1 and rows[0]["status"] == "cho-duyet" and rows[0]["markdown"] == "# Phiếu"


def test_ngu_canh_mang_lan_chay_skill_va_bo_luat():
    ep = _ep("E1", "sai")
    runs = {"S1": [{"run_id": "R1", "skill": "write-document",
                    "steps": [{"node": "load-type-package", "branch": "ops-report"}]}]}
    ctx = chain.episode_context(ep, runs, lambda ts: {"commit": "aaa", "always": ["common/testing.md"],
                                                      "conditional": []}, [])
    assert ctx["skill_runs"][0]["steps"][0]["branch"] == "ops-report"
    assert ctx["rules"]["commit"] == "aaa"
    assert ctx["corrections"][0]["phan_hoi"] == "sai"


def test_cat_loi_mo_dau_truoc_tieu_de_phieu():
    assert chain.extract_ticket("Tôi đã đọc file.\n\n### Phiếu: X\nthân") == "### Phiếu: X\nthân"
    assert chain.extract_ticket("không có phiếu") is None


# ---------- gắn vào ca đêm: chỉ dò việc chưa có phiếu, cờ cần soát, phiếu lên đầu báo cáo ----------

def test_bo_viec_da_co_phieu_de_dem_sau_lay_viec_moi():
    eps = [_ep("E1", "sai", ended="2026-12-16T11:00:00Z"), _ep("E2", "sai", ended="2026-12-15T11:00:00Z")]
    assert [e["id"] for e in chain.pick(eps, done={"E1"}, latest=5)] == ["E2"]


def test_moi_phieu_can_soat_khi_may_cham_chua_duoc_tin():
    da_cham = _ep("E2", "sai")
    da_cham["candidates"][0]["dang"] = "kho hieu"
    assert chain.JUDGE_TRUSTED is False and chain.needs_review(da_cham)


def test_can_soat_khi_cau_sua_chi_do_bo_do_tu_khoa_nhan(monkeypatch):
    monkeypatch.setattr(chain, "JUDGE_TRUSTED", True)
    tu_khoa = _ep("E1", "sai")
    tu_khoa["candidates"][0]["dang"] = "tu-khoa"
    da_cham = _ep("E2", "sai")
    da_cham["candidates"][0]["dang"] = "kho hieu"
    assert chain.needs_review(tu_khoa) and chain.needs_review(_ep("E3", "sai"))
    assert not chain.needs_review(da_cham)


def test_hang_cho_ghi_co_can_soat(tmp_path):
    q = tmp_path / "p.jsonl"
    chain.enqueue(q, "E1", "### Phiếu: A", needs_review=True)
    assert chain.read_queue(q)[0]["can_soat"] is True


def test_khoi_phieu_chi_lay_phieu_cho_duyet_va_ghi_can_soat(tmp_path):
    q = tmp_path / "p.jsonl"
    chain.enqueue(q, "E1", "### Phiếu: A", needs_review=True)
    chain.enqueue(q, "E2", "### Phiếu: B")
    rows = chain.read_queue(q)
    rows[1]["status"] = "da-bac"
    text = "\n".join(chain.pending_lines(rows))
    assert "### Phiếu: A" in text and "### Phiếu: B" not in text
    assert "cần soát" in text and "E1" in text
    assert chain.pending_lines([]) == []


def test_bao_cao_sang_dat_phieu_cho_duyet_len_dau():
    from llmops.night_shift import write_report
    now = datetime(2026, 12, 17, 2, 0)
    body = write_report(now, {"a": "b"}, [], {}, proposal_lines=["## Phiếu chờ Giám đốc duyệt", "", "### Phiếu: A"])
    assert body.index("### Phiếu: A") < body.index("## Việc đã làm")


# ---------- ca đêm chạy dưới launchd: phải tìm thấy lệnh claude ----------

def test_lich_ca_dem_khai_path_co_thu_muc_cua_lenh_claude():
    plist = (REPO / "workflows" / "com.qnos.night-shift.plist").read_text(encoding="utf-8")
    assert "<key>PATH</key>" in plist and "__HOME__/.local/bin" in plist
    assert "__HOME__" in (REPO / "Makefile").read_text(encoding="utf-8")


def test_co_do_khi_ca_dem_khong_tim_thay_lenh_claude():
    from llmops.night_shift import model_cli_flags
    assert model_cli_flags(lambda name: None)[0].startswith("Ca đêm không tìm thấy lệnh `claude`")
    assert model_cli_flags(lambda name: "/x/claude") == []
