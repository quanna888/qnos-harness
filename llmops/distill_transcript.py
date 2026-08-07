"""Kênh chưng transcript — hạng mục 3 ticket Nhịp bảo trì đêm: pha gọi model
của ca đêm, đúc bài học ứng viên từ transcript trong ngày vào kho instinct.

Hai tầng đúng thiết kế ticket (kinh tế token: lọc đọc đề bài NGẮN, chưng mới
đọc đề bài giàu):
  1. LỌC — model rẻ (Haiku) chấm "phiên này có bài học đáng đúc không" trên
     digest ngắn; verdict cache theo (phiên, số lượt) ở traces/distill-transcript-cache.json
     — phiên không có lượt mới thì không bao giờ tốn token lại.
  2. CHƯNG — chỉ phiên đáng giá, tối đa TRẦN phiên mỗi lần chạy
     (QNOS_NIGHT_DISTILL_CAP, mặc định 5): model đọc digest giàu (vi phạm, file
     ghi, hook lỗi) → trả JSON bài học; mỗi bài thành instinct ứng viên
     nguồn "transcript", tin cậy khởi điểm thấp, vet tra ngược được về phiên.

Cửa ra giữ nguyên luật vòng học: instinct chỉ được tiêm khi tin cậy ≥ 0.7 —
ứng viên máy chưng khởi điểm 0.35 KHÔNG tự vào đầu phiên; đường lên là Giám đốc
xác nhận vào sổ tay (kênh tay 0.9) hoặc cụm ≥ 3 bằng chứng ở lệnh --suggest
của vòng học. Mọi vật hóa qua release gate.

Chạy:  python3 -m llmops.distill_transcript             # trong ca đêm (night_shift gọi)
       python3 -m llmops.distill_transcript --cap 2    # đổi trần phiên chưng
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import TRACE_FILE, TRACES_DIR
from llmops.learning_loop import _id, cut_at_sentence, read_store, write_store, add_to_store

CACHE_FILE = TRACES_DIR / "distill-transcript-cache.json"
MODEL = "claude-haiku-4-5-20251001"
TIMEOUT_S = 120
CONFIDENCE_TRANSCRIPT = 0.35     # ứng viên máy chưng — dưới ngưỡng tiêm 0.7, chờ xác nhận
MIN_LESSON_LEN = 30


# ---------------------------------------------------------------- hàm thuần

def extract_json(out: str) -> dict | None:
    """Bóc JSON từ output model — chịu được fence ```json và chữ thừa quanh."""
    m = re.search(r"\{.*\}", out, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def prompt_for_filter(session: dict) -> str:
    """Đề bài tầng LỌC — ngắn: chỉ lệnh các lượt."""
    command = []
    for l in session["turns"][:25]:
        p = " ".join((l.get("prompt") or "").split())
        if p:
            command.append(f"- {p[:150]}")
    return (
        "Dưới đây là các lệnh người dùng trong một phiên làm việc Claude Code "
        "trên vault tri thức. Phiên có khả năng chứa BÀI HỌC đáng đúc thành "
        "phản xạ cho các phiên sau không (người dùng sửa sai cho AI, quy ước "
        "mới được chốt, lỗi lặp lại)? Phiên thuần hỏi-đáp, chạy việc trơn tru "
        "không va vấp thì KHÔNG đáng. Trả đúng một JSON: "
        '{"worthwhile": true|false, "reason": "một câu"}\n\n' + "\n".join(command)
    )


def prompt_for_distill(session: dict) -> str:
    """Đề bài tầng CHƯNG — giàu: lệnh + vi phạm máy chấm + file ghi."""
    line = []
    for l in session["turns"][:40]:
        p = " ".join((l.get("prompt") or "").split())[:200]
        part = [f"Lượt {l.get('seq')}: {p}"]
        for v in (l.get("violations") or [])[:3]:
            if isinstance(v, dict):
                part.append(f"  [máy chấm] {v.get('kind', '')}: {str(v.get('detail', ''))[:100]}")
            else:
                part.append(f"  [máy chấm] {str(v)[:100]}")
        if l.get("wrote"):
            part.append(f"  [ghi] {' · '.join(str(g).split('/')[-1] for g in l['wrote'][:4])}")
        line.append("\n".join(part))
    return (
        "Đọc vết một phiên làm việc Claude Code trên vault tri thức (lệnh người "
        "dùng, vi phạm do máy chấm, file đã ghi). Đúc ra 0–3 BÀI HỌC NGUYÊN TỬ "
        "đáng thành phản xạ cho các phiên sau — mỗi bài một câu mệnh lệnh cụ thể "
        "(khi X thì làm Y trước), KHÔNG chép mô tả công việc, KHÔNG bài học "
        "hiển nhiên. Không có gì đáng đúc thì trả danh sách rỗng. Trả đúng một "
        'JSON: {"lesson": [{"content": "…", "trace": "lượt nào / dấu hiệu nào"}]}\n\n'
        + "\n\n".join(line)
    )


def instinct_variant(lesson: list[dict], session8: str, now: datetime) -> list[dict]:
    """Bài học từ model → instinct ứng viên; bỏ bài rỗng / quá ngắn."""
    ra = []
    for b in lesson:
        content = cut_at_sentence(" ".join(str(b.get("content", "")).split()))
        if len(content) < MIN_LESSON_LEN:
            continue
        ra.append({"id": _id(content), "content": content, "source": "transcript",
                   "confidence": CONFIDENCE_TRANSCRIPT, "status": "alive",
                   "trace": (f"chưng từ phiên {session8} ngày {now:%Y-%m-%d}"
                           f" — {str(b.get('trace', ''))[:120]}")})
    return ra


def pick_sessions_to_process(sessions: list[dict], cache: dict, cap: int) -> list[dict]:
    """Phiên chưa có verdict cho số lượt hiện tại, lấy tối đa `tran`."""
    ra = []
    for p in sessions:
        cu = cache.get(p["session_full"])
        if cu and cu.get("n") == len(p["turns"]):
            continue
        ra.append(p)
    return ra[:cap]


# ------------------------------------------------------------- máy chạy

def _call_llm(prompt_of: str) -> str | None:
    try:
        r = subprocess.run(["claude", "-p", "--model", MODEL],
                           input=prompt_of, capture_output=True, text=True,
                           timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    return out if r.returncode == 0 and out else None


def _gather_sessions() -> list[dict]:
    if not TRACE_FILE.exists():
        return []
    group: dict[str, dict] = {}
    for line in TRACE_FILE.read_text(encoding="utf-8").splitlines():
        try:
            l = json.loads(line)
        except json.JSONDecodeError:
            continue
        key = l.get("session_full") or l.get("session", "?")
        p = group.setdefault(key, {"session_full": key,
                                  "session": l.get("session", key[:8]), "turns": []})
        p["turns"].append(l)
    return sorted(group.values(), key=lambda p: -len(p["turns"]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int,
                    default=int(os.environ.get("QNOS_NIGHT_DISTILL_CAP", "5")),
                    help="trần số phiên xử lý mỗi lần chạy")
    args = ap.parse_args()

    cache: dict = {}
    if CACHE_FILE.exists():
        try:
            cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    to_process = pick_sessions_to_process(_gather_sessions(), cache, args.cap)
    now = datetime.now()
    n_filtered_out = n_distilled = 0
    candidates: list[dict] = []

    for p in to_process:
        verdict = extract_json(_call_llm(prompt_for_filter(p)) or "")
        worthwhile = bool(verdict and verdict.get("worthwhile"))
        cache[p["session_full"]] = {"n": len(p["turns"]), "worthwhile": worthwhile,
                                  "at": now.isoformat(timespec="seconds")}
        if not worthwhile:
            n_filtered_out += 1
            continue
        result = extract_json(_call_llm(prompt_for_distill(p)) or "")
        n_distilled += 1
        if result:
            candidates += instinct_variant(result.get("lesson") or [], p["session"], now)

    added = 0
    if candidates:
        store, added, _ = add_to_store(read_store(), candidates)
        write_store(store)

    TRACES_DIR.mkdir(exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print(f"chưng transcript: {len(to_process)} phiên xét · {n_filtered_out} lọc bỏ ở tầng rẻ · "
          f"{n_distilled} được chưng · {added} instinct ứng viên mới vào kho")


if __name__ == "__main__":
    main()
