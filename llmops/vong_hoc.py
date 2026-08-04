"""Vòng học instinct — hai kênh nhập, một kho, một cửa ra.

Instinct = một bài học nguyên tử kèm điểm tin cậy 0–1. Kho sống ở
`~/.config/qnos/instincts/kho-instinct.jsonl` — NGOÀI repo, cùng chỗ với secret:
kho là vết học chưng từ phiên thật của một người, không phải mã nguồn dùng chung.
Mẫu định dạng để đọc: `instincts/kho-instinct.sample.jsonl` trong repo.

Hai kênh nhập:
  - **tay** — chưng cất từ sổ bài học `QN OS/tasks/lessons.md` (mục "Luật rút ra"
    đã qua Giám đốc xác nhận) → tin cậy 0.9 ngay từ đầu.
  - **vết** — chưng cất từ traces/luot-viec.jsonl: cùng một luật tra-trước-viết
    bị vi phạm lặp ở nhiều lượt → instinct tin cậy thấp, tự bồi theo số lần gặp.

Một cửa ra: instinct tin cậy ≥ 0.7 được hook SessionStart tiêm vào đầu phiên
(tối đa 6 — quy ước chép từ everything-claude-code); cụm instinct đủ dày được
lệnh --de-xuat gợi ý nâng thành skill; MỌI vật hóa đi qua release gate.

Chạy:  python3 -m llmops.vong_hoc --chung-cat   # chưng cả hai kênh vào kho
       python3 -m llmops.vong_hoc --xem          # xem kho theo tin cậy
       python3 -m llmops.vong_hoc --tat <id>     # tắt một instinct sai
       python3 -m llmops.vong_hoc --de-xuat      # gom cụm gợi ý nâng thành skill
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from llmops.config import INSTINCT_STORE, TRACE_FILE, VAULT_QN_OS

KHO_FILE = INSTINCT_STORE
LESSONS_FILE = VAULT_QN_OS / "tasks" / "lessons.md"

TIN_CAY_TAY = 0.9          # bài học tay đã qua Giám đốc xác nhận
TIN_CAY_VET_GOC = 0.3      # instinct máy khởi điểm
TIN_CAY_VET_BOI = 0.1      # mỗi lượt vi phạm gặp thêm
TIN_CAY_VET_TRAN = 0.85    # kênh vết không bao giờ vượt kênh tay
NGUONG_TIEM = 0.7
TRAN_TIEM = 6


def _id(noi_dung: str) -> str:
    chuan = " ".join(noi_dung.lower().split())
    return hashlib.sha1(chuan.encode("utf-8")).hexdigest()[:8]


# ---------------------------------------------------------------- kênh TAY

def chung_tu_lessons(text: str) -> list[dict]:
    """Bóc mục «Luật rút ra» của từng bài trong sổ tay thành instinct ứng viên.
    Hàm thuần trên chuỗi — bộ đề máy kiểm được."""
    ra = []
    for phan in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        dong_dau = phan.splitlines()[0].strip()
        m = re.search(r"\*\*Luật rút ra:\*\*\s*(.+?)(?=\n- \*\*|\n## |\Z)",
                      phan, re.DOTALL)
        if not m:
            continue
        noi_dung = " ".join(m.group(1).split())[:400]
        ra.append({"id": _id(noi_dung), "noi_dung": noi_dung, "nguon": "tay",
                   "tin_cay": TIN_CAY_TAY, "trang_thai": "song",
                   "vet": f"tasks/lessons.md — mục «{dong_dau[:80]}»"})
    return ra


# ---------------------------------------------------------------- kênh VẾT

def chung_tu_vet(luots: list[dict]) -> list[dict]:
    """Cùng một luật tra-trước-viết bị vi phạm ở nhiều lượt → một instinct.
    Đếm theo (luật, món thiếu); tin cậy = gốc + bồi × số lượt, có trần."""
    dem: dict[tuple, dict] = {}
    for l in luots:
        for g in l.get("gate") or []:
            if g.get("verdict") != "vi_pham":
                continue
            for thieu in g.get("thieu") or []:
                key = (g.get("target", ""), thieu)
                d = dem.setdefault(key, {"n": 0, "vd": ""})
                d["n"] += 1
                d["vd"] = d["vd"] or f'{l.get("phien", "")}:{l.get("stt", "")}'
    ra = []
    for (target, thieu), d in dem.items():
        if d["n"] < 2:      # gặp một lần chưa thành nếp
            continue
        noi_dung = (f"Khi ghi vào vùng «{target}», hay quên tra {thieu} trước — "
                    f"đọc nguồn đó rồi mới viết.")
        ra.append({"id": _id(noi_dung), "noi_dung": noi_dung, "nguon": "vet",
                   "tin_cay": round(min(TIN_CAY_VET_GOC + TIN_CAY_VET_BOI * d["n"],
                                        TIN_CAY_VET_TRAN), 2),
                   "trang_thai": "song",
                   "vet": f'{d["n"]} lượt vi phạm, ví dụ lượt {d["vd"]}'})
    return ra


# ---------------------------------------------------------------- kho

def doc_kho() -> list[dict]:
    if not KHO_FILE.exists():
        return []
    return [json.loads(x) for x in KHO_FILE.read_text(encoding="utf-8").splitlines() if x.strip()]


def ghi_kho(kho: list[dict]) -> None:
    KHO_FILE.parent.mkdir(parents=True, exist_ok=True)
    KHO_FILE.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in kho),
                        encoding="utf-8")


def nhap_kho(kho: list[dict], ung_vien: list[dict]) -> tuple[list[dict], int, int]:
    """Trộn ứng viên vào kho: id mới thì thêm; id có rồi thì cập nhật tin cậy
    (lấy mức cao hơn) — trạng thái tắt do người đặt thì GIỮ, máy không bật lại."""
    theo_id = {i["id"]: i for i in kho}
    them = cap_nhat = 0
    for uv in ung_vien:
        cu = theo_id.get(uv["id"])
        if cu is None:
            uv = {**uv, "luc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            theo_id[uv["id"]] = uv
            them += 1
        elif uv["tin_cay"] > cu["tin_cay"]:
            cu["tin_cay"] = uv["tin_cay"]
            cu["vet"] = uv["vet"]
            cap_nhat += 1
    return list(theo_id.values()), them, cap_nhat


def chon_tiem(kho: list[dict], nguong: float = NGUONG_TIEM,
              tran: int = TRAN_TIEM) -> list[dict]:
    """Instinct được tiêm đầu phiên: sống, tin cậy đạt ngưỡng, lấy tối đa `tran`."""
    song = [i for i in kho if i.get("trang_thai") == "song" and i.get("tin_cay", 0) >= nguong]
    song.sort(key=lambda i: -i["tin_cay"])
    return song[:tran]


# ---------------------------------------------------------------- cửa ra phụ

_TU_BO_QUA = {"khi", "một", "các", "cho", "trong", "phải", "trước", "sau", "với",
              "của", "vào", "thì", "được", "không", "hay", "rồi", "mới", "này"}


def goi_y_cum(kho: list[dict], nguong_cum: int = 3) -> list[list[dict]]:
    """Gom instinct sống theo từ khóa chung (≥2 từ nội dung trùng); cụm đủ dày
    là ứng viên nâng thành skill — chỉ GỢI Ý, người quyết, cửa ra qua release gate."""
    song = [i for i in kho if i.get("trang_thai") == "song"]
    tu = {i["id"]: {w for w in re.findall(r"[a-zà-ỹ0-9\-]{3,}", i["noi_dung"].lower())
                    if w not in _TU_BO_QUA} for i in song}
    cum: list[list[dict]] = []
    da_xep: set[str] = set()
    for i in song:
        if i["id"] in da_xep:
            continue
        nhom = [i]
        for j in song:
            if j["id"] != i["id"] and j["id"] not in da_xep \
                    and len(tu[i["id"]] & tu[j["id"]]) >= 2:
                nhom.append(j)
        if len(nhom) >= nguong_cum:
            cum.append(nhom)
            da_xep.update(x["id"] for x in nhom)
    return cum


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chung-cat", action="store_true")
    ap.add_argument("--xem", action="store_true")
    ap.add_argument("--tat")
    ap.add_argument("--de-xuat", action="store_true")
    args = ap.parse_args()
    kho = doc_kho()

    if args.chung_cat:
        uv = []
        if LESSONS_FILE.exists():
            uv += chung_tu_lessons(LESSONS_FILE.read_text(encoding="utf-8"))
        if TRACE_FILE.exists():
            luots = [json.loads(x) for x in
                     TRACE_FILE.read_text(encoding="utf-8").splitlines() if x.strip()]
            uv += chung_tu_vet(luots)
        kho, them, cap_nhat = nhap_kho(kho, uv)
        ghi_kho(kho)
        print(f"✓ chưng cất: {them} instinct mới · {cap_nhat} bồi tin cậy · kho {len(kho)} dòng")

    if args.tat:
        for i in kho:
            if i["id"] == args.tat:
                i["trang_thai"] = "tat"
                print(f"✓ đã tắt {i['id']}: {i['noi_dung'][:70]}")
        ghi_kho(kho)

    if args.xem or args.chung_cat or args.tat:
        tiem = {i["id"] for i in chon_tiem(kho)}
        for i in sorted(kho, key=lambda x: -x.get("tin_cay", 0)):
            dau = "➤" if i["id"] in tiem else ("·" if i["trang_thai"] == "song" else "✗")
            print(f' {dau} {i["id"]} {i["tin_cay"]:.2f} [{i["nguon"]}] {i["noi_dung"][:90]}')
        print(f"(➤ = sẽ tiêm đầu phiên: tin cậy ≥ {NGUONG_TIEM}, tối đa {TRAN_TIEM})")

    if args.de_xuat:
        cum = goi_y_cum(kho)
        if not cum:
            print("Chưa cụm nào đủ dày (≥3 instinct chung chủ đề) để nâng thành skill.")
        for k, nhom in enumerate(cum, 1):
            print(f"Cụm {k} — ứng viên nâng thành skill (qua release gate):")
            for i in nhom:
                print(f"   {i['id']} {i['noi_dung'][:90]}")


if __name__ == "__main__":
    main()
