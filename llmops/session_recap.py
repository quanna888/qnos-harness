"""Sinh recap phiên bằng LLM (Haiku) — chạy OFFLINE lúc build dashboard.

Nguyên tắc: không chạy trong lượt; chỉ đọc vết đã gom (traces/turn-traces.jsonl)
rồi viết 2–3 câu "phiên đang làm gì · đã làm được gì · đang chờ gì".
Cache traces/session-recap.json theo (mã phiên, số lượt) — phiên không có lượt mới
thì không tốn token lại. Máy không mạng / CLI lỗi → giữ recap cũ hoặc bỏ trống.

Tắt sinh mới (chỉ dùng cache): QNOS_RECAP=0 make dashboard
"""
from __future__ import annotations

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

from .config import TRACES_DIR

RECAP_FILE = TRACES_DIR / "session-recap.json"
MODEL = "claude-haiku-4-5-20251001"
TIMEOUT_S = 120
PARALLELISM = 4


def _prompt_of(turns: list[dict]) -> str:
    """Ghép đề bài cho LLM từ vết một phiên: lệnh các lượt + file ghi + câu chốt cuối."""
    command = []
    for l in turns:
        p = " ".join((l.get("prompt") or "").split())
        if p:
            command.append(f"Lượt {l.get('seq')}: {p[:250]}")
    if len(command) > 40:  # phiên dài: giữ mở đầu (việc gì) + đoạn cuối (đến đâu)
        command = command[:8] + ["…"] + command[-30:]

    files: dict[str, int] = {}
    for l in turns:
        for f in l.get("wrote") or []:
            files[f] = files.get(f, 0) + 1
    top = " · ".join(f for f, _ in sorted(files.items(), key=lambda x: -x[1])[:6])

    final = ""
    for l in reversed(turns):
        for e in reversed((l.get("o") or {}).get("agent") or []):
            if e.get("n") == "trả lời" and e.get("c"):
                final = e["c"][:1200]
                break
        if final:
            break

    return (
        "Đọc vết một phiên làm việc Claude Code dưới đây rồi viết recap 2–3 câu"
        " tiếng Việt: phiên đang làm việc gì, đã làm được những gì chính,"
        " và đang chờ / còn dở gì. Viết thẳng nội dung recap, không mở đầu,"
        " không markdown, không gạch đầu dòng.\n\n"
        "Các lệnh người dùng theo lượt:\n" + "\n".join(command)
        + (f"\n\nFile đã ghi nhiều nhất: {top}" if top else "")
        + (f"\n\nCâu trả lời chốt của lượt cuối:\n{final}" if final else "")
    )


def _call_llm(prompt_of: str) -> str | None:
    try:
        r = subprocess.run(
            ["claude", "-p", "--model", MODEL],
            input=prompt_of, capture_output=True, text=True, timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    return out if r.returncode == 0 and out else None


def load_recaps(sessions: list[dict], call_fn=None) -> None:
    """Gắn s['recap'] cho từng phiên; sinh mới cho phiên thiếu / có lượt mới."""
    call_fn = call_fn or _call_llm
    cache: dict[str, dict] = {}
    if RECAP_FILE.exists():
        try:
            cache = json.loads(RECAP_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    newly_generated = os.environ.get("QNOS_RECAP", "1") != "0"
    needs_generate = []
    for s in sessions:
        key = s["turns"][0].get("session_full") or s["id8"]
        s["_recap_key"] = key
        cu = cache.get(key)
        if cu and cu.get("n") == len(s["turns"]):
            s["recap"] = cu.get("recap") or ""
        else:
            s["recap"] = (cu or {}).get("recap") or ""  # tạm giữ bản cũ nếu có
            if newly_generated:
                needs_generate.append(s)

    if needs_generate:
        print(f"  recap: sinh {len(needs_generate)} phiên (model {MODEL})…")
        with ThreadPoolExecutor(max_workers=PARALLELISM) as pool:
            result = list(pool.map(lambda s: call_fn(_prompt_of(s["turns"])), needs_generate))
        for s, recap in zip(needs_generate, result):
            if recap:
                s["recap"] = recap
                cache[s["_recap_key"]] = {"n": len(s["turns"]), "recap": recap}
        TRACES_DIR.mkdir(exist_ok=True)
        RECAP_FILE.write_text(
            json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

    for s in sessions:
        s.pop("_recap_key", None)
