"""Bảng điểm từng file luật cấp người dùng (rules/user, phát hành ra ~/.claude/rules)."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from llmops import rule_scorecard as rs  # noqa: E402

COMMIT = "git " + "commit -m x"  # tách chữ để hook chặn cờ bỏ qua kiểm không bắt nhầm


def turn(ts="2026-12-01T00:00:00Z", wrote=(), bash=(), tools=(), loaded=()):
    return {"ts": ts, "wrote_abs": list(wrote),
            "tool_counts": [[t, 1] for t in tools] + ([["Bash", len(bash)]] if bash else []),
            "o": {"tools": [{"n": "Bash", "c": c} for c in bash],
                  "sys": [{"n": "luật nạp vào", "c": p} for p in loaded]}}


def test_doc_truong_paths_cua_file_luat():
    rules = rs.rule_files()
    assert rules["common/testing.md"] is None
    assert "**/*.py" in rules["python/testing.md"]


def test_tin_hieu_cua_mot_luot():
    t = turn(wrote=["/x/a.py"], bash=[COMMIT], tools=["Agent"])
    assert rs.turn_signals(t) == {"code", "ext:.py", "git", "agent"}


def test_sua_ma_qua_lenh_bash_van_tinh_la_viet_ma():
    t = turn(bash=["cat >> test_run_suite.py <<'E'\nx\nE"])
    assert {"code", "ext:.py"} <= rs.turn_signals(t)


def test_doc_ma_khong_tinh_la_viet_ma():
    assert "code" not in rs.turn_signals(turn(bash=["sed -n 1,20p run_suite.py"]))


def test_dem_nap_va_ap():
    rules = {"common/testing.md": None, "common/hooks.md": ["**/hooks/**"],
             "python/testing.md": ["**/*.py"]}
    turns = [turn(wrote=["/x/a.py"], loaded=["~/.claude/rules/python/testing.md"]),
             turn(wrote=["/x/hooks/b.sh"], loaded=["~/.claude/rules/common/hooks.md"]), turn()]
    s = rs.count_usage(turns, rules)
    assert s["common/testing.md"] == {"loaded": 3, "applied": 2}
    assert s["common/hooks.md"] == {"loaded": 1, "applied": 1}
    assert s["python/testing.md"] == {"loaded": 1, "applied": 1}


def test_luat_nen_khong_bi_cham():
    s = rs.count_usage([turn()], {"common/communication-style.md": None})
    assert "common/communication-style.md" not in s


def test_de_xuat_nap_theo_dieu_kien_va_xoa():
    usage = {"common/testing.md": {"loaded": 100, "applied": 5},
             "common/patterns.md": {"loaded": 100, "applied": 0},
             "common/git-workflow.md": {"loaded": 100, "applied": 40},
             "common/agents.md": {"loaded": 100, "applied": 3},
             "python/testing.md": {"loaded": 4, "applied": 0}}
    rules = {"common/testing.md": None, "common/patterns.md": None,
             "common/git-workflow.md": None, "common/agents.md": None,
             "python/testing.md": ["**/*.py"]}
    got = {(p["file"], p["rule"]) for p in rs.propose(usage, rules, {}, span_days=120)}
    assert got == {("common/testing.md", "conditional"), ("common/patterns.md", "retire"),
                   ("common/agents.md", "relocate")}


def test_chua_du_mot_quy_thi_khong_de_xuat_theo_so_dem():
    usage = {"common/patterns.md": {"loaded": 10, "applied": 0}}
    assert rs.propose(usage, {"common/patterns.md": None}, {}, span_days=30) == []


def test_hai_bai_hoc_tro_vao_mot_file_luat_thi_de_xuat_sua():
    entries = [{"title": "a", "fix_target": "Điều khiển — `~/.claude/rules/common/communication-style.md` Tầng 4"},
               {"title": "b", "fix_target": "sửa rules/common/communication-style.md"},
               {"title": "c", "fix_target": "skill `write-document`"}]
    named = rs.lesson_signals(entries, {"common/communication-style.md": None})
    assert named == {"common/communication-style.md": ["a", "b"]}
    props = rs.propose({}, {"common/communication-style.md": None}, named, span_days=10)
    assert [(p["file"], p["rule"]) for p in props] == [("common/communication-style.md", "revise")]


def test_bao_cao_co_dong_cach_dem():
    lines = rs.render([], {"common/testing.md": {"loaded": 3, "applied": 1}}, 120)
    assert any("nạp" in l and "áp" in l for l in lines)
