"""Máy gom Episode — hồ sơ trọn một việc, dựng từ transcript Claude Code.

File này cắt từng phiên thành các ĐOẠN; `llmops/episode_links.py` nối các đoạn của cùng
một việc nằm ở nhiều phiên (chuyển việc, mở phiên theo yêu cầu) thành một Episode.

Một Episode là một yêu cầu người dùng giao, cùng các lượt hỏi đáp, sửa và commit đi
theo nó. Ranh giới lấy từ chính transcript: lượt nào Claude lập một danh sách việc mới
cho app (`update_plan` có `items`) thì mở Episode mới, trừ khi câu lệnh của lượt đó là
câu sửa (câu sửa thuộc hồ sơ của việc đang bị sửa). Lượt không lập danh sách (trả lời
"1", "commit đi") gộp vào Episode đang mở. Episode mở bằng `scope` = `continuation`
ghi `follows` trỏ về Episode trước, vì nó nối tiếp việc đó. Phiên không lập danh sách
lần nào (phiên tự động) thành một Episode.

Mỗi Episode giữ: các lượt (câu lệnh, câu trả lời cuối, bản bị hook chặn nếu có, lý do
chặn, file đã ghi, có commit không), và danh sách ỨNG VIÊN bài kiểm tra. Ứng viên sinh
từ hai tín hiệu:
  - `hook`: hook đọc lại câu trả lời chặn một lượt; mẫu trượt là bản bị chặn, mẫu đạt
    là bản viết lại;
  - `sua`: câu lệnh kế tiếp của người dùng là câu sửa (sai, làm lại, vẫn khó hiểu...);
    mẫu trượt là câu trả lời bị sửa, mẫu đạt là câu trả lời của lượt sau.
Ứng viên chỉ là đề cử: người soát rồi mới thành bài trong bộ bài kiểm tra.

Đầu ra `traces/episodes.jsonl` (gitignore: chứa nội dung phiên thật), mỗi dòng một
Episode đã nối, mang danh sách đoạn trong trường `segments`. Chạy:  python3 -m llmops.episodes [--days 7]
"""

from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path

from llmops import episode_links
from llmops.config import DEFAULT_DAYS, TRACES_DIR, TRANSCRIPT_DIRS

EPISODE_FILE = TRACES_DIR / "episodes.jsonl"
NO_SCOPE = "khong-khai"
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
HOOK_MARK = "Stop hook feedback"
MAX_TEXT = 20000                       # trần độ dài một câu lệnh hoặc câu trả lời giữ lại
# Chỉ giữ dấu hiệu chê câu trả lời trước. "Làm lại", "viết lại", "sửa lại" bị loại vì
# đo trên 14 ngày transcript chúng thường là yêu cầu sửa một file, không phải lời chê.
CORRECTION_RE = re.compile(
    r"(?<!\w)(?<!không )(?<!đừng )(sai(?! số)|khó hiểu|chưa đúng|chưa rõ|không đúng|"
    r"không phải vậy|không phải thế|nhầm(?! lẫn)|vẫn chưa|vẫn khó|chưa hiểu|đọc không hiểu)(?!\w)", re.IGNORECASE)
# Dấu Giám đốc tự gắn khi sửa: nhãn đúng tại nguồn, máy chấm coi là đáp án. Câu nói về chính
# cái dấu ("dựng dấu #sua") không tính.
MARK_RE = re.compile(r"(?<![\w#])(?<!dấu )#s[uưử]a(?![\w])", re.IGNORECASE)
PASTED_RE = re.compile(r"<pasted_content[^>]*>.*?(</pasted_content>|$)", re.DOTALL)
SELF_SLIP_RE = re.compile(r"(?<!\w)(tôi|em|mình) nhầm(?!\w)", re.IGNORECASE)
# Skill chạy theo ba đường: công cụ Skill, lệnh gạch chéo người dùng gõ, đọc thẳng SKILL.md.
COMMAND_RE = re.compile(r"<command-name>/([\w:.-]+)</command-name>")
# Dùng skill = đọc file hoặc chạy script trong bản skill đã cài (`.claude/skills/<tên>/`);
# nguồn skill trong repo harness không có `.claude/` nên việc sửa harness không bị tính.
SKILL_PATH_RE = re.compile(r"\.claude/skills/([^/\s\"']+)/")
# Lệnh gạch chéo sẵn có của Claude Code, không phải skill.
BUILTIN_COMMANDS = frozenset((
    "model", "compact", "clear", "config", "context", "cost", "help", "init", "login", "logout",
    "mcp", "memory", "permissions", "resume", "status", "doctor", "exit", "fast", "effort",
    "plugin", "plugins", "rewind", "usage", "add-dir", "agents", "hooks", "ide", "export",
    "terminal-setup", "vim", "theme", "statusline", "bug", "release-notes", "upgrade", "plan",
    "output-style", "privacy-settings", "todos", "tasks", "feedback", "btw"))
# Thẻ do máy chèn vào vai user (nhắc hệ thống, việc nền xong, lệnh shell cục bộ). Câu
# lệnh mở bằng thẻ khác, ví dụ khối dán `<pasted_content>`, vẫn là lời người dùng.
MACHINE_TAGS = ("<system-reminder", "<task-notification", "<local-command", "<bash-",
                "<side-sessions-event", "<ci-monitor-event", "<user-prompt-submit-hook")
# Khối nhắc hệ thống đứng đầu một tin; phần chữ sau nó (nếu có) mới là lời của người gửi.
LEADING_REMINDERS = re.compile(r"^\s*(?:<system-reminder>.*?</system-reminder>\s*)+", re.DOTALL)
# Lời giao việc mà phiên mẹ gửi cho phiên con đứng sau dòng này.
BRIEF_MARK = "Task (from the session that started this one):"
# Bản ghi vai user mà không phải người dùng gõ: tóm tắt khi nén ngữ cảnh, tin của phiên khác.
NOT_PROMPT = ("This session is being continued", "Another Claude session sent a message")
# Tin người dùng gửi giữa lượt được app bọc trong câu dẫn; bóc lấy lời của người dùng.
MID_TURN = re.compile(r"^The user sent a new message while you were working:\s*(.*?)"
                      r"(?:\n\s*This is how Claude Code surfaces.*)?$", re.DOTALL)


def is_correction(prompt: str) -> bool:
    """Câu lệnh mang dấu hiệu người dùng sửa câu trả lời trước. Chỉ là tín hiệu đề cử."""
    own = PASTED_RE.sub(" ", prompt)          # chữ trong khối dán vào không phải lời chê
    if MARK_RE.search(own):                   # Giám đốc tự gắn dấu #sua
        return True
    own = SELF_SLIP_RE.sub(" ", own)          # người dùng tự nhận nhầm không chê câu trả lời
    return bool(CORRECTION_RE.search(own))


def _texts(content) -> list[str]:
    if isinstance(content, str):
        return [content]
    return [b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]


def _load(line):
    if isinstance(line, dict):
        return line
    try:
        obj = json.loads(line)
    except (TypeError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def parse_events(lines, seen: set | None = None, stem: str = "") -> list[tuple]:
    """Biến các dòng transcript thành chuỗi sự kiện (loại, giá trị, giờ). Bỏ bản ghi của
    agent con, dòng hỏng, bản ghi mang `sessionId` khác `stem` (phiên rẽ nhánh chép lại
    lịch sử phiên mẹ, giữ nguyên mã phiên mẹ), và bản ghi có `uuid` đã gặp trong `seen`.
    `seen` được cập nhật tại chỗ."""
    events = []
    for raw in lines:
        obj = _load(raw)
        # Bản ghi có "hash" mà không có "uuid" là bản chép lại tin cũ sau khi nén ngữ cảnh.
        if not obj or obj.get("isSidechain") or ("hash" in obj and "uuid" not in obj):
            continue
        if stem and obj.get("uuid") and obj.get("sessionId") not in (None, stem):
            continue
        if seen is not None and obj.get("uuid"):
            if obj["uuid"] in seen:
                continue
            seen.add(obj["uuid"])
        msg, at = obj.get("message") or {}, obj.get("timestamp", "")
        role, content = msg.get("role"), msg.get("content")
        queued = _queued_prompt(obj)
        if queued:
            events.append(("queued", queued, at))
        if role == "user":
            for text in _texts(content):
                if text.startswith(HOOK_MARK):
                    events.append(("hook", text, at))
                    continue
                text = LEADING_REMINDERS.sub("", text)
                if BRIEF_MARK in text[:200]:
                    events.append(("brief", text[text.find(BRIEF_MARK) + len(BRIEF_MARK):].strip(), at))
                elif text.strip() and not obj.get("isMeta") and not text.lstrip().startswith(MACHINE_TAGS) \
                        and not text.startswith(NOT_PROMPT):
                    found = MID_TURN.match(text.strip())
                    events.append(("prompt", (found.group(1) if found else text).strip(), at))
        elif role == "assistant" and isinstance(content, list):
            for b in content:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    events.append(("reply", b["text"].strip(), at))
                elif b.get("type") == "tool_use":
                    events.extend(_tool_events(b.get("name", ""), b.get("input") or {}, at))
    # Tin gửi giữa lượt đôi khi có thêm bản ghi user cùng nội dung: giữ một bản.
    typed = {_key(v) for k, v, _ in events if k == "prompt"}
    return [("midturn", v, at) if k == "queued" else (k, v, at)
            for k, v, at in events if k != "queued" or _key(v) not in typed]


def _key(text: str) -> str:
    return " ".join(text.split())[:200]


def _queued_prompt(obj: dict) -> str:
    """Tin người dùng gửi khi Claude đang làm dở lượt: app lưu thành bản ghi đính kèm loại
    `queued_command`. Có tin app ghi thêm bản ghi user, có tin không; cờ `humanTurn` không
    phân biệt được hai ca, nên `parse_events` khử trùng theo nội dung."""
    att = obj.get("attachment") if obj.get("type") == "attachment" else None
    if not isinstance(att, dict) or att.get("type") != "queued_command":
        return ""
    if (att.get("origin") or {}).get("kind") != "human" or att.get("commandMode", "prompt") != "prompt":
        return ""
    return "\n".join(_texts(att.get("prompt"))).strip()


def _tool_events(name: str, inp: dict, at: str) -> list[tuple]:
    if name.endswith("update_plan") and "items" in inp:
        return [("plan", inp.get("scope") or "", at)]
    if name.endswith("start_session") and inp.get("title"):
        return [("spawn", {"title": inp["title"], "initiation": inp.get("initiation", "")}, at)]
    if name.endswith("hand_off_to_session") and inp.get("title"):
        return [("spawn", {"title": inp["title"], "initiation": "handoff"}, at)]
    if name == "Skill" and inp.get("skill"):
        return [("skill", str(inp["skill"]), at)]
    if name in ("Read", "Bash"):
        used = SKILL_PATH_RE.findall(str(inp.get("file_path") or inp.get("command") or ""))
        if used:
            return [("skill", s, at) for s in dict.fromkeys(used)]
    if name in WRITE_TOOLS and (inp.get("file_path") or inp.get("notebook_path")):
        return [("write", inp.get("file_path") or inp.get("notebook_path"), at)]
    if name == "Bash" and re.search(r"\bgit\s+(?:-\S+\s+(?:\S+\s+)?)*commit\b", str(inp.get("command", ""))):
        return [("commit", str(inp["command"])[:200], at)]
    return []


def _hook_name(text: str) -> str:
    found = re.search(r"([\w-]+)\.(?:py|sh|js)\b", text.split("]:", 1)[0])
    return found.group(1) if found else "khong-ro"


def _hook_reasons(text: str) -> list[str]:
    return [line[2:].strip() for line in text.splitlines() if line.startswith("- ")]


def split_turns(events: list[tuple]) -> list[dict]:
    """Cắt chuỗi sự kiện thành lượt: mỗi câu lệnh thật mở một lượt. Hàm thuần."""
    turns: list[dict] = []
    for kind, value, at in events:
        if kind in ("prompt", "brief", "midturn"):
            turns.append({"seq": len(turns) + 1, "at": at, "prompt": value[:MAX_TEXT], "reply": "",
                          "brief": kind == "brief", "midturn": kind == "midturn",
                          "reply_blocked": "", "hook_reasons": [], "hooks": [], "files": [], "commit": False,
                          "new_plan": False, "scope": "", "spawns": [],
                          "skills": [c for c in COMMAND_RE.findall(value) if c not in BUILTIN_COMMANDS]})
            continue
        if not turns:
            continue
        turn = turns[-1]
        if kind == "reply":
            turn["reply"] = value[:MAX_TEXT]
        elif kind == "hook":
            turn["reply_blocked"] = turn["reply_blocked"] or turn["reply"]
            turn["hook_reasons"] += _hook_reasons(value)
            turn["hooks"].append(_hook_name(value))
        elif kind == "write" and value not in turn["files"]:
            turn["files"].append(value)
        elif kind == "commit":
            turn["commit"] = True
        elif kind == "skill" and value not in turn["skills"]:
            turn["skills"].append(value)
        elif kind == "spawn":
            # Tin mới đến giữa lượt khiến Claude chuyển việc đang dở sang phiên khác: việc được
            # chuyển là việc của lượt trước, không phải việc của tin mới.
            moved = value.get("initiation") == "handoff" and turn["midturn"] and len(turns) > 1
            (turns[-2] if moved else turn)["spawns"].append(value)
        elif kind == "plan" and not turn["new_plan"]:
            turn["new_plan"], turn["scope"] = True, value
    return turns


def _candidates(turns: list[dict]) -> list[dict]:
    out = []
    answered = None                       # lượt gần nhất có câu trả lời; lượt rỗng như /model bỏ qua
    for turn in turns:
        if turn["reply_blocked"]:
            out.append({"kind": "hook", "hook": ", ".join(sorted(set(turn["hooks"]))),
                        "turn": turn["seq"], "de": turn["prompt"],
                        "mau_truot": turn["reply_blocked"],
                        "phan_hoi": "\n".join(turn["hook_reasons"]), "mau_dat": turn["reply"]})
        if answered and not turn["brief"] and is_correction(turn["prompt"]):
            out.append({"kind": "sua", "turn": answered["seq"], "de": answered["prompt"],
                        "mau_truot": answered["reply"], "phan_hoi": turn["prompt"],
                        "mau_dat": turn["reply"]})
        if turn["reply"]:
            answered = turn
    return out


def _episode(turns: list[dict], session: str, follows: str) -> dict:
    files = sorted({f for t in turns for f in t["files"]})
    return {"id": f"{session[:8]}-{turns[0]['seq']}", "session": session,
            "scope": turns[0]["scope"] or NO_SCOPE, "follows": follows, "started": turns[0]["at"], "ended": turns[-1]["at"],
            "title": turns[0]["prompt"][:160], "n_turns": len(turns), "files": files,
            "skills": sorted({s for t in turns for s in t["skills"]}),
            "commits": sum(t["commit"] for t in turns),
            "n_hook_blocks": sum(bool(t["reply_blocked"]) for t in turns),
            "n_corrections": sum(is_correction(t["prompt"]) for t in turns[1:] if not t["brief"]),
            "turns": turns, "candidates": _candidates(turns)}


def group_episodes(turns: list[dict], session: str) -> list[dict]:
    """Gom lượt thành Episode: danh sách việc mới mở Episode, trừ lượt mở bằng câu sửa."""
    groups: list[list[dict]] = []
    for turn in turns:
        if not groups or (turn["new_plan"] and not is_correction(turn["prompt"])):
            groups.append([])
        groups[-1].append(turn)
    out: list[dict] = []
    for g in groups:
        follows = out[-1]["id"] if out and g[0]["scope"] == "continuation" else ""
        out.append(_episode(g, session, follows))
    return out


def _lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []


def episodes_from_file(path: Path, seen: set | None = None) -> list[dict]:
    """Các ĐOẠN Episode của một phiên, chưa nối sang phiên khác."""
    return group_episodes(split_turns(parse_events(_lines(path), seen, path.stem)), path.stem)


def build(days: int = DEFAULT_DAYS, out: Path = EPISODE_FILE, judge: bool = False) -> list[dict]:
    """Dựng Episode từ transcript `days` ngày. `judge=True` cho model rẻ chấm lại câu sửa
    (`llmops/correction_judge.py`); mặc định chỉ dùng bộ dò từ khóa."""
    cutoff = time.time() - days * 86400
    # File cũ đọc trước, để phiên mẹ giữ bản ghi gốc và phiên rẽ nhánh chỉ giữ phần mới.
    paths = sorted((p for d in TRANSCRIPT_DIRS for p in Path(d).glob("*.jsonl")
                    if p.stat().st_mtime >= cutoff), key=lambda p: p.stat().st_mtime)
    seen: set = set()
    segments = [e for p in paths for e in episodes_from_file(p, seen)]
    links = episode_links.app_links()
    for p in paths:                       # phiên rẽ nhánh mà app không ghi quan hệ
        parent = p.stem not in links and episode_links.fork_parent(_lines(p), p.stem)
        if parent:
            links[p.stem] = {"parent": parent, "kind": "fork", "title": ""}
    episodes = episode_links.link(segments, links)
    if judge:
        from llmops import correction_judge
        cache = correction_judge.load_cache()
        episodes, stats = correction_judge.judge_all(episodes, cache=cache)
        correction_judge.save_cache(cache)
        print(f"  chấm câu sửa: {stats['moi']} cặp chấm mới, {stats['cache']} cặp lấy từ bộ nhớ, "
              f"{stats['loi']} cặp model trả sai khuôn, {stats['chua_cham']} cặp chưa chấm (lùi về từ khóa); "
              f"{stats['dau_sua']} câu Giám đốc gắn dấu #sua, model bắt được {stats['model_bat']}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in episodes), encoding="utf-8")
    return episodes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS)
    args = ap.parse_args()
    episodes = build(args.days)
    kinds = Counter(c["kind"] for e in episodes for c in e["candidates"])
    multi = sum(len(e["sessions"]) > 1 for e in episodes)
    print(f"{len(episodes)} Episode ({multi} Episode đi qua nhiều phiên) từ "
          f"{len({s for e in episodes for s in e['sessions']})} phiên · "
          f"{sum(e['n_turns'] for e in episodes)} lượt · ứng viên bài kiểm tra: "
          f"{kinds['hook']} từ hook chặn, {kinds['sua']} từ câu sửa → {EPISODE_FILE}")


if __name__ == "__main__":
    main()
