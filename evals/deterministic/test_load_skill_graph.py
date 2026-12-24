"""Bộ đề cho tools/load_skill_graph_to_neo4j.py: phần dựng nút, cạnh và lần chạy. Không cần thư viện yaml hay neo4j."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location("load_skill_graph_to_neo4j", REPO / "tools" / "load_skill_graph_to_neo4j.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


BODY = {"steps": [
    {"name": "open", "script": "scripts/a.py", "outputs": [{"name": "run_id", "type": "string"}]},
    {"name": "think", "description": " nghĩ ", "inputs": [{"name": "run_id"}]},
    {"name": "close", "depends_on": ["open", "think"], "inputs": [{"name": "khong_ai_sinh"}]},
]}


def test_nap_module_khong_can_thu_vien_ngoai():
    assert _load().LABELS == ("MemorySkill", "MemorySkillNode", "MemoryRun", "MemoryStep")


def test_nut_phan_loai_script_va_phan_doan():
    nodes, _, _ = _load().skill_rows("demo", BODY)
    assert [(n["id"], n["kind"], n["order"]) for n in nodes] == [
        ("demo/open", "script", 0), ("demo/think", "judgment", 1), ("demo/close", "judgment", 2)]
    assert nodes[1]["description"] == "nghĩ"


def test_canh_tuan_tu_khi_khong_khai_phu_thuoc_va_canh_phu_thuoc_khi_co_khai():
    _, edges, _ = _load().skill_rows("demo", BODY)
    assert {"src": "demo/open", "dst": "demo/think", "type": "sequence"} in edges
    assert [e["src"] for e in edges if e["dst"] == "demo/close"] == ["demo/open", "demo/think"]
    assert all(e["type"] == "depends_on" for e in edges if e["dst"] == "demo/close")


def test_canh_du_lieu_chi_noi_khi_co_nut_sinh_ra_dau_vao():
    _, _, io = _load().skill_rows("demo", BODY)
    assert io == [{"src": "demo/open", "dst": "demo/think", "name": "run_id", "type": "string"}]


def test_lan_chay_gom_theo_ma_va_bo_skill_khac(tmp_path):
    rows = [
        {"ts": "2026-01-01T08:00:00+07:00", "event": "start", "run_id": "r1", "skill": "demo"},
        {"ts": "2026-01-01T08:00:05+07:00", "event": "step", "run_id": "r1", "node": "open", "status": "ok"},
        {"ts": "2026-01-01T08:01:05+07:00", "event": "step", "run_id": "r1", "node": "think", "status": "fail", "note": "x"},
        {"ts": "2026-01-01T08:01:06+07:00", "event": "end", "run_id": "r1", "status": "fail"},
        {"ts": "2026-01-01T09:00:00+07:00", "event": "start", "run_id": "r2", "skill": "khac"},
        {"ts": "2026-01-01T09:00:01+07:00", "event": "step", "run_id": "r2", "node": "open", "status": "ok"},
        {"ts": "2026-01-01T10:00:00+07:00", "event": "start", "run_id": "r3", "skill": "demo"},
    ]
    f = tmp_path / "runs.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n\n", encoding="utf-8")
    runs = _load().run_rows(f, "demo")
    assert [r["run_id"] for r in runs] == ["r1", "r3"]
    assert [(s["node"], s["took_s"]) for s in runs[0]["steps"]] == [("open", 5), ("think", 60)]
    assert (runs[0]["status"], runs[0]["end_ts"]) == ("fail", "2026-01-01T08:01:06+07:00")
    assert runs[1]["status"] == "running" and "_prev" not in runs[1]


def test_file_vet_khong_co_thi_tra_rong(tmp_path):
    assert _load().run_rows(tmp_path / "khong-co.jsonl", "demo") == []
