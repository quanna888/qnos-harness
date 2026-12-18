"""Máy phán cùng việc: Episode sau có đang làm tiếp cùng việc với Episode trước nó không.

Bảng việc bị sửa theo skill (`llmops/skill_corrections.py`) cho Episode chưa gọi skill làm ra
sản phẩm lần ngược chuỗi tiếp nối (`follows` của đoạn đầu) để nhận skill của việc gốc. Claude
khai "tiếp nối" cho gần như mọi lượt, kể cả khi Giám đốc đã chuyển sang việc khác trong cùng
phiên, nên chuỗi trôi: ca 0eed9f61-160 (điền số bộ công cụ QT 9.5.2) đi ngược 32 bước về một
việc dựng bộ chấm có gọi write-document. Quyết định 18/12/2026: ở mỗi bước của chuỗi, Haiku
đọc đoạn trước và đoạn sau rồi phán cùng việc hay khác việc; khác việc thì chuỗi dừng.

- Một bước là cặp (Episode sau, Episode trước nó trên chuỗi), chỉ lập cho Episode sau chưa gọi
  skill sản phẩm và có chuỗi dẫn tới một skill sản phẩm, vì chỉ những bước đó đổi kết quả.
- Kết quả nhớ ở `traces/same-task-judge.json` theo băm của nội dung đưa model; bước đã phán không tốn lại.
- Mỗi lần chạy phán mới tối đa `QNOS_SAME_TASK_MAX` bước (mặc định 600), mới nhất trước; bước
  chưa phán thì chuỗi đi tiếp như cũ, và số bước đó được báo ra.
Chạy kèm:  python3 -m llmops.skill_corrections
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from llmops.config import TRACES_DIR
from llmops.correction_judge import PARALLELISM, _call

CACHE_FILE = TRACES_DIR / "same-task-judge.json"
DEFAULT_CAP = 600
PROMPT_HEAD = 500
REPLY_TAIL = 1200
REPLY_HEAD = 800

PROMPT = """Bạn đọc hai đoạn liên tiếp trong một phiên làm việc giữa Giám đốc và trợ lý AI. Hãy cho biết ĐOẠN SAU có đang làm tiếp CÙNG MỘT VIỆC với ĐOẠN TRƯỚC không.

Cùng việc khi đoạn sau vẫn làm trên cùng sản phẩm hoặc cùng mục tiêu của đoạn trước: sửa tiếp cùng văn bản, cùng bộ slide, cùng bản thiết kế; trả lời câu hỏi trợ lý vừa nêu; commit hay phát hành phần vừa làm.
Luôn tính là cùng việc:
- Câu lệnh mở của đoạn sau chỉ là một con số, một lựa chọn hay một lời đồng ý ngắn ("1", "3", "ok", "làm đi", "commit đi"): đó là trả lời câu hỏi hoặc ra lệnh tiếp cho việc của đoạn trước.
- Đoạn sau làm trên cùng một bộ slide, cùng một văn bản hay cùng một file với đoạn trước, kể cả khi thêm slide mới, mục mới hay sửa phần khác của nó.
Khác việc khi đoạn sau chuyển sang sản phẩm hoặc mục tiêu khác, kể cả khi vẫn cùng chủ đề lớn.

ĐOẠN TRƯỚC:
<<<
{prev}
>>>

ĐOẠN SAU:
<<<
{next}
>>>

Trả về DUY NHẤT một khối JSON:
{{"cung_viec": true hoặc false, "ly_do": "một câu"}}"""


def _turns(e: dict) -> list[dict]:
    return [t for s in sorted(e.get("segments") or [], key=lambda s: s.get("started", ""))
            for t in s.get("turns") or []]


def _files(e: dict) -> str:
    return ", ".join(sorted({Path(f).name for t in _turns(e) for f in t.get("files") or []})) or "không"


def describe_prev(e: dict) -> str:
    turns = _turns(e)
    first = (turns[0].get("prompt") or "")[:PROMPT_HEAD] if turns else ""
    last = (turns[-1].get("reply") or "")[-REPLY_TAIL:] if turns else ""
    return (f"Câu lệnh mở: {first}\nSkill đã gọi: {', '.join(e.get('skills') or []) or 'không'}\n"
            f"File đã ghi: {_files(e)}\nĐuôi câu trả lời cuối: {last}")


def describe_next(e: dict) -> str:
    turns = _turns(e)
    first = (turns[0].get("prompt") or "")[:PROMPT_HEAD] if turns else ""
    reply = (turns[0].get("reply") or "")[:REPLY_HEAD] if turns else ""
    return f"Câu lệnh mở: {first}\nĐầu câu trả lời: {reply}\nFile đã ghi: {_files(e)}"


def links(episodes: list[dict]) -> list[dict]:
    """Các bước cần phán: Episode chưa gọi skill sản phẩm và Episode đứng trước nó trên chuỗi."""
    from llmops.skill_corrections import _clean, _inherited, _product
    by_seg = {s["id"]: e for e in episodes for s in e.get("segments") or [] if s.get("id")}
    out = []
    for e in episodes:
        if _product(_clean(e.get("skills"))) or not _inherited(e, by_seg, None):
            continue
        first = min(e.get("segments") or [], key=lambda s: s.get("started", ""), default=None)
        prev = by_seg.get((first or {}).get("follows") or "")
        if prev is None or prev is e:
            continue
        prev_text, next_text = describe_prev(prev), describe_next(e)
        out.append({"next": e["id"], "prev": prev["id"], "at": e.get("started", ""),
                    "prev_text": prev_text, "next_text": next_text,
                    "key": hashlib.sha1(f"{prev_text}\0{next_text}".encode()).hexdigest()[:20]})
    return out


def prompt_of(link: dict) -> str:
    return PROMPT.format(prev=link["prev_text"], next=link["next_text"])


def parse(out: str) -> dict | None:
    found = re.search(r"\{.*\}", out or "", re.DOTALL)
    try:
        data = json.loads(found.group(0)) if found else None
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("cung_viec"), bool):
        return None
    return {"cung_viec": data["cung_viec"], "ly_do": str(data.get("ly_do") or "")[:300]}


def judge_links(episodes: list[dict], call_fn=None, cache: dict | None = None,
                cap: int | None = None) -> tuple[dict[str, bool], dict]:
    """Phán các bước chưa có trong bộ nhớ (tối đa `cap`, mới nhất trước). Trả kết quả theo mã
    Episode sau (True: cùng việc) và số đếm. `cache` được cập nhật tại chỗ."""
    call_fn = call_fn or _call
    cache = {} if cache is None else cache
    cap = int(os.environ.get("QNOS_SAME_TASK_MAX", DEFAULT_CAP)) if cap is None else cap
    all_links = links(episodes)
    todo = {l["key"]: l for l in all_links if l["key"] not in cache}
    picked = sorted(todo.values(), key=lambda l: l["at"], reverse=True)[:cap]
    with ThreadPoolExecutor(max_workers=PARALLELISM) as pool:
        outs = list(pool.map(lambda l: call_fn(prompt_of(l)), picked))
    failed = 0
    for l, out in zip(picked, outs):
        v = parse(out or "")
        if v:
            cache[l["key"]] = v
        else:
            failed += 1
    verdicts = {l["next"]: cache[l["key"]]["cung_viec"] for l in all_links if l["key"] in cache}
    stats = {"moi": len(picked) - failed, "cache": len(verdicts) - (len(picked) - failed),
             "loi": failed, "chua_phan": len(all_links) - len(verdicts)}
    return verdicts, stats


def load_cache(path: Path = CACHE_FILE) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_cache(cache: dict, path: Path = CACHE_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def run(episodes: list[dict]) -> dict[str, bool]:
    """Phán các bước mới, lưu bộ nhớ, in số đếm, trả kết quả theo mã Episode sau."""
    cache = load_cache()
    verdicts, stats = judge_links(episodes, cache=cache)
    save_cache(cache)
    print(f"  phán cùng việc: {stats['moi']} bước phán mới, {stats['cache']} bước lấy từ bộ nhớ, "
          f"{stats['loi']} bước model trả sai khuôn, {stats['chua_phan']} bước chưa phán (chuỗi đi tiếp như cũ)")
    return verdicts
