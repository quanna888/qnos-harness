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
SO_LUONG_SONG_SONG = 4


def _de_bai(luot: list[dict]) -> str:
    """Ghép đề bài cho LLM từ vết một phiên: lệnh các lượt + file ghi + câu chốt cuối."""
    lenh = []
    for l in luot:
        p = " ".join((l.get("prompt") or "").split())
        if p:
            lenh.append(f"Lượt {l.get('stt')}: {p[:250]}")
    if len(lenh) > 40:  # phiên dài: giữ mở đầu (việc gì) + đoạn cuối (đến đâu)
        lenh = lenh[:8] + ["…"] + lenh[-30:]

    files: dict[str, int] = {}
    for l in luot:
        for f in l.get("ghi") or []:
            files[f] = files.get(f, 0) + 1
    top = " · ".join(f for f, _ in sorted(files.items(), key=lambda x: -x[1])[:6])

    chot = ""
    for l in reversed(luot):
        for e in reversed((l.get("o") or {}).get("agent") or []):
            if e.get("n") == "trả lời" and e.get("c"):
                chot = e["c"][:1200]
                break
        if chot:
            break

    return (
        "Đọc vết một phiên làm việc Claude Code dưới đây rồi viết recap 2–3 câu"
        " tiếng Việt: phiên đang làm việc gì, đã làm được những gì chính,"
        " và đang chờ / còn dở gì. Viết thẳng nội dung recap, không mở đầu,"
        " không markdown, không gạch đầu dòng.\n\n"
        "Các lệnh người dùng theo lượt:\n" + "\n".join(lenh)
        + (f"\n\nFile đã ghi nhiều nhất: {top}" if top else "")
        + (f"\n\nCâu trả lời chốt của lượt cuối:\n{chot}" if chot else "")
    )


def _goi_llm(de_bai: str) -> str | None:
    try:
        r = subprocess.run(
            ["claude", "-p", "--model", MODEL],
            input=de_bai, capture_output=True, text=True, timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    return out if r.returncode == 0 and out else None


def nap_recap(sessions: list[dict], goi=None) -> None:
    """Gắn s['recap'] cho từng phiên; sinh mới cho phiên thiếu / có lượt mới."""
    goi = goi or _goi_llm
    cache: dict[str, dict] = {}
    if RECAP_FILE.exists():
        try:
            cache = json.loads(RECAP_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    sinh_moi = os.environ.get("QNOS_RECAP", "1") != "0"
    can_sinh = []
    for s in sessions:
        key = s["luot"][0].get("phien_full") or s["id8"]
        s["_recap_key"] = key
        cu = cache.get(key)
        if cu and cu.get("n") == len(s["luot"]):
            s["recap"] = cu.get("recap") or ""
        else:
            s["recap"] = (cu or {}).get("recap") or ""  # tạm giữ bản cũ nếu có
            if sinh_moi:
                can_sinh.append(s)

    if can_sinh:
        print(f"  recap: sinh {len(can_sinh)} phiên (model {MODEL})…")
        with ThreadPoolExecutor(max_workers=SO_LUONG_SONG_SONG) as pool:
            ket_qua = list(pool.map(lambda s: goi(_de_bai(s["luot"])), can_sinh))
        for s, recap in zip(can_sinh, ket_qua):
            if recap:
                s["recap"] = recap
                cache[s["_recap_key"]] = {"n": len(s["luot"]), "recap": recap}
        TRACES_DIR.mkdir(exist_ok=True)
        RECAP_FILE.write_text(
            json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

    for s in sessions:
        s.pop("_recap_key", None)
