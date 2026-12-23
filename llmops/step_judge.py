"""Máy phán bước nối: một model rẻ đọc câu trả lời trước và câu Giám đốc gõ kế tiếp.

Mỗi lần gọi trả lời hai câu cho cùng một cặp: câu kế tiếp còn thuộc việc đang làm hay đã
sang việc khác (dùng để cắt việc, `llmops/jobs.py`), và câu kế tiếp có phải lời sửa câu trả
lời trước không (một tín hiệu do AI chấm, `llmops/signals.py`). Lời phán của model chưa
được coi là đáp án: nó chỉ cho kết luận "nghi hỏng" tới khi Giám đốc soát ở phiếu tuần.

Kết quả lưu ở traces/step-judge.json theo mã băm của cặp, nên mỗi cặp chỉ tốn một lần gọi.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from llmops.config import TRACES_DIR

CACHE_FILE = TRACES_DIR / "step-judge.json"
MODEL = "claude-haiku-4-5-20251001"
DEFAULT_CAP = 300          # số cặp phán mới mỗi lần chạy; số đề xuất, chưa đo
PARALLELISM = 4
TIMEOUT_S = 90
REPLY_TAIL = 2500
PROMPT_HEAD = 1500

PROMPT = """Bạn đọc một bước trong cuộc làm việc giữa Giám đốc và trợ lý Claude.

Yêu cầu đang làm (câu Giám đốc mở yêu cầu):
<yeu_cau>{ask}</yeu_cau>

Phần cuối câu trả lời của Claude:
<tra_loi>{reply}</tra_loi>

Câu Giám đốc gõ kế tiếp:
<ke_tiep>{prompt}</ke_tiep>

Trả lời hai câu:
1. cung_viec: câu kế tiếp có còn làm ra cùng một sản phẩm với yêu cầu đang làm không. Lời
   duyệt, lời chọn phương án, lời sửa, lệnh commit sản phẩm đó đều là cùng việc. Chỉ là việc
   khác khi Giám đốc chuyển sang một sản phẩm khác.
2. la_cau_sua: câu kế tiếp có chê hoặc sửa câu trả lời của Claude không (nói Claude sai,
   khó hiểu, thiếu, làm không đúng ý). Yêu cầu làm thêm việc mới, lời duyệt, câu hỏi tiếp
   không phải lời sửa.
Nếu la_cau_sua là true, viết "loi" là một câu: Claude đã làm gì khi lẽ ra phải làm gì, bỏ
tên file, con số và chủ đề cụ thể. Nếu false, để "loi" rỗng.

Chỉ in một JSON: {{"cung_viec": true, "la_cau_sua": false, "loi": ""}}"""


def key(ask: str, reply: str, prompt: str) -> str:
    raw = "\x1f".join(" ".join(s.split()) for s in (ask[:300], reply[-REPLY_TAIL:], prompt[:PROMPT_HEAD]))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def parse(out: str | None) -> dict | None:
    found = re.search(r"\{.*\}", out or "", re.DOTALL)
    try:
        data = json.loads(found.group(0)) if found else None
    except ValueError:
        return None
    if not isinstance(data, dict) or not all(isinstance(data.get(k), bool) for k in ("cung_viec", "la_cau_sua")):
        return None
    return {"same_job": data["cung_viec"], "correction": data["la_cau_sua"],
            "error": str(data.get("loi") or "")[:300] if data["la_cau_sua"] else ""}


def call(prompt: str, model: str = MODEL, timeout: int = TIMEOUT_S) -> str | None:
    """Gọi model qua lệnh claude, trong thư mục trống để không nạp luật hay hook của dự án."""
    with tempfile.TemporaryDirectory() as cwd:
        try:
            r = subprocess.run(
                ["claude", "-p", "--model", model, "--no-session-persistence", "--tools", "",
                 "--setting-sources", "project"],
                input=prompt, capture_output=True, text=True, timeout=timeout, cwd=cwd,
                env={**os.environ, "QNOS_CHECK_REPLY_CHILD": "1"})
        except (OSError, subprocess.TimeoutExpired):
            return None
    return r.stdout if r.returncode == 0 else None


def load_cache(path: Path = CACHE_FILE) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_cache(cache: dict, path: Path = CACHE_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def judge(pairs: list[dict], cache: dict, cap: int | None = None, call_fn=None) -> tuple[dict, dict]:
    """Phán các cặp chưa có trong bộ nhớ, mới nhất trước, tối đa `cap` cặp. Trả (bộ nhớ mới, số đếm).
    Mỗi cặp: {"key", "ask", "reply", "prompt", "at"}."""
    call_fn = call_fn or call
    cap = int(os.environ.get("QNOS_STEP_JUDGE_MAX", DEFAULT_CAP)) if cap is None else cap
    todo = {p["key"]: p for p in sorted(pairs, key=lambda p: p.get("at", "")) if p["key"] not in cache}
    batch = list(todo.values())[::-1][:cap]

    def one(p: dict) -> tuple[str, dict | None]:
        text = PROMPT.format(ask=p["ask"][:300], reply=p["reply"][-REPLY_TAIL:], prompt=p["prompt"][:PROMPT_HEAD])
        return p["key"], parse(call_fn(text))

    with ThreadPoolExecutor(max_workers=PARALLELISM) as pool:
        results = list(pool.map(one, batch))
    fresh = {k: v for k, v in results if v}
    stats = {"moi": len(fresh), "loi": len(results) - len(fresh),
             "cache": sum(p["key"] in cache for p in pairs), "con_lai": len(todo) - len(batch)}
    return {**cache, **fresh}, stats
