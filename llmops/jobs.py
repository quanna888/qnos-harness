"""Hồ sơ việc: máy duy nhất đọc transcript của Claude Code, ghi ba tầng Việc, Yêu cầu, Lượt.

- Lượt: từ một câu Giám đốc gõ tới khi Claude dừng lại chờ. Mỗi lượt mang kết quả các phép
  kiểm file (`llmops/turn_checks.py`), skill đã bật, file đã ghi, lần hook chặn, token.
- Yêu cầu: một câu Giám đốc giao việc, cùng các lượt trả lời ngắn đi sau nó ("1", "ok",
  "tiếp") và các tin gửi giữa lượt.
- Việc: mọi yêu cầu cùng làm ra một sản phẩm. Máy mở việc mới ở yêu cầu đầu phiên, khi
  Claude khai việc mới trong danh sách việc, hoặc khi máy phán bước nối
  (`llmops/step_judge.py`) nói yêu cầu này khác việc với yêu cầu trước. Phiên rẽ nhánh nối
  tiếp việc cuối của phiên mẹ.

Việc mang một trong ba trạng thái: đang mở, đã chốt (có commit sau lần ghi file cuối, hoặc
Giám đốc sang việc khác mà không sửa), dừng (quá STALL_DAYS ngày không có lượt mới).

Kho: traces/jobs.jsonl, mỗi dòng một việc. Chạy: python3 -m llmops.jobs [--days 14] [--judge]
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from llmops import rule_matcher, step_judge, turn_checks
from llmops.config import SKIP_CMDS, TRACES_DIR, TRANSCRIPT_DIRS, WRITE_TOOLS

JOB_FILE = TRACES_DIR / "jobs.jsonl"
RELEASE_LOG = TRACES_DIR / "release-log.jsonl"
DEFAULT_DAYS = 14
STALL_DAYS = 7            # số đề xuất, chưa đo
SHORT_REPLY = 12          # câu dài không quá ngần này ký tự là lời đáp ngắn, không mở yêu cầu mới
MAX_PROMPT, MAX_REPLY, MAX_BASH = 4000, 6000, 30
OPEN, CLOSED, STALLED = "đang mở", "đã chốt", "dừng"

HOOK_MARK = "Stop hook feedback"
MARK_RE = re.compile(r"(?<![\w#])(?<!dấu )#s[uưử]a(?![\w])", re.IGNORECASE)
PASTED_RE = re.compile(r"<pasted_content[^>]*>.*?(</pasted_content>|$)", re.DOTALL)
COMMAND_RE = re.compile(r"<command-name>/?([\w:.-]+)</command-name>")
SKILL_PATH_RE = re.compile(r"\.claude/skills/([^/\s\"']+)/")
COMMIT_RE = re.compile(r"\bgit\s+(?:-\S+\s+(?:\S+\s+)?)*commit\b")
MACHINE_TAGS = ("<system-reminder", "<task-notification", "<local-command", "<bash-",
                "<side-sessions-event", "<ci-monitor-event", "<user-prompt-submit-hook")
LEADING_REMINDERS = re.compile(r"^\s*(?:<system-reminder>.*?</system-reminder>\s*)+", re.DOTALL)
BRIEF_MARK = "Task (from the session that started this one):"
NOT_PROMPT = ("This session is being continued", "Another Claude session sent a message", "Caveat:")
MID_TURN = re.compile(r"^The user sent a new message while you were working:\s*(.*?)"
                      r"(?:\n\s*This is how Claude Code surfaces.*)?$", re.DOTALL)


# ---------------------------------------------------------------- đọc dòng transcript

def read_rows(path: Path) -> list[dict]:
    rows = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return rows
    for line in lines:
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def _texts(content) -> list[str]:
    if isinstance(content, str):
        return [content]
    return [b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]


def _norm(text: str) -> str:
    return " ".join(text.split())[:200]


def has_mark(prompt: str) -> bool:
    """Giám đốc tự gắn dấu #sua vào câu lệnh; chữ trong khối dán vào không tính."""
    return bool(MARK_RE.search(PASTED_RE.sub(" ", prompt)))


def spoken(row: dict) -> tuple[str, str] | None:
    """(loại, lời) khi dòng là lời Giám đốc gõ, tin gửi giữa lượt, hoặc lời phiên mẹ giao việc."""
    att = row.get("attachment") if row.get("type") == "attachment" else None
    if isinstance(att, dict) and att.get("type") == "queued_command":
        human = (att.get("origin") or {}).get("kind") == "human" and att.get("commandMode", "prompt") == "prompt"
        text = "\n".join(_texts(att.get("prompt"))).strip()
        return ("midturn", text) if human and text else None
    msg = row.get("message") or {}
    if msg.get("role") != "user" or row.get("isMeta") or row.get("isCompactSummary"):
        return None
    for text in _texts(msg.get("content")):
        text = LEADING_REMINDERS.sub("", text)
        if BRIEF_MARK in text[:200]:
            return "brief", text[text.find(BRIEF_MARK) + len(BRIEF_MARK):].strip()
        if not text.strip() or text.startswith(HOOK_MARK) or text.lstrip().startswith(MACHINE_TAGS) \
                or text.startswith(NOT_PROMPT):
            continue
        commands = COMMAND_RE.findall(text)
        if commands and all(c in SKIP_CMDS for c in commands):
            continue                      # lệnh sẵn có của Claude Code như /model, không phải yêu cầu
        found = MID_TURN.match(text.strip())
        return "prompt", (found.group(1) if found else text).strip()
    return None


def _sub_files(path: Path) -> dict:
    """Mã lần gọi agent con → file transcript của agent con."""
    out = {}
    for meta in glob.glob(str(path.parent / path.stem / "subagents" / "*.meta.json")):
        try:
            data = json.loads(Path(meta).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out[data.get("toolUseId")] = Path(meta[: -len(".meta.json")] + ".jsonl")
    return out


class _Turn:
    """Gom dữ kiện của một lượt. Giữ thứ tự đọc để chấm được chữ "tra trước khi viết"."""

    def __init__(self, seq: int, kind: str, prompt: str, at: str):
        self.seq, self.kind, self.prompt, self.at = seq, kind, prompt, at
        self.replies: list[str] = []
        self.events: list[dict] = []
        self.reads: list[str] = []
        self.writes: list[tuple[str, int]] = []
        self.rule_texts: list[str] = []
        self.loaded: list[str] = []
        self.skills = [c for c in COMMAND_RE.findall(prompt) if c not in SKIP_CMDS]
        self.blocks: list[dict] = []
        self.bash: list[str] = []
        self.tools: Counter = Counter()
        self.reply_blocked = ""
        self.commit = self.new_plan = self.compacted = False
        self.scope = ""
        self.spawns = self.tok_in = self.tok_out = 0
        self.counted: set[str] = set()                # mã tin đã cộng token: một tin ghi thành nhiều dòng

    def add_skill(self, name: str) -> None:
        name = (name or "").strip()
        if name and name not in SKIP_CMDS and name not in self.skills:
            self.skills.append(name)

    def scan(self, row: dict, subs: dict) -> None:
        if row.get("attributionSkill"):
            self.add_skill(row["attributionSkill"])
        att = row.get("attachment") or {}
        kind = att.get("type")
        if kind == "nested_memory":
            content = att.get("content") or {}
            text = (content.get("rawContent") or content.get("content") or "") if isinstance(content, dict) else ""
            self.loaded.append(att.get("displayPath") or att.get("path") or "")
            if isinstance(text, str) and text:
                self.rule_texts.append(text)
        elif kind == "invoked_skills":
            for s in att.get("skills") or []:
                self.add_skill(str(s.get("name")))
        elif kind == "hook_blocking_error":
            err = att.get("blockingError")
            text = err.get("blockingError") if isinstance(err, dict) else str(err or "")
            cmd, _, reason = text.partition("]:")
            name = re.search(r"([\w-]+)\.(?:py|sh|js)\b", cmd)
            self.blocks.append({"hook": name.group(1) if name else (att.get("hookName") or "khong-ro"),
                                "event": att.get("hookEvent") or "", "reason": " ".join((reason or text).split())[:400]})
            if att.get("hookEvent") == "Stop" and not self.reply_blocked and self.replies:
                self.reply_blocked = self.replies[-1]
        if row.get("compactMetadata"):
            self.compacted = True
        msg = row.get("message") or {}
        content = msg.get("content")
        if row.get("type") == "user" and isinstance(content, str) and content.lstrip().startswith("<") \
                and rule_matcher.MARK_START in content:
            self.rule_texts.append(content)
        if row.get("type") != "assistant" or not isinstance(content, list):
            return
        usage = {} if msg.get("id") in self.counted else msg.get("usage") or {}
        self.counted.add(msg.get("id") or f"dòng {len(self.counted)}")
        self.tok_in += usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
        self.tok_out += usage.get("output_tokens", 0)
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and (block.get("text") or "").strip():
                self.replies.append(block["text"].strip())
            elif block.get("type") == "tool_use":
                self._tool(block, subs)

    def _tool(self, block: dict, subs: dict) -> None:
        name, inp = block.get("name") or "", block.get("input") or {}
        self.tools[name] += 1
        path = inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or ""
        text = " | ".join(v for k in ("file_path", "path", "pattern", "command", "skill", "prompt")
                          if isinstance(v := inp.get(k), str) and v)
        event = {"ts": "", "tool": name, "text": text}
        if path:
            event["read_path"] = path
        if name in WRITE_TOOLS and path:
            event["file_path"] = path
            self.writes.append((path, len(self.reads)))
        elif text:
            self.reads.append(text)
        self.events.append(event)
        if name == "Skill":
            self.add_skill(inp.get("skill") or "")
        if name in ("Read", "Bash"):
            for used in SKILL_PATH_RE.findall(text):
                self.add_skill(used)
        if name == "Bash":
            command = str(inp.get("command") or "")
            self.commit = self.commit or bool(COMMIT_RE.search(command))
            if len(self.bash) < MAX_BASH:
                self.bash.append(command[:200])
        if name.endswith("update_plan") and "items" in inp and not self.new_plan:
            self.new_plan, self.scope = True, inp.get("scope") or ""
        if name.endswith(("start_session", "hand_off_to_session")):
            self.spawns += 1
        if name in ("Agent", "Task") and subs.get(block.get("id")):
            for row in read_rows(subs[block["id"]]):          # việc của agent con tính vào lượt cha
                self.scan({**row, "attachment": None}, {})

    def record(self) -> dict:
        files = sorted({p for p, _ in self.writes})
        return {"seq": self.seq, "at": self.at, "kind": self.kind, "prompt": self.prompt[:MAX_PROMPT],
                "reply": (self.replies[-1] if self.replies else "")[:MAX_REPLY],
                "reply_blocked": self.reply_blocked[:MAX_REPLY], "hook_blocks": self.blocks,
                "files": files, "skills": self.skills, "commit": self.commit, "new_plan": self.new_plan,
                "scope": self.scope, "spawns": self.spawns, "compacted": self.compacted,
                "tok_in": self.tok_in, "tok_out": self.tok_out, "tools": dict(self.tools),
                "bash": self.bash, "loaded": [p for p in self.loaded if p], "mark": has_mark(self.prompt)}


def scan_session(path: Path, seen: set | None = None, lint_cache: dict | None = None) -> tuple[list[dict], str]:
    """Một file transcript → (các lượt đã chấm phép kiểm file, mã phiên mẹ nếu là phiên rẽ nhánh).
    Bản ghi có `uuid` đã gặp trong `seen` bị bỏ: phiên rẽ nhánh chép lại lịch sử phiên mẹ."""
    stem, lint_cache, subs = path.stem, ({} if lint_cache is None else lint_cache), _sub_files(path)
    rows, parent = [], ""
    for row in read_rows(path):
        if row.get("isSidechain") or ("hash" in row and "uuid" not in row):
            continue
        if row.get("uuid") and row.get("sessionId") not in (None, stem):
            parent = parent or row["sessionId"]
            continue
        if seen is not None and row.get("uuid"):
            if row["uuid"] in seen:
                continue
            seen.add(row["uuid"])
        rows.append(row)
    said = [(row, spoken(row)) for row in rows]
    typed = {_norm(s[1]) for _, s in said if s and s[0] != "midturn"}
    turns: list[_Turn] = []
    head = _Turn(0, "", "", "")                       # dòng trước câu lệnh đầu: luật nạp lúc mở phiên
    for row, say in said:
        if say and not (say[0] == "midturn" and _norm(say[1]) in typed):
            turns.append(_Turn(len(turns) + 1, say[0], say[1], row.get("timestamp") or ""))
            continue
        (turns[-1] if turns else head).scan(row, subs)
    if turns:                                         # dòng trước câu lệnh đầu thuộc lượt đầu, không bị bỏ rơi
        turns[0].loaded = head.loaded + turns[0].loaded
        turns[0].blocks = head.blocks + turns[0].blocks
    rule_texts, lookups, out = list(head.rule_texts), [], []
    for turn in turns:
        rule_texts += turn.rule_texts
        rules = rule_matcher.rules_from_text("\n".join(rule_texts))
        if turn.compacted:
            lookups = []                              # ngữ cảnh bị nén: thứ đọc trước đó không còn
        pairs = [(fp, "\n".join(lookups + turn.reads[:idx])) for fp, idx in turn.writes]
        rec = turn.record()
        rec["gate"] = rule_matcher.score_gate(pairs, turn.skills, rules, rule_matcher.current_rules())
        turn_checks.annotate_turn(rec, turn.events, pairs, rules, lint_cache, replies=turn.replies)
        rec["prose"] = [{"kind": f.get("kind", ""), "term": f.get("term", "")} for f in rec["prose"]]
        out.append(rec)
        lookups += turn.reads
    return out, parent


# ---------------------------------------------------------------- yêu cầu và việc (hàm thuần)

def group_requests(turns: list[dict]) -> list[dict]:
    """Lời đáp ngắn và tin gửi giữa lượt thuộc yêu cầu đang mở; câu còn lại mở yêu cầu mới."""
    requests: list[dict] = []
    for turn in turns:
        short = len(turn["prompt"].strip()) <= SHORT_REPLY and not turn["skills"]
        if requests and (short or turn["kind"] == "midturn"):
            requests[-1]["turns"].append(turn)
        else:
            requests.append({"at": turn["at"], "prompt": turn["prompt"], "turns": [turn]})
    return requests


def step_pairs(turns: list[dict]) -> list[dict]:
    """Các cặp (câu trả lời trước, câu kế tiếp) của một phiên, kèm mã băm ghi vào lượt (`step_key`)."""
    pairs, answered, ask = [], None, ""
    for turn in turns:
        if answered and turn["kind"] != "brief":
            k = step_judge.key(ask, answered["reply"], turn["prompt"])
            turn["step_key"] = k
            pairs.append({"key": k, "ask": ask, "reply": answered["reply"], "prompt": turn["prompt"], "at": turn["at"]})
        if len(turn["prompt"].strip()) > SHORT_REPLY:
            ask = turn["prompt"]
        if turn["reply"]:
            answered = turn
    return pairs


def opens_job(req: dict) -> bool:
    """Yêu cầu này mở một việc khác: Claude khai việc mới, hoặc máy phán bước nối nói khác việc."""
    declared = any(t["new_plan"] and t["scope"] == "new_task" for t in req["turns"])
    return declared or (req["turns"][0].get("step") or {}).get("same_job") is False


def split_jobs(requests: list[dict], carry: bool = False) -> list[list[dict]]:
    """Chia các yêu cầu của một phiên thành việc. `carry` = phiên này nối tiếp việc của phiên mẹ:
    nhóm đầu tiên khi đó thuộc việc cuối của phiên mẹ (bên gọi ghép)."""
    groups: list[list[dict]] = []
    for i, req in enumerate(requests):
        if not groups or (opens_job(req) and (i > 0 or carry)):
            groups.append([])
        groups[-1].append(req)
    return groups


def _when(ts: str) -> datetime | None:
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return None


def harness_at(ts: str, releases: list[dict]) -> str:
    """Mã commit của lần phát hành harness có hiệu lực lúc `ts`."""
    at, best = _when(ts), ""
    for rel in releases:
        when = _when(rel.get("at", ""))
        if at and when and when <= at:
            best = rel.get("commit", "")
    return best


def close_state(turns: list[dict], has_later_job: bool, now: datetime) -> tuple[str, str]:
    wrote = [i for i, t in enumerate(turns) if t["files"]]
    if any(t["commit"] for t in turns[(wrote[-1] if wrote else 0):]):
        return CLOSED, "commit sau lần ghi file cuối"
    last = turns[-1]
    corrected = last.get("mark") or (last.get("step") or {}).get("correction")
    if has_later_job and not corrected:
        return CLOSED, "Giám đốc sang việc khác mà không sửa"
    ended = _when(last["at"])
    if ended and now - ended > timedelta(days=STALL_DAYS):
        return STALLED, f"quá {STALL_DAYS} ngày không có lượt mới"
    return OPEN, ""


def make_job(parts: list[tuple[str, list[dict]]], releases: list[dict], has_later_job: bool, now: datetime) -> dict:
    """`parts` = [(mã phiên, các yêu cầu của việc trong phiên đó)], theo thứ tự thời gian."""
    requests = [r for _, reqs in parts for r in reqs]
    turns = [t for r in requests for t in r["turns"]]
    status, end_state = close_state(turns, has_later_job, now)
    session = parts[0][0]
    return {"id": f"{session[:8]}-{turns[0]['seq']}", "sessions": list(dict.fromkeys(s for s, _ in parts)),
            "title": " ".join(requests[0]["prompt"].split())[:160],
            "started": turns[0]["at"], "ended": turns[-1]["at"], "status": status, "end_state": end_state,
            "n_requests": len(requests), "n_turns": len(turns),
            "files": sorted({f for t in turns for f in t["files"]}),
            "has_file_product": any(t["files"] for t in turns),
            "skills": sorted({s for t in turns for s in t["skills"]}),
            "commits": sum(t["commit"] for t in turns),
            "tok_in": sum(t["tok_in"] for t in turns), "tok_out": sum(t["tok_out"] for t in turns),
            "harness": harness_at(turns[0]["at"], releases),
            "requests": [{**r, "session": s} for s, reqs in parts for r in reqs]}


def assemble(sessions: list[tuple[str, list[dict], str]], verdicts: dict, releases: list[dict],
             now: datetime) -> list[dict]:
    """`sessions` = [(mã phiên, các lượt, mã phiên mẹ)] theo thứ tự thời gian → danh sách việc."""
    chains: list[list[tuple[str, list[dict]]]] = []
    tail: dict[str, int] = {}                         # mã phiên → vị trí việc cuối của phiên đó
    for session, turns, parent in sessions:
        step_pairs(turns)
        for turn in turns:
            if turn.get("step_key") in verdicts:
                turn["step"] = verdicts[turn["step_key"]]
        requests = group_requests(turns)
        carry = parent in tail and bool(requests) and not opens_job(requests[0])   # phiên con mở việc mới thì không ghép
        for i, group in enumerate(split_jobs(requests, carry)):
            if i == 0 and carry:
                chains[tail[parent]].append((session, group))
                tail[session] = tail[parent]
            else:
                chains.append([(session, group)])
                tail[session] = len(chains) - 1
    last_of = {s: i for s, i in tail.items()}
    jobs = []
    for i, parts in enumerate(chains):
        later = any(last_of.get(s, i) > i for s, _ in parts)
        jobs.append(make_job(parts, releases, later, now))
    return jobs


# ---------------------------------------------------------------- đọc, ghi kho

def load(path: Path = JOB_FILE) -> list[dict]:
    """Đọc một sổ mỗi dòng một JSON. Dòng hỏng (ghi dở) bị bỏ qua và báo ra stderr, không làm sập cả ca."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    rows = []
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            print(f"cảnh báo: {path.name} dòng {n} không đọc được, đã bỏ qua", file=sys.stderr)
    return rows


def write_atomic(path: Path, text: str) -> None:
    """Ghi qua file tạm rồi đổi tên: bị ngắt giữa chừng thì sổ cũ còn nguyên."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def save(jobs: list[dict], path: Path = JOB_FILE) -> None:
    rows = sorted(jobs, key=lambda j: j["started"])
    write_atomic(path, "".join(json.dumps(j, ensure_ascii=False) + "\n" for j in rows))


def load_releases(path: Path = RELEASE_LOG) -> list[dict]:
    return sorted((r for r in load(path) if r.get("at")), key=lambda r: r["at"])


def turn_rows(jobs: list[dict]) -> list[dict]:
    """Mọi lượt của kho, dạng phẳng, cho các bảng điểm đếm theo lượt."""
    return [{**t, "job": j["id"], "session": r.get("session", ""), "ts": t["at"], "wrote_abs": t["files"],
             "wrote": [f.rsplit("/", 1)[-1] for f in t["files"]]}
            for j in jobs for r in j["requests"] for t in r["turns"]]


def reread_set(recent: set[str], old_jobs: list[dict], on_disk: set[str]) -> set[str]:
    """Các phiên phải đọc lại: phiên mới sửa, cộng mọi phiên nằm chung việc với nó trong kho (kể cả phiên
    quá hạn), để việc nối nhiều phiên không mất phần của phiên mẹ. Việc có phiên đã mất transcript thì
    giữ nguyên trong kho: các phiên của việc đó không đọc lại."""
    wanted = set(recent)
    while True:
        grown = wanted | {s for j in old_jobs if wanted & set(j["sessions"]) for s in j["sessions"]}
        if grown == wanted:
            break
        wanted = grown
    frozen = {s for j in old_jobs if set(j["sessions"]) - on_disk for s in j["sessions"]}
    return (wanted & on_disk) - frozen


def build(days: int = DEFAULT_DAYS, judge: bool = False, out: Path = JOB_FILE,
          now: datetime | None = None) -> tuple[list[dict], dict]:
    """Đọc transcript `days` ngày gần nhất, dựng lại việc của các phiên đó, giữ việc của phiên cũ hơn."""
    now = now or datetime.now(timezone.utc)
    cutoff = time.time() - days * 86400
    every = {p.stem: p for d in TRANSCRIPT_DIRS for p in Path(d).glob("*.jsonl")}
    old = load(out)
    wanted = reread_set({s for s, p in every.items() if p.stat().st_mtime >= cutoff}, old, set(every))
    seen: set = set()
    lint_cache: dict = {}
    sessions = []
    for stem in sorted(wanted):
        turns, parent = scan_session(every[stem], seen, lint_cache)
        if turns:
            sessions.append((stem, turns, parent))
    sessions.sort(key=lambda s: s[1][0]["at"])        # phiên mẹ trước phiên con, theo giờ lượt đầu
    pairs = [pair for _, turns, _ in sessions for pair in step_pairs(turns)]
    cache, stats = step_judge.load_cache(), {}
    if judge:
        cache, stats = step_judge.judge(pairs, cache)
        step_judge.save_cache(cache)
    fresh = assemble(sessions, cache, load_releases(), now)
    reread = {s for s, _, _ in sessions}
    kept = [j for j in old if not reread & set(j["sessions"])]
    jobs = kept + fresh
    save(jobs, out)
    return jobs, {"phien": len(sessions), "viec": len(fresh), "giu_lai": len(kept),
                  "buoc_chua_phan": sum(p["key"] not in cache for p in pairs), **stats}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS)
    ap.add_argument("--judge", action="store_true", help="cho model rẻ phán các bước nối chưa phán")
    args = ap.parse_args()
    jobs, stats = build(args.days, args.judge)
    states = Counter(j["status"] for j in jobs)
    print(f"{len(jobs)} việc ({stats['viec']} dựng lại từ {stats['phien']} phiên, {stats['giu_lai']} giữ từ kho) · "
          f"{states[OPEN]} đang mở, {states[CLOSED]} đã chốt, {states[STALLED]} dừng · "
          f"{stats['buoc_chua_phan']} bước nối chưa phán → {JOB_FILE}")
    if "moi" in stats:
        print(f"  phán bước nối: {stats['moi']} bước phán mới, {stats['loi']} bước model trả sai khuôn, "
              f"{stats['con_lai']} bước còn chờ đêm sau")


if __name__ == "__main__":
    main()
