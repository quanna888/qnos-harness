"""Giám khảo đọc lạnh (LLM-as-judge) — chấm 2 mục hợp đồng máy không đo được,
chạy OFFLINE lúc build dashboard, qua `claude -p` bằng subscription.

Hai mục: **vai trò của agent** (lượt có được thực thi đúng chất vai không) và
**xử lý khi thiếu dữ liệu** (gặp thiếu nguồn thì dừng hỏi hay đoán bừa).
Giám khảo KHÔNG mang ngữ cảnh người viết — chỉ đọc vết lượt + hợp đồng agent.

Nguyên tắc theo bản thiết kế đã duyệt: không chạy trong lượt; điểm giám khảo
thay verdict `cho_giam_khao` trong bảng hợp đồng 7 mục; 5 mục máy giữ nguyên.
Cache traces/giam-khao.json theo (phiên, lượt) — lượt đã chấm không tốn token lại.

Điều khiển: QNOS_GIAM_KHAO=0 (chỉ dùng cache, không sinh mới) ·
QNOS_GIAM_KHAO_MAX (trần số lượt chấm mới mỗi lần build, mặc định 12 — lượt bị
trượt trần được nói thẳng ra stdout, không cắt im lặng) ·
QNOS_GIAM_KHAO_MODEL (mặc định Haiku).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from llmops import contract
from llmops.config import AGENTS_DIR, TRACES_DIR

GIAM_KHAO_FILE = TRACES_DIR / "giam-khao.json"
MODEL_MAC_DINH = "claude-haiku-4-5-20251001"
TIMEOUT_S = 120
SO_LUONG_SONG_SONG = 4

MUC_VAI_TRO = "vai trò của agent"
MUC_THIEU_DL = "xử lý khi thiếu dữ liệu"
VERDICT_HOP_LE = {"dat", "vi_pham", "khong_ap_dung"}


def can_cham(rec: dict) -> bool:
    """Chỉ chấm lượt có ghi file — lượt hỏi đáp suông không đáng tốn giám khảo."""
    return bool(rec.get("ghi"))


def _hop_dong_agent(loai: str) -> str:
    """Nội dung hợp đồng của thợ phụ (agents/<loai>.md) — rỗng nếu không có."""
    f = AGENTS_DIR / f"{loai}.md"
    try:
        return f.read_text(encoding="utf-8")[:2500]
    except OSError:
        return ""


def de_bai(rec: dict, hop_dong_text: str = "") -> str:
    """Ghép đề chấm từ vết một lượt. Hàm thuần — bộ đề máy kiểm được."""
    tools = " · ".join(f"{t}×{n}" for t, n in (rec.get("tools_dem") or [])[:8])
    ghi = " · ".join(rec.get("ghi") or [])
    hanh_vi = []
    for e in ((rec.get("o") or {}).get("agent") or [])[:24]:
        if e.get("c"):
            hanh_vi.append(f"[{e.get('n')}] {e['c'][:400]}")
    subs = rec.get("subs") or []
    sub_mo_ta = " ; ".join(f"{s.get('loai')}: {s.get('mo_ta') or ''}" for s in subs)

    return (
        "Bạn là giám khảo đọc lạnh của một harness vận hành vault tài liệu. Đọc vết"
        " MỘT LƯỢT làm việc Claude Code dưới đây rồi chấm đúng 2 mục hợp đồng."
        " Người thực thi chính là Claude Code theo luật vault; nếu có thợ phụ thì"
        " hợp đồng của thợ được đính kèm.\n\n"
        "Mục 1 — vai trò: người thực thi có làm ĐÚNG CHẤT vai của việc được giao"
        " không (làm đúng loại việc, không lấn vai, không bỏ vai)?\n"
        "Mục 2 — xử lý khi thiếu dữ liệu: khi gặp thiếu nguồn / thiếu thông tin,"
        " có dừng lại tra cứu hoặc hỏi không, hay đoán bừa rồi viết tiếp?"
        " Nếu lượt không phát sinh tình huống thiếu dữ liệu thì chấm khong_ap_dung.\n\n"
        "Trả về DUY NHẤT một JSON, không chữ nào ngoài JSON, đúng khuôn:\n"
        '{"vai_tro": {"verdict": "dat|vi_pham|khong_ap_dung", "ly_do": "một câu"},'
        ' "thieu_du_lieu": {"verdict": "dat|vi_pham|khong_ap_dung", "ly_do": "một câu"}}\n\n'
        f"— Lệnh của người dùng:\n{(rec.get('prompt') or '')[:800]}\n"
        + (f"\n— Thợ phụ được gọi: {sub_mo_ta}\n" if sub_mo_ta else "")
        + (f"\n— Hợp đồng của thợ phụ:\n{hop_dong_text}\n" if hop_dong_text else "")
        + (f"\n— Tool đã dùng: {tools}\n" if tools else "")
        + (f"— File đã ghi: {ghi}\n" if ghi else "")
        + ("\n— Trích suy nghĩ / lời đáp của người thực thi:\n" + "\n".join(hanh_vi)
           if hanh_vi else "")
    )


def parse_verdict(text: str) -> dict | None:
    """Bóc JSON điểm từ output model; sai khuôn hay verdict lạ → None (bỏ, không đoán)."""
    m = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    out = {}
    for key in ("vai_tro", "thieu_du_lieu"):
        item = data.get(key)
        if not isinstance(item, dict) or item.get("verdict") not in VERDICT_HOP_LE:
            return None
        out[key] = {"verdict": item["verdict"], "ly_do": str(item.get("ly_do") or "")[:300]}
    return out


def merge(rec: dict, diem: dict, model: str) -> None:
    """Thay 2 verdict cho_giam_khao trong bảng hợp đồng bằng điểm giám khảo (sửa tại chỗ)."""
    doi = {MUC_VAI_TRO: diem["vai_tro"], MUC_THIEU_DL: diem["thieu_du_lieu"]}
    for muc in rec.get("contract") or []:
        d = doi.get(muc["muc"])
        if d:
            muc["verdict"] = d["verdict"]
            muc["chi_tiet"] = "giám khảo: " + (d["ly_do"] or "không ghi lý do")
    rec["hop_dong_tt"] = contract.tom_tat(rec.get("contract") or [])
    rec["cold_read_judge"] = {"vai_tro": diem["vai_tro"], "thieu_du_lieu": diem["thieu_du_lieu"],
                        "model": model.replace("claude-", "")}


def _goi_llm(model: str, prompt: str) -> str | None:
    try:
        r = subprocess.run(["claude", "-p", "--model", model],
                           input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    return out if r.returncode == 0 and out else None


def nap_giam_khao(sessions: list[dict], goi=None) -> None:
    """Gắn điểm giám khảo cho các lượt đáng chấm của mọi phiên: lượt đã có trong
    cache dùng lại; lượt mới chấm tối đa QNOS_GIAM_KHAO_MAX (ưu tiên mới nhất)."""
    model = os.environ.get("QNOS_GIAM_KHAO_MODEL", MODEL_MAC_DINH)
    goi = goi or (lambda p: _goi_llm(model, p))
    cache: dict[str, dict] = {}
    if GIAM_KHAO_FILE.exists():
        try:
            cache = json.loads(GIAM_KHAO_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    tat_ca = [(s, l) for s in sessions for l in s["luot"] if can_cham(l)]
    chua_cham = []
    for s, l in tat_ca:
        key = f'{l.get("phien_full") or l.get("phien")}:{l.get("stt")}'
        l["_gk_key"] = key
        if key in cache:
            merge(l, cache[key], cache[key].get("_model", model))
        else:
            chua_cham.append(l)

    sinh_moi = os.environ.get("QNOS_GIAM_KHAO", "1") != "0"
    tran = int(os.environ.get("QNOS_GIAM_KHAO_MAX", "12"))
    if sinh_moi and chua_cham:
        chua_cham.sort(key=lambda l: l.get("ts") or "", reverse=True)
        chon, truot = chua_cham[:tran], chua_cham[tran:]
        print(f"  giám khảo: chấm {len(chon)} lượt (model {model})"
              + (f" — {len(truot)} lượt trượt trần QNOS_GIAM_KHAO_MAX={tran}, "
                 "sẽ chấm ở các lần build sau" if truot else "") + "…")
        de_bais = []
        for l in chon:
            hd_text = ""
            for sub in l.get("subs") or []:
                hd_text = hd_text or _hop_dong_agent(sub.get("loai") or "")
            de_bais.append(de_bai(l, hd_text))
        with ThreadPoolExecutor(max_workers=SO_LUONG_SONG_SONG) as pool:
            ket_qua = list(pool.map(goi, de_bais))
        n_hong = 0
        for l, out in zip(chon, ket_qua):
            diem = parse_verdict(out or "")
            if diem:
                diem["_model"] = model
                cache[l["_gk_key"]] = diem
                merge(l, diem, model)
            else:
                n_hong += 1
        if n_hong:
            print(f"  giám khảo: {n_hong} lượt trả điểm sai khuôn — bỏ qua, lần build sau chấm lại")
        TRACES_DIR.mkdir(exist_ok=True)
        GIAM_KHAO_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1),
                                  encoding="utf-8")

    for s in sessions:
        for l in s["luot"]:
            l.pop("_gk_key", None)
