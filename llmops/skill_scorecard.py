"""Bảng điểm từng skill — nối tín hiệu với bốn luật ra quyết định.

Thiết kế: mục "Tầng tự cải tiến", phần "Bảng điểm từng skill và bốn luật ra quyết định"
của bản thiết kế sáu tầng (vault: tasks/to-chuc-harness-sau-tang/assets/thiet-ke-sau-tang.md).

Ba nguồn, đều đã có sẵn:
  - kho hồ sơ việc  traces/jobs.jsonl       → skill nào bật ở lượt nào
  - sổ lần chạy    traces/skill-runs.jsonl   → đồ thị chạy bao nhiêu lần, lần nào không xong
  - sổ bài học     QN OS/tasks/lessons.md    → lỗi nào trỏ vào skill nào, nút nào

Bốn luật (máy chỉ đề xuất, Giám đốc duyệt):
  upgrade          từ hai bài học cùng trỏ một nút (chỉ tính bài học từ ngày skill có mặt trong git,
                   vì địa chỉ nút gắn bù cho bài học cũ không chấm được skill chưa ra đời),
                   hoặc cùng gọi tên một skill ở "Cấu phần phải sửa"
  change-workflow  từ hai bài học cùng hoạt động ghi "Tầng phải sửa: Quy trình"
  add-router       từ hai bài học có "Cấu phần phải sửa" trỏ vào `description` (skill tự bật sai)
  retire           skill đã có ít nhất một quý, không bật lượt nào, không chạy lần nào,
                   không nằm trong workflow nào, khi vết lượt đã phủ đủ một quý
Luật thay thế (champion-challenger) cần Giám đốc khai bản thách thức, máy không tự phát hiện.

Chạy:  python3 -m llmops.skill_scorecard
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from llmops import jobs as jobs_mod
from llmops.config import REPO_ROOT, TRACES_DIR

SKILLS_DIR = REPO_ROOT / "skills"
RUNS_FILE = TRACES_DIR / "skill-runs.jsonl"
OUT_FILE = TRACES_DIR / "skill-scorecard.json"
THRESHOLD = 2
QUARTER_DAYS = 90
GENERAL = "chung"
WORKFLOW_LAYER = "quy trình"
WORKFLOWS_DIR = SKILLS_DIR / "run-workflow" / "workflows"

# Tên cũ còn nằm trong vết và sổ bài học trước các lần đổi tên theo luật đặt tên
# (điều 8 của CLAUDE.md, commit f18dbbe và nhánh write-document), và các skill đã nhập vào
# write-document hoặc revise-from-feedback để mỗi việc chỉ còn một cách làm.
RENAMES = {
    "review-document": "review-c-file",
    "review-work-progress": "track-work-progress",
    "write-tech-research": "research-technology",
    "edit-ea-artifact": "write-ea-artifact",
    "image-to-slides": "build-slide-from-image",
    "build-deck-from-images": "build-slide-from-image",
    "write-job-post": "write-document",
    "signal-brief": "track-signals",
    "write-report": "write-document",
    "write-approval-memo": "write-document",
    "write-ops-report": "write-document",
    "write-sales-deck": "write-document",
    "write-talk-script": "write-document",
    "write-strategy-talk": "write-document",
    "revise-deck-from-comments": "revise-from-feedback",
}

RULE_LABELS = {
    "upgrade": "Nâng cấp skill",
    "change-workflow": "Đổi quy trình",
    "add-router": "Dựng cửa định tuyến",
    "retire": "Đề xuất xóa skill",
}

_TICKED = re.compile(r"`([a-z0-9][a-z0-9-]*)`")


def _ledger():
    path = SKILLS_DIR / "revise-from-feedback" / "scripts" / "lessons_ledger.py"
    spec = importlib.util.spec_from_file_location("lessons_ledger", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def canonical(name: str) -> str:
    return RENAMES.get(name, name)


def parse_activity(raw: str) -> list[dict]:
    return _ledger()._activity(raw)


def harness_skills() -> set[str]:
    return {p.parent.name for p in SKILLS_DIR.glob("*/SKILL.md")}


def count_triggers(turns: list[dict], skills: set[str]) -> dict:
    out: dict[str, dict] = {}
    for t in turns:
        for raw in t.get("skills") or []:
            name = canonical(raw)
            if name not in skills:
                continue
            row = out.setdefault(name, {"turns": 0, "last": ""})
            row["turns"] += 1
            row["last"] = max(row["last"], t.get("ts") or "")
    return out


def count_runs(events: list[dict]) -> dict:
    owner: dict[str, str] = {}
    status: dict[str, str] = {}
    for e in events:
        if e.get("event") == "start":
            owner[e.get("run_id")] = canonical(e.get("skill") or "")
        elif e.get("event") == "end":
            status[e.get("run_id")] = e.get("status") or ""
    out: dict[str, dict] = {}
    for run_id, skill in owner.items():
        row = out.setdefault(skill, {"runs": 0, "not_ok": 0})
        row["runs"] += 1
        row["not_ok"] += status.get(run_id) != "ok"
    return out


def skill_births(skills: set[str]) -> dict[str, str]:
    """Ngày skill xuất hiện lần đầu trong git (theo cả tên cũ), dạng YYYY-MM-DD."""
    out = {}
    for name in skills:
        r = subprocess.run(["git", "-C", str(REPO_ROOT), "log", "--follow", "--diff-filter=A",
                            "--format=%as", "--", f"skills/{name}/SKILL.md"],
                           capture_output=True, text=True)
        dates = r.stdout.split()
        if dates:
            out[name] = dates[-1]
    return out


def workflow_skills() -> set[str]:
    found = set()
    for f in WORKFLOWS_DIR.glob("*.yaml"):
        found |= {canonical(m) for m in re.findall(r"skill:\s*([a-z0-9-]+)", f.read_text(encoding="utf-8"))}
    return found


def lesson_signals(entries: list[dict], skills: set[str], born: dict[str, str]) -> dict:
    nodes, named, control, misfire = (defaultdict(list) for _ in range(4))
    for e in entries:
        title, fix, day = e.get("title", ""), e.get("fix_target", ""), e.get("date", "")
        for a in e.get("activity") or []:
            graph = canonical(a.get("graph") or "")
            if graph and a.get("node") and day >= born.get(graph, "9999"):
                nodes[f"{graph}/{a['node']}"].append(title)
        for name in {canonical(m) for m in _TICKED.findall(fix)} & skills:
            named[name].append(title)
        if (e.get("layer") or "").lower().startswith(WORKFLOW_LAYER):
            for act in {a["activity"] for a in e.get("activity") or []} - {GENERAL, ""}:
                control[act].append(title)
        if "`description`" in fix:
            misfire["description"].append(title)
    return {"nodes": dict(nodes), "named": dict(named), "control": dict(control),
            "misfire": dict(misfire)}


def _age_days(born: str, today: str) -> int:
    return (datetime.fromisoformat(today) - datetime.fromisoformat(born)).days


def propose(signals: dict, triggers: dict, runs: dict, skills: set[str],
            span_days: int, threshold: int = THRESHOLD, born: dict[str, str] | None = None,
            today: str = "", in_workflow: set[str] | None = None) -> list[dict]:
    out = []
    for key, rule in (("nodes", "upgrade"), ("named", "upgrade"), ("control", "change-workflow")):
        for target, titles in sorted(signals[key].items()):
            if len(titles) >= threshold:
                out.append({"rule": rule, "target": target, "evidence": titles})
    titles = signals["misfire"].get("description", [])
    if len(titles) >= threshold:
        out.append({"rule": "add-router", "target": "route-work", "evidence": titles})
    if span_days >= QUARTER_DAYS and born and today:
        idle = skills - set(triggers) - set(runs) - (in_workflow or set())
        for name in sorted(idle):
            if name in born and _age_days(born[name], today) >= QUARTER_DAYS:
                out.append({"rule": "retire", "target": name, "evidence": []})
    return out


def render(proposals: list[dict], triggers: dict, runs: dict, signals: dict,
           skills: set[str], span_days: int) -> list[str]:
    lines = [f"Dữ liệu vết lượt phủ {span_days} ngày; "
             + ("đủ một quý nên đã xét luật xóa skill." if span_days >= QUARTER_DAYS
                else f"chưa đủ {QUARTER_DAYS} ngày nên chưa xét luật xóa skill."),
             "Lượt bật chỉ đếm lần skill được gọi qua công cụ Skill; phiên đọc thẳng file SKILL.md "
             "không được đếm, nên đề xuất xóa cần Giám đốc soát lại trước khi làm.", ""]
    if proposals:
        for p in proposals:
            ev = f" ({len(p['evidence'])} bài học: {'; '.join(p['evidence'][:3])})" if p["evidence"] else ""
            lines.append(f"- {RULE_LABELS[p['rule']]}: `{p['target']}`{ev}")
    else:
        lines.append("- Chưa tín hiệu nào chạm ngưỡng; không có đề xuất.")
    lessons_per_skill = defaultdict(int)
    for target, titles in signals["nodes"].items():
        lessons_per_skill[target.split("/")[0]] += len(titles)
    for name, titles in signals["named"].items():
        lessons_per_skill[name] += len(titles)
    lines += ["", "| Skill | Lượt bật | Lần bật gần nhất | Lần chạy đồ thị | Lần chạy không xong | Bài học trỏ vào |",
              "|---|---|---|---|---|---|"]
    for name in sorted(skills):
        t, r = triggers.get(name, {}), runs.get(name, {})
        lines.append(f"| `{name}` | {t.get('turns', 0)} | {(t.get('last') or '—')[:10]} | "
                     f"{r.get('runs', 0)} | {r.get('not_ok', 0)} | {lessons_per_skill.get(name, 0)} |")
    return lines


def _jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def _span_days(turns: list[dict], now: datetime) -> int:
    stamps = [t["ts"] for t in turns if t.get("ts")]
    if not stamps:
        return 0
    first = datetime.fromisoformat(min(stamps).replace("Z", "+00:00"))
    ref = now if now.tzinfo else now.astimezone()  # ca đêm truyền giờ máy không múi giờ
    return (ref - first).days


def run(now: datetime | None = None) -> tuple[list[str], list[dict]]:
    now = now or datetime.now(timezone.utc)
    ledger = _ledger()
    skills = harness_skills()
    turns = jobs_mod.turn_rows(jobs_mod.load())
    triggers = count_triggers(turns, skills)
    runs = count_runs(_jsonl(RUNS_FILE))
    born = skill_births(skills)
    signals = lesson_signals(ledger.parse(ledger.DEFAULT_LEDGER.read_text(encoding="utf-8")), skills, born)
    span = _span_days(turns, now)
    proposals = propose(signals, triggers, runs, skills, span, born=born,
                        today=now.strftime("%Y-%m-%d"), in_workflow=workflow_skills())
    OUT_FILE.write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "span_days": span,
                                    "triggers": triggers, "runs": runs, "proposals": proposals},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    return render(proposals, triggers, runs, signals, skills, span), proposals


if __name__ == "__main__":
    print("\n".join(run()[0]))
