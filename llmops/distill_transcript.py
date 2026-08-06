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
xác nhận vào sổ tay (kênh tay 0.9) hoặc cụm ≥ 3 bằng chứng ở lệnh --de-xuat
của vòng học. Mọi vật hóa qua release gate.

Chạy:  python3 -m llmops.distill_transcript             # trong ca đêm (night_shift gọi)
       python3 -m llmops.distill_transcript --tran 2    # đổi trần phiên chưng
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
from llmops.learning_loop import _id, doc_kho, ghi_kho, nhap_kho

CACHE_FILE = TRACES_DIR / "distill-transcript-cache.json"
MODEL = "claude-haiku-4-5-20251001"
TIMEOUT_S = 120
TIN_CAY_TRANSCRIPT = 0.35     # ứng viên máy chưng — dưới ngưỡng tiêm 0.7, chờ xác nhận
DO_DAI_BAI_HOC_TOI_THIEU = 30


# ---------------------------------------------------------------- hàm thuần

def boc_json(out: str) -> dict | None:
    """Bóc JSON từ output model — chịu được fence ```json và chữ thừa quanh."""
    m = re.search(r"\{.*\}", out, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def de_bai_loc(phien: dict) -> str:
    """Đề bài tầng LỌC — ngắn: chỉ lệnh các lượt."""
    lenh = []
    for l in phien["luot"][:25]:
        p = " ".join((l.get("prompt") or "").split())
        if p:
            lenh.append(f"- {p[:150]}")
    return (
        "Dưới đây là các lệnh người dùng trong một phiên làm việc Claude Code "
        "trên vault tri thức. Phiên có khả năng chứa BÀI HỌC đáng đúc thành "
        "phản xạ cho các phiên sau không (người dùng sửa sai cho AI, quy ước "
        "mới được chốt, lỗi lặp lại)? Phiên thuần hỏi-đáp, chạy việc trơn tru "
        "không va vấp thì KHÔNG đáng. Trả đúng một JSON: "
        '{"dang_gia": true|false, "ly_do": "một câu"}\n\n' + "\n".join(lenh)
    )


def de_bai_chung(phien: dict) -> str:
    """Đề bài tầng CHƯNG — giàu: lệnh + vi phạm máy chấm + file ghi."""
    dong = []
    for l in phien["luot"][:40]:
        p = " ".join((l.get("prompt") or "").split())[:200]
        phan = [f"Lượt {l.get('stt')}: {p}"]
        for v in (l.get("vi_pham") or [])[:3]:
            if isinstance(v, dict):
                phan.append(f"  [máy chấm] {v.get('loai', '')}: {str(v.get('chi_tiet', ''))[:100]}")
            else:
                phan.append(f"  [máy chấm] {str(v)[:100]}")
        if l.get("ghi"):
            phan.append(f"  [ghi] {' · '.join(str(g).split('/')[-1] for g in l['ghi'][:4])}")
        dong.append("\n".join(phan))
    return (
        "Đọc vết một phiên làm việc Claude Code trên vault tri thức (lệnh người "
        "dùng, vi phạm do máy chấm, file đã ghi). Đúc ra 0–3 BÀI HỌC NGUYÊN TỬ "
        "đáng thành phản xạ cho các phiên sau — mỗi bài một câu mệnh lệnh cụ thể "
        "(khi X thì làm Y trước), KHÔNG chép mô tả công việc, KHÔNG bài học "
        "hiển nhiên. Không có gì đáng đúc thì trả danh sách rỗng. Trả đúng một "
        'JSON: {"bai_hoc": [{"noi_dung": "…", "vet": "lượt nào / dấu hiệu nào"}]}\n\n'
        + "\n\n".join(dong)
    )


def bien_instinct(bai_hoc: list[dict], phien8: str, now: datetime) -> list[dict]:
    """Bài học từ model → instinct ứng viên; bỏ bài rỗng / quá ngắn."""
    ra = []
    for b in bai_hoc:
        noi_dung = " ".join(str(b.get("noi_dung", "")).split())[:400]
        if len(noi_dung) < DO_DAI_BAI_HOC_TOI_THIEU:
            continue
        ra.append({"id": _id(noi_dung), "noi_dung": noi_dung, "nguon": "transcript",
                   "tin_cay": TIN_CAY_TRANSCRIPT, "trang_thai": "song",
                   "vet": (f"chưng từ phiên {phien8} ngày {now:%Y-%m-%d}"
                           f" — {str(b.get('vet', ''))[:120]}")})
    return ra


def chon_phien_can_xu_ly(phiens: list[dict], cache: dict, tran: int) -> list[dict]:
    """Phiên chưa có verdict cho số lượt hiện tại, lấy tối đa `tran`."""
    ra = []
    for p in phiens:
        cu = cache.get(p["phien_full"])
        if cu and cu.get("n") == len(p["luot"]):
            continue
        ra.append(p)
    return ra[:tran]


# ------------------------------------------------------------- máy chạy

def _goi_llm(de_bai: str) -> str | None:
    try:
        r = subprocess.run(["claude", "-p", "--model", MODEL],
                           input=de_bai, capture_output=True, text=True,
                           timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    return out if r.returncode == 0 and out else None


def _gom_phien() -> list[dict]:
    if not TRACE_FILE.exists():
        return []
    nhom: dict[str, dict] = {}
    for line in TRACE_FILE.read_text(encoding="utf-8").splitlines():
        try:
            l = json.loads(line)
        except json.JSONDecodeError:
            continue
        key = l.get("phien_full") or l.get("phien", "?")
        p = nhom.setdefault(key, {"phien_full": key,
                                  "phien": l.get("phien", key[:8]), "luot": []})
        p["luot"].append(l)
    return sorted(nhom.values(), key=lambda p: -len(p["luot"]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tran", type=int,
                    default=int(os.environ.get("QNOS_NIGHT_DISTILL_CAP", "5")),
                    help="trần số phiên xử lý mỗi lần chạy")
    args = ap.parse_args()

    cache: dict = {}
    if CACHE_FILE.exists():
        try:
            cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    can_xu_ly = chon_phien_can_xu_ly(_gom_phien(), cache, args.tran)
    now = datetime.now()
    n_loc_bo = n_chung = 0
    ung_vien: list[dict] = []

    for p in can_xu_ly:
        verdict = boc_json(_goi_llm(de_bai_loc(p)) or "")
        dang_gia = bool(verdict and verdict.get("dang_gia"))
        cache[p["phien_full"]] = {"n": len(p["luot"]), "dang_gia": dang_gia,
                                  "luc": now.isoformat(timespec="seconds")}
        if not dang_gia:
            n_loc_bo += 1
            continue
        ket_qua = boc_json(_goi_llm(de_bai_chung(p)) or "")
        n_chung += 1
        if ket_qua:
            ung_vien += bien_instinct(ket_qua.get("bai_hoc") or [], p["phien"], now)

    them = 0
    if ung_vien:
        kho, them, _ = nhap_kho(doc_kho(), ung_vien)
        ghi_kho(kho)

    TRACES_DIR.mkdir(exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print(f"chưng transcript: {len(can_xu_ly)} phiên xét · {n_loc_bo} lọc bỏ ở tầng rẻ · "
          f"{n_chung} được chưng · {them} instinct ứng viên mới vào kho")


if __name__ == "__main__":
    main()
