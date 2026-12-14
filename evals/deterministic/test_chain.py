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
