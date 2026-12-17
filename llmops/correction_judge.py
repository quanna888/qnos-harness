"""Máy chấm câu sửa bằng model rẻ: câu kế tiếp của Giám đốc có phải lời sửa câu trả lời trước.

Câu sửa là tín hiệu chính của vòng học (ticket 06, quyết định 17/12/2026). Bộ dò từ khóa
`episodes.CORRECTION_RE` bỏ sót câu sửa viết khác đi, ví dụ "không sửa và chạy lại sự vụ,
luôn tìm điểm chưa hợp lý của cơ chế". Module này cho Haiku đọc từng cặp (đuôi câu trả lời,
câu kế tiếp) và trả: có phải câu sửa, lý do, dạng sửa.

- Cặp lấy trong từng đoạn Episode; câu chỉ gồm chữ số (chọn phương án) không gửi model.
- Kết quả nhớ ở `traces/correction-judge.json` theo băm của cặp; cặp đã chấm không tốn lại.
- Mỗi lần chạy chấm mới tối đa `QNOS_CORRECTION_MAX` cặp (mặc định 300), mới nhất trước;
  cặp chưa chấm lùi về bộ dò từ khóa, và số cặp đó được báo ra.
- Ranh giới Episode vẫn cắt bằng từ khóa trong `episodes.group_episodes`.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from llmops.config import TRACES_DIR
from llmops.episodes import is_correction

CACHE_FILE = TRACES_DIR / "correction-judge.json"
MODEL = "claude-haiku-4-5-20251001"
DEFAULT_CAP = 300
PARALLELISM = 4
TIMEOUT_S = 120
REPLY_TAIL = 3000
PROMPT_HEAD = 1500
CHOICE_RE = re.compile(r"^\s*\d+[\s.,]*$")          # "1", "2." — chọn phương án, không phải lời sửa
DANG = ("sai noi dung", "kho hieu", "sai cach lam", "sai pham vi", "khac")

PROMPT = """Bạn đọc một đoạn hội thoại giữa Giám đốc và trợ lý AI. Hãy cho biết CÂU KẾ TIẾP của Giám đốc có phải là lời sửa câu trả lời hay việc trợ lý vừa làm không.

Là lời sửa khi Giám đốc chỉ ra câu trả lời hoặc việc vừa làm sai, khó hiểu, chưa đúng ý, đi sai hướng, làm thừa hoặc thiếu, hoặc yêu cầu làm khác cách trợ lý đã làm.
Không phải lời sửa khi Giám đốc chọn phương án trợ lý đưa ra, đồng ý, ra lệnh làm tiếp hoặc commit, giao việc mới, hay hỏi thêm mà không chê.

ĐUÔI CÂU TRẢ LỜI CỦA TRỢ LÝ:
<<<
{reply}
>>>

CÂU KẾ TIẾP CỦA GIÁM ĐỐC:
<<<
{prompt}
>>>

Trả về DUY NHẤT một khối JSON. "dang" là một trong: sai noi dung, kho hieu, sai cach lam, sai pham vi, khac.
{{"la_cau_sua": true hoặc false, "ly_do": "một câu", "dang": "..."}}"""


def key(reply: str, prompt: str) -> str:
    return hashlib.sha1(f"{reply[-REPLY_TAIL:]}\0{prompt[:PROMPT_HEAD]}".encode()).hexdigest()[:20]


def pairs(episode: dict) -> list[dict]:
    """Các cặp cần chấm của một Episode: trong từng đoạn, câu lệnh không phải lời giao việc
    giữa phiên, đứng sau một lượt có câu trả lời. Hàm thuần."""
    out = []
    for si, seg in enumerate(episode.get("segments") or []):
        answered = None
        for ti, turn in enumerate(seg.get("turns") or []):
            prompt = turn.get("prompt") or ""
            if answered is not None and not turn.get("brief") and prompt and not CHOICE_RE.match(prompt):
                reply = seg["turns"][answered]["reply"]
                out.append({"seg": si, "turn": ti, "answered": answered, "reply": reply,
                            "prompt": prompt, "at": turn.get("at", ""), "key": key(reply, prompt)})
            if turn.get("reply"):
                answered = ti
    return out


def prompt_of(reply: str, prompt: str) -> str:
    return PROMPT.format(reply=reply[-REPLY_TAIL:], prompt=prompt[:PROMPT_HEAD])


def parse(out: str) -> dict | None:
    found = re.search(r"\{.*\}", out or "", re.DOTALL)
    try:
        data = json.loads(found.group(0)) if found else None
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("la_cau_sua"), bool):
        return None
    dang = data.get("dang") if data.get("dang") in DANG else "khac"
    return {"la_cau_sua": data["la_cau_sua"], "ly_do": str(data.get("ly_do") or "")[:300], "dang": dang}


def _call(prompt: str) -> str | None:
    with tempfile.TemporaryDirectory() as cwd:      # thư mục trống: không nạp luật hay hook của dự án
        try:
            r = subprocess.run(
                ["claude", "-p", "--model", MODEL, "--no-session-persistence", "--tools", "",
                 "--setting-sources", "project"],
                input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=cwd,
                env={**os.environ, "QNOS_CHECK_REPLY_CHILD": "1"})
        except (OSError, subprocess.TimeoutExpired):
            return None
    return r.stdout if r.returncode == 0 else None


def _annotate(episode: dict, verdicts: dict[str, dict]) -> dict:
    """Bản sao Episode với câu sửa tính lại theo model; cặp chưa chấm lùi về từ khóa."""
    ep = copy.deepcopy(episode)
    by_seg: dict[int, list[dict]] = {}
    for p in pairs(episode):
        by_seg.setdefault(p["seg"], []).append(p)
    for si, seg in enumerate(ep.get("segments") or []):
        sua = []
        for p in by_seg.get(si, []):
            v = verdicts.get(p["key"])
            if v:
                seg["turns"][p["turn"]]["correction"] = v
            if (v["la_cau_sua"] if v else is_correction(p["prompt"])):
                sua.append({"kind": "sua", "turn": seg["turns"][p["answered"]]["seq"],
                            "de": seg["turns"][p["answered"]]["prompt"], "mau_truot": p["reply"],
                            "phan_hoi": p["prompt"], "mau_dat": seg["turns"][p["turn"]].get("reply", ""),
                            "dang": v["dang"] if v else "tu-khoa", "ly_do": v["ly_do"] if v else ""})
        seg["candidates"] = [c for c in seg.get("candidates") or [] if c.get("kind") != "sua"] + sua
        seg["n_corrections"] = len(sua)
    segs = ep.get("segments") or []
    ep["n_corrections"] = sum(s["n_corrections"] for s in segs)
    ep["candidates"] = [{**c, "segment": s["id"]} for s in segs for c in s["candidates"]]
    return ep


def judge_all(episodes: list[dict], call_fn=None, cache: dict | None = None,
              cap: int | None = None) -> tuple[list[dict], dict]:
    """Chấm các cặp chưa có trong bộ nhớ (tối đa `cap`, mới nhất trước), trả Episode đã tính
    lại cùng số đếm. `cache` được cập nhật tại chỗ."""
    call_fn = call_fn or _call
    cache = {} if cache is None else cache
    cap = int(os.environ.get("QNOS_CORRECTION_MAX", DEFAULT_CAP)) if cap is None else cap
    todo = {p["key"]: p for e in episodes for p in pairs(e) if p["key"] not in cache}
    picked = sorted(todo.values(), key=lambda p: p["at"], reverse=True)[:cap]
    with ThreadPoolExecutor(max_workers=PARALLELISM) as pool:
        outs = list(pool.map(lambda p: call_fn(prompt_of(p["reply"], p["prompt"])), picked))
    failed = 0
    for p, out in zip(picked, outs):
        v = parse(out or "")
        if v:
            cache[p["key"]] = v
        else:
            failed += 1
    all_keys = {p["key"] for e in episodes for p in pairs(e)}
    stats = {"moi": len(picked) - failed, "cache": len(all_keys & cache.keys()) - (len(picked) - failed),
             "loi": failed, "chua_cham": len(all_keys - cache.keys())}
    return [_annotate(e, cache) for e in episodes], stats


def load_cache(path: Path = CACHE_FILE) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_cache(cache: dict, path: Path = CACHE_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def sample(episodes: list[dict], cache: dict, n: int = 30, seed: int = 17) -> list[dict]:
    """Mẫu cho người soát: trước hết các cặp model và từ khóa chấm khác nhau, phần còn lại
    rút ngẫu nhiên (hạt giống cố định) trong các cặp hai bên chấm giống nhau. Chỉ lấy cặp đã chấm."""
    import random
    rows = [{**p, "tu_khoa": is_correction(p["prompt"]), "model": cache[p["key"]]["la_cau_sua"],
             "ly_do": cache[p["key"]]["ly_do"]}
            for e in episodes for p in pairs(e) if p["key"] in cache]
    rows = list({r["key"]: r for r in rows}.values())
    lech = [r for r in rows if r["tu_khoa"] != r["model"]]
    khop = [r for r in rows if r["tu_khoa"] == r["model"]]
    rng = random.Random(seed)
    rng.shuffle(lech)
    rng.shuffle(khop)
    half = min(len(lech), n // 2) if khop else min(len(lech), n)
    return lech[:half] + khop[:n - half]


def _cell(text: str, limit: int, tail: bool = False) -> str:
    text = " ".join(str(text).split()).replace("|", "/")
    if len(text) <= limit:
        return text
    return "…" + text[-limit:] if tail else text[:limit] + "…"


def sample_table(rows: list[dict]) -> list[str]:
    head = ["| STT | Đuôi câu trả lời của Claude | Câu kế tiếp của Giám đốc | Từ khóa chấm | Model chấm "
            "| Lý do model ghi | Giám đốc chấm (đúng là câu sửa: có/không) |",
            "|---|---|---|---|---|---|---|"]
    yes = lambda b: "câu sửa" if b else "không"
    return head + [f"| {i} | {_cell(r['reply'], 220, tail=True)} | {_cell(r['prompt'], 300)} | {yes(r['tu_khoa'])} "
                   f"| {yes(r['model'])} | {_cell(r['ly_do'], 200)} |  |" for i, r in enumerate(rows, 1)]
