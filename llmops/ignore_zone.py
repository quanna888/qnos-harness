"""Máy dò: một sự kiện tool có ĐỌC thư mục thùng rác mềm `98 Ignore/` không.

Chỉ tính khi vùng cấm là đường dẫn được đọc. Nhắc tên vùng không phải là đọc nó:
lời cấm trong lời giao việc, mệnh đề loại trừ (grep -v, --exclude, -not -path,
find -prune, pathspec ':!', phép thử `in` / `not ... startswith(` trong mã), mẫu
tìm của grep, chữ trong echo/printf, chú thích `#`, thân heredoc ghi ra file hay
lời commit. Mọi phép xét làm trên TỪNG ĐOẠN LỆNH (giữa |, ;, &&, xuống dòng nằm
ngoài dấu nháy), để mệnh đề loại trừ của lệnh này không che lệnh đọc kế bên.
"""

from __future__ import annotations

import re

MARKER = "98 ignore"
READ_TOOLS = {"Read", "NotebookRead", "Grep", "Glob", "Bash"}
EXCLUDE_BEFORE = ("grep -v", "--exclude", "-not -path", ":!")
EXCLUDE_AFTER = re.compile(r"""^[/*]*['"]?\s*(\\\)\s*)?-prune|^['"]\s+(not\s+)?in\s""")
NOT_STARTSWITH = re.compile(r"""not\s+\S*startswith\(\(?\s*['"]?$""")
HEREDOC = re.compile(r"""<<-?\s*['"]?(\w+)['"]?""")
SEPARATOR = re.compile(r"\|\||&&|[|;\n]")
TEXT_SINK_WORDS = {"cat", "tee"}


def _scan(cmd: str) -> tuple[list[dict], list[tuple[int, int]]]:
    """Một lượt quét ngoài dấu nháy: danh sách đoạn lệnh (mỗi đoạn có token)
    và các khoảng chú thích `#`."""
    segments, comments = [], []
    seg = {"start": 0, "tokens": [], "sep": ""}
    quote, tok_start, i, n = None, None, 0, len(cmd)

    def close_token(end: int) -> None:
        nonlocal tok_start
        if tok_start is not None:
            seg["tokens"].append((tok_start, end, cmd[tok_start:end]))
            tok_start = None

    while i < n:
        ch = cmd[i]
        if quote:
            if ch == "\\" and quote == '"':
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        sep = SEPARATOR.match(cmd, i)
        if sep:
            close_token(i)
            seg["end"], seg["sep"] = i, sep.group(0)
            segments.append(seg)
            seg = {"start": sep.end(), "tokens": [], "sep": ""}
            i = sep.end()
            continue
        if ch.isspace():
            close_token(i)
        elif ch == "#" and tok_start is None:
            end = cmd.find("\n", i)
            end = n if end == -1 else end
            comments.append((i, end))
            i = end
            continue
        else:
            if tok_start is None:
                tok_start = i
            if ch in "'\"":
                quote = ch
            elif ch == "\\":
                i += 2
                continue
        i += 1
    close_token(n)
    seg["end"] = n
    segments.append(seg)
    return segments, comments


def _words(tokens: list[tuple[int, int, str]]) -> list[str]:
    return [t[2].strip("'\"") for t in tokens]


def _mask_text_heredocs(cmd: str) -> str:
    """Thay thân heredoc đổ vào cat/tee/git commit bằng khoảng trắng (giữ vị trí)."""
    out, last = list(cmd), 0
    for m in HEREDOC.finditer(cmd):
        if m.start() < last:
            continue
        line_start = cmd.rfind("\n", 0, m.start()) + 1
        owner_segs, _ = _scan(cmd[line_start:m.start()])
        words = _words(owner_segs[-1]["tokens"]) if owner_segs else []
        body_start = cmd.find("\n", m.end())
        if body_start == -1:
            continue
        end = re.search(rf"^\s*{re.escape(m.group(1))}\s*$", cmd[body_start + 1:], re.M)
        stop = body_start + 1 + end.start() if end else len(cmd)
        last = stop
        is_text = (words[:1] and words[0] in TEXT_SINK_WORDS) or words[:2] == ["git", "commit"]
        if is_text:
            for k in range(body_start + 1, stop):
                if out[k] != "\n":
                    out[k] = " "
    return "".join(out)


def _grep_pattern_index(words: list[str]) -> int | None:
    """Vị trí token là MẪU TÌM trong đoạn lệnh grep/rg; None nếu không phải grep."""
    if words[:2] == ["git", "grep"]:
        skip = 2
    elif words[:1] and words[0] in {"grep", "egrep", "rg"}:
        skip = 1
    else:
        return None
    for k in range(skip, len(words)):
        if words[k] == "-e":
            return k + 1
        if not words[k].startswith("-"):
            return k
    return None


def _occurrence_is_read(cmd: str, pos: int, seg: dict) -> bool:
    before = cmd[seg["start"]:pos][-60:]
    after = cmd[pos + len(MARKER):pos + len(MARKER) + 40]
    if any(x in before for x in EXCLUDE_BEFORE) or EXCLUDE_AFTER.match(after):
        return False
    if NOT_STARTSWITH.search(before):
        return False
    tokens = seg["tokens"]
    words = _words(tokens)
    idx = next((k for k, t in enumerate(tokens) if t[0] <= pos < t[1]), None)
    if not words or idx is None:
        return True
    seg_text = cmd[seg["start"]:seg["end"]]
    if words[0] in {"cp", "mv"} and idx == len(tokens) - 1:
        return False  # chuyển file VÀO thùng rác mềm là dùng đúng cách
    if words[0] in {"echo", "printf"}:
        return "$(" in seg_text or "`" in seg_text or seg["sep"] == "|"
    return idx != _grep_pattern_index(words)


def bash_reads_ignore(cmd: str) -> bool:
    low = _mask_text_heredocs(cmd.lower().replace("\\ ", " "))
    segments, comments = _scan(low)
    for m in re.finditer(re.escape(MARKER), low):
        pos = m.start()
        if any(a <= pos < b for a, b in comments):
            continue
        seg = next((s for s in segments if s["start"] <= pos < s["end"]), None)
        if seg is None or _occurrence_is_read(low, pos, seg):
            return True
    return False


def touches_ignore(event: dict) -> bool:
    tool = event.get("tool")
    if tool not in READ_TOOLS:
        return False
    text = (event.get("text") or "").lower()
    if tool == "Bash":
        return bash_reads_ignore(event.get("text") or "")
    if MARKER in (event.get("read_path") or "").lower():
        return True
    if tool == "Glob":
        return MARKER in text
    if "read_path" in event:
        return False  # đã biết đường dẫn đọc; phần còn lại là mẫu tìm
    return any(MARKER in seg and "/" in seg for seg in text.split(" | "))
