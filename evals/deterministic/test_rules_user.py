"""Luật cấp người dùng (~/.claude/rules) có nhà ở rules/user của harness, phát hành qua manifest."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from install import install as inst  # noqa: E402
from llmops.config import VAULT_ROOT  # noqa: E402


def test_dich_bat_dau_bang_nga_la_thu_muc_nha():
    assert inst.resolve_dst("~/.claude/rules") == Path.home() / ".claude" / "rules"


def test_dich_thuong_van_tinh_tu_goc_vault():
    assert inst.resolve_dst("QN OS/.claude/rules/x.md") == VAULT_ROOT / "QN OS/.claude/rules/x.md"


def test_manifest_co_muc_luat_nguoi_dung():
    data = json.loads((REPO / "manifests" / "files.json").read_text(encoding="utf-8"))
    hits = [f for f in data["files"] if f["src"] == "rules/user"]
    assert hits == [{"src": "rules/user", "dst": "~/.claude/rules", "dir": True, "stamp": True}]


def test_luat_chung_co_du_trong_harness():
    names = {p.name for p in (REPO / "rules" / "user" / "common").glob("*.md")}
    assert {"communication-style.md", "behavior.md", "testing.md"} <= names


def test_dong_dau_giu_nguyen_truong_paths():
    src = REPO / "rules" / "user" / "python" / "testing.md"
    out = inst._stamp_generated_from(src.read_text(encoding="utf-8"), src)
    head = out.split("\n---", 1)[0]
    assert "generated_from: qnos-harness/rules/user/python/testing.md" in head
    assert "paths:" in head
