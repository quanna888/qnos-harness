"""Tín hiệu và kết luận của việc: mỗi việc nhận một trong bốn kết luận.

Tín hiệu là một dữ kiện trong hồ sơ việc gợi ý việc đạt hay hỏng. Ba loại người chấm:
- người: Giám đốc gắn dấu #sua, mục sổ bài học có mã phiên, lời Giám đốc bấm ở phiếu soát;
- code: phép kiểm file còn vi phạm ở lần ghi cuối của file trong việc;
- AI: model rẻ nhận câu kế tiếp là lời sửa, hook đọc lại câu trả lời nêu đoạn khó hiểu.

Tín hiệu của người hoặc code cho "hỏng đã xác nhận". Tín hiệu của AI chỉ cho "nghi hỏng" và
vào phiếu soát hằng tuần; nó được tính là xác nhận khi AI đúng từ TRUST_RATIO trở lên ở hai
phiếu soát liền nhau. Việc đã chốt mà không có tín hiệu hỏng là "đạt". Còn lại là "chưa đủ
tín hiệu".

Chạy: python3 -m llmops.signals
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from llmops import jobs as jobs_mod
from llmops.config import CONFIG_HOME, TRACES_DIR, VAULT_QN_OS

REVIEW_FILE = TRACES_DIR / "reviews.jsonl"
CHECK_REPLY_LOG = CONFIG_HOME / "check-reply" / "log.jsonl"
LESSONS_FILE = VAULT_QN_OS / "tasks" / "lessons.md"
FAIL, SUSPECT, PASS, UNKNOWN = "hỏng đã xác nhận", "nghi hỏng", "đạt", "chưa đủ tín hiệu"
HUMAN, CODE, AI = "người", "code", "AI"
RIGHT, WRONG = "dung", "nham"
TRUST_RATIO, TRUST_MIN_ROWS, TRUST_SHEETS = 0.8, 10, 2      # số đề xuất, chưa đo
SHEET_ROWS = 20
STILL_FAILING = ("bảo mật", "tra trước khi viết")           # phép kiểm nói về việc Claude làm

_LESSON_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}) — (.+)$", re.MULTILINE)
_FIELD = re.compile(r"^- \*\*([^:*]+):\*\*\s*(.*)$", re.MULTILINE)


def parse_lessons(text: str) -> list[dict]:
    """Mục sổ bài học: ngày, tên, và các dòng nhãn in đậm (Mã phiên, Nhóm lỗi, Pattern...)."""
    heads = list(_LESSON_HEAD.finditer(text))
    out = []
    for i, head in enumerate(heads):
        body = text[head.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        fields = {k.strip().lower(): v.strip() for k, v in _FIELD.findall(body)}
        out.append({"date": head.group(1), "title": head.group(2).strip(),
                    "session": fields.get("mã phiên", "").split()[0][:8] if fields.get("mã phiên") else "",
                    "group": fields.get("nhóm lỗi", ""), "pattern": fields.get("pattern", "")})
    return out


def load_reviews(path: Path = REVIEW_FILE) -> list[dict]:
    return jobs_mod.load(path)


def latest_verdicts(reviews: list[dict]) -> dict[str, str]:
    """Mã mục soát → lời bấm mới nhất của Giám đốc."""
    return {r["item"]: r["verdict"] for r in sorted(reviews, key=lambda r: r.get("at", "")) if r.get("item")}


def ai_accuracy(reviews: list[dict]) -> list[dict]:
    """Độ đúng của AI chấm theo từng phiếu soát, phiếu cũ trước."""
    sheets: dict[str, Counter] = {}
    for r in reviews:
        if str(r.get("item", "")).startswith(("s:", "r:")) and r.get("verdict") in (RIGHT, WRONG):
            sheets.setdefault(r.get("sheet", ""), Counter())[r["verdict"]] += 1
    return [{"sheet": s, "right": c[RIGHT], "n": c[RIGHT] + c[WRONG]} for s, c in sorted(sheets.items())]


def ai_trusted(reviews: list[dict]) -> bool:
    recent = ai_accuracy(reviews)[-TRUST_SHEETS:]
    return len(recent) == TRUST_SHEETS and all(
        s["n"] >= TRUST_MIN_ROWS and s["right"] / s["n"] >= TRUST_RATIO for s in recent)


def load_reply_flags(path: Path = CHECK_REPLY_LOG) -> list[dict]:
    """Các câu trả lời hook đọc lại chấm có đoạn nặng."""
    return [{"session": r.get("session", ""), "at": r.get("at", ""),
             "quote": next((f.get("quote", "") for f in r.get("flags") or [] if isinstance(f, dict)), "")}
            for r in jobs_mod.load(path) if r.get("n_heavy")]


def _file_check_signals(turns: list[dict]) -> list[dict]:
    last_write = {f: t["seq"] for t in turns for f in t["files"]}
    out = []
    for t in turns:
        for v in t.get("violations") or []:
            path = v.get("path", "")
            fixed_later = v.get("kind") == "tra trước khi viết" and any(
                seq > t["seq"] for f, seq in last_write.items() if f.startswith(path) or path.startswith(f))
            if v.get("kind") in STILL_FAILING and not fixed_later:
                out.append({"kind": "phép kiểm file", "grader": CODE, "at": t["at"], "item": "",
                            "text": f"{v.get('kind')}: {v.get('detail', '')}"[:300]})
    return out


def collect(job: dict, lessons: list[dict], verdicts: dict[str, str], flags: list[dict], until: str = "") -> list[dict]:
    """Mọi tín hiệu hỏng của một việc. Hàm thuần. `until` = giờ việc kế tiếp cùng phiên bắt đầu: hook ghi
    đoạn khó hiểu SAU câu trả lời cuối, nên cửa sổ của việc kéo tới đó (không có việc kế thì không chặn trên)."""
    out = []
    turns = [t for r in job["requests"] for t in r["turns"]]
    for t in turns:
        step, item = t.get("step") or {}, "s:" + t.get("step_key", "")
        if t.get("mark"):
            out.append({"kind": "dấu #sua", "grader": HUMAN, "at": t["at"], "item": item,
                        "text": step.get("error") or " ".join(t["prompt"].split())[:300]})
        elif step.get("correction") and verdicts.get(item) != WRONG:
            confirmed = verdicts.get(item) == RIGHT
            out.append({"kind": "câu sửa Giám đốc xác nhận" if confirmed else "câu sửa do model nhận",
                        "grader": HUMAN if confirmed else AI, "at": t["at"], "item": item, "text": step.get("error", "")})
    out += _file_check_signals(turns)
    short = {s[:8] for s in job["sessions"]}
    for lesson in lessons:
        if lesson["session"] and lesson["session"] in short:
            out.append({"kind": "mục sổ bài học", "grader": HUMAN, "at": lesson["date"], "item": "",
                        "text": lesson["title"], "group": lesson["group"]})
    for flag in flags:
        item = f"r:{flag['session']}:{flag['at']}"
        if flag["session"] in short and job["started"][:19] <= flag["at"][:19] < (until[:19] or "9999") \
                and verdicts.get(item) != WRONG:
            confirmed = verdicts.get(item) == RIGHT
            out.append({"kind": "đoạn khó hiểu Giám đốc xác nhận" if confirmed else "đoạn khó hiểu do hook nêu",
                        "grader": HUMAN if confirmed else AI, "at": flag["at"], "item": item, "text": flag["quote"][:300]})
    return out


def conclude(job: dict, signals: list[dict], trusted: bool) -> str:
    if any(s["grader"] in (HUMAN, CODE) for s in signals) or (trusted and signals):
        return FAIL
    if signals:
        return SUSPECT
    return PASS if job["status"] == jobs_mod.CLOSED else UNKNOWN


def annotate(jobs: list[dict], lessons: list[dict], reviews: list[dict], flags: list[dict]) -> list[dict]:
    verdicts, trusted = latest_verdicts(reviews), ai_trusted(reviews)
    owner = lesson_owners(jobs, lessons)
    out = []
    for job in jobs:
        later = [j["started"] for j in jobs if j["started"] > job["started"] and set(j["sessions"]) & set(job["sessions"])]
        mine = [l for i, l in enumerate(lessons) if owner.get(i) == job["id"]]
        found = collect(job, mine, verdicts, flags, min(later, default=""))
        out.append({**job, "signals": found, "verdict": conclude(job, found, trusted), "ai_trusted": trusted})
    return out


def lesson_owners(jobs: list[dict], lessons: list[dict]) -> dict[int, str]:
    """Mỗi mục sổ bài học thuộc đúng MỘT việc của phiên nó ghi: việc mở muộn nhất tính tới ngày ghi mục,
    không có thì việc đầu của phiên. Một bài học không được làm hỏng mọi việc của cả phiên."""
    out = {}
    for i, lesson in enumerate(lessons):
        mine = sorted((j for j in jobs if lesson["session"] and lesson["session"] in {s[:8] for s in j["sessions"]}),
                      key=lambda j: j["started"])
        upto = [j for j in mine if j["started"][:10] <= lesson["date"]]
        if mine:
            out[i] = (upto or mine[:1])[-1]["id"]
    return out


def review_queue(jobs: list[dict], reviews: list[dict], rows: int = SHEET_ROWS) -> list[dict]:
    """Các tín hiệu AI chấm mà Giám đốc chưa soát, mới nhất trước: mỗi dòng một cặp để bấm đúng hoặc nhầm."""
    done = latest_verdicts(reviews)
    queue = []
    for job in jobs:
        turns = {"s:" + t.get("step_key", ""): t for r in job["requests"] for t in r["turns"]}
        answered = ""
        replies = {}
        for r in job["requests"]:
            for t in r["turns"]:
                replies["s:" + t.get("step_key", "")] = answered
                answered = t["reply"] or answered
        for s in job.get("signals", []):
            if s["grader"] != AI or not s["item"] or s["item"] in done:
                continue
            turn = turns.get(s["item"])
            queue.append({"item": s["item"], "job": job["id"], "title": job["title"], "at": s["at"], "kind": s["kind"],
                          "reply": (replies.get(s["item"]) or "")[-600:] if turn else s["text"],
                          "prompt": turn["prompt"][:400] if turn else "", "error": s["text"]})
    return sorted(queue, key=lambda q: q["at"], reverse=True)[:rows]


def run() -> list[dict]:
    lessons = parse_lessons(LESSONS_FILE.read_text(encoding="utf-8")) if LESSONS_FILE.exists() else []
    out = annotate(jobs_mod.load(), lessons, load_reviews(), load_reply_flags())
    jobs_mod.save(out)
    return out


def main() -> None:
    counts = Counter(j["verdict"] for j in run())
    print(" · ".join(f"{counts[v]} việc {v}" for v in (FAIL, SUSPECT, PASS, UNKNOWN)))


if __name__ == "__main__":
    main()
