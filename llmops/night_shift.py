"""Ca đêm tất định — hạng mục 2 ticket Nhịp bảo trì đêm (project Harness vận hành vault).

Chuỗi năm bước tất định, không tốn token (QNOS_RECAP=0 — recap chỉ dùng cache):
  1. gom vết + chấm      python -m llmops.turn_traces --days 7
  2. chưng vòng học      python -m llmops.learning_loop --chung-cat  (hai kênh sẵn có)
  3. lint toàn vault     gates/lint_document.lint trên mọi file (C) ngoài vùng miễn
  4. gieo sổ dấu chuẩn   python -m llmops.standard_ledger --gieo  (chỉ nhận file mới)
  5. báo cáo sáng        file máy-sinh vào 01 Journals + marker, kèm mục điểm mù

Pha gọi model (llmops.distill_transcript) chạy giữa bước 2 và 3, tắt bằng
QNOS_NIGHT_LLM=0. Mục điểm mù của bước 5 do llmops/blind_spots.py sinh — sáu máy dò,
trong đó ba máy cấp kho đọc llmops/wikilink_adjacency.py và llmops/standard_ledger.py.

Idempotent + chạy bù: marker traces/night-shift-marker.json ghi NGAY khi bắt đầu
(trước việc nặng — chống hai tiến trình chạy trùng); cùng ngày chạy lại → thoát
sớm trừ --force; máy tắt lúc giờ lịch → launchd RunAtLoad chạy lúc đăng nhập,
hook SessionStart chạy bù khi mở phiên Claude — marker cũ hơn hôm nay nên ca
được bù, báo cáo ghi đè theo ngày nên không sinh bản trùng.

Chạy:  python3 -m llmops.night_shift            # ca đêm (bỏ qua nếu hôm nay đã chạy)
       python3 -m llmops.night_shift --force    # ép chạy lại trong cùng ngày
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gates.lint_document import lint
from llmops.config import EXEMPT_SEGMENTS, REPO_ROOT, TRACE_FILE, TRACES_DIR, VAULT_QN_OS

MARKER_FILE = TRACES_DIR / "night-shift-marker.json"
TRAN_CO_DO = 20          # trần số dòng cờ đỏ trong báo cáo — log đầy đủ ở traces/
TRAN_GIO_LUOT = 24       # cờ đỏ lượt chỉ tính trong cửa sổ 24 giờ gần nhất


# ---------------------------------------------------------------- hàm thuần

def can_chay(now: datetime, marker: dict | None) -> bool:
    """Hôm nay đã chạy thì thôi — marker hỏng hay thiếu thì coi như chưa chạy."""
    if not isinstance(marker, dict):
        return True
    return marker.get("ngay") != now.strftime("%Y-%m-%d")


def duong_bao_cao(now: datetime) -> Path:
    """Đường file báo cáo sáng — cùng khuôn thư mục tháng với Signal Brief."""
    return (VAULT_QN_OS / "01 Journals" / f"{now:%Y} Journals" / f"{now:%m} {now:%B}"
            / f"(C) {now:%Y-%m-%d} — Ca đêm harness.md")


def viet_bao_cao(now: datetime, buoc: dict[str, str], co_do: list[str],
                 thong_ke: dict, blind_spots: list[str] | None = None) -> str:
    """Thân báo cáo sáng — file máy-sinh, hook block-generated-file-edit bảo vệ."""
    dong_buoc = "\n".join(f"| {ten} | {kq} |" for ten, kq in buoc.items())
    if co_do:
        dong_co = "\n".join(f"- {c}" for c in co_do[:TRAN_CO_DO])
        if len(co_do) > TRAN_CO_DO:
            dong_co += f"\n- … còn {len(co_do) - TRAN_CO_DO} mục — xem log ca đêm trong traces/ của repo qnos-harness"
    else:
        dong_co = "SẠCH — không có cờ đỏ nào trong cửa sổ quét."
    dong_mu = ("\n".join(f"- {d}" for d in blind_spots) if blind_spots
               else "SẠCH — sáu máy dò không thấy điểm mù nào.")
    tk = " · ".join(f"{k}={v}" for k, v in thong_ke.items()) or "không có"
    return f"""---
do_not_edit: true
generated_from: qnos-harness/llmops/night_shift.py
objective: "Báo cáo ca đêm harness {now:%Y-%m-%d} — máy sinh: việc đã làm, cờ đỏ cần Giám đốc"
---

# Ca đêm harness — {now:%Y-%m-%d}

Ca chạy lúc {now:%H:%M}. Muốn đổi nội dung báo cáo: sửa `qnos-harness/llmops/night_shift.py`, không sửa tay file này.

## Việc đã làm

| Bước | Kết quả |
|---|---|
{dong_buoc}

Thống kê: {tk}

## Cờ đỏ cần Giám đốc

{dong_co}

## Điểm mù — máy biết là mình không biết

Nhánh «chưa đủ fact» của luật take vs fact; mỗi dòng bắt buộc mang tên file/nguồn cụ thể (sáu máy dò: sổ sống nguội · nhãn treo · liên kết gãy · file mồ côi · cô lập hai chiều · lệch dấu chuẩn).

{dong_mu}
"""


# ------------------------------------------------------------- các bước chạy

def _chay_module(mod_args: list[str]) -> str:
    env = dict(os.environ, QNOS_RECAP="0")
    r = subprocess.run([sys.executable, "-m", *mod_args], cwd=REPO_ROOT, env=env,
                       capture_output=True, text=True, timeout=1800)
    duoi = (r.stdout + r.stderr).strip().splitlines()
    return f"exit {r.returncode} — {duoi[-1][:120] if duoi else 'không output'}"


def _lint_toan_vault() -> tuple[str, list[str]]:
    loi: list[str] = []
    for f in sorted(VAULT_QN_OS.rglob("(C)*.md")):
        duong = str(f)
        if any(seg in duong for seg in EXEMPT_SEGMENTS) or "/.claude/" in duong:
            continue
        errs = lint(duong)
        if errs:  # None = máy-sinh miễn lint
            loi.append(f"{f.name} — {len(errs)} lỗi lint máy (dòng đầu: {errs[0][1][:80]})")
    return f"{len(loi)} file lỗi", loi


def _luat_bi_vi_pham_lap(luots: list[dict], nguong: int = 2) -> list[str]:
    """Luật tra-trước-viết bị vi phạm LẶP → cờ đỏ cho Giám đốc: cơ chế chưa ăn.

    Trước đây tín hiệu này bị chưng thành instinct nạp đầu phiên — sai địa chỉ:
    bài học chưng ra chỉ chép lại chính dòng luật đang bị vi phạm, mà dòng đó
    đã có hiệu lực và đã có máy chấm. Vi phạm lặp là việc của NGƯỜI (sửa luật,
    sửa cơ chế, hoặc bỏ luật), không phải lời dặn thêm cho model.

    Đếm theo LƯỢT riêng biệt, không theo từng file ghi: một lượt ghi ba file
    thiếu cùng một nguồn vẫn là một lần quên, không phải ba.
    """
    dem: dict[tuple[str, str], set[str]] = {}
    for l in luots:
        luot_id = f'{l.get("phien", "?")}#{l.get("stt", "?")}'
        for g in l.get("gate") or []:
            if g.get("verdict") != "vi_pham":
                continue
            for thieu in g.get("thieu") or []:
                dem.setdefault((g.get("target", ""), thieu), set()).add(luot_id)
    return [f"luật tra-trước-viết chưa ăn — ghi vào «{target}» mà thiếu {thieu}: "
            f'{len(ids)} lượt (ví dụ lượt {sorted(ids)[0]})'
            for (target, thieu), ids in sorted(dem.items())
            if len(ids) >= nguong]


def _co_do_tu_trace(now: datetime) -> list[str]:
    ra: list[str] = []
    if not TRACE_FILE.exists():
        return ra
    trong_cua_so: list[dict] = []
    for line in TRACE_FILE.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            ts = datetime.fromisoformat(str(d.get("ts", "")).replace("Z", "+00:00"))
            tuoi_gio = (now.astimezone() - ts.astimezone()).total_seconds() / 3600
        except ValueError:
            continue
        if not 0 <= tuoi_gio <= TRAN_GIO_LUOT:
            continue
        trong_cua_so.append(d)
        if d.get("vi_pham"):
            vp = d["vi_pham"] if isinstance(d["vi_pham"], list) else [d["vi_pham"]]
            phan = []
            for v in vp[:3]:
                if isinstance(v, dict):
                    phan.append(f"{v.get('loai', 'vi phạm')}: {str(v.get('chi_tiet', ''))[:80]}")
                else:
                    phan.append(str(v)[:80])
            mo_ta = " · ".join(phan) + (f" · … +{len(vp) - 3}" if len(vp) > 3 else "")
            ra.append(f"lượt {d.get('phien', '?')}#{d.get('stt', '?')} — {mo_ta}")
    ra += _luat_bi_vi_pham_lap(trong_cua_so)
    return ra


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="ép chạy lại trong cùng ngày")
    args = ap.parse_args()

    now = datetime.now()
    marker = None
    if MARKER_FILE.exists():
        try:
            marker = json.loads(MARKER_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            marker = None

    if not args.force and not can_chay(now, marker):
        print(f"ca đêm {marker.get('ngay')} đã chạy — bỏ qua (dùng --force để ép)")
        return

    # Marker ghi TRƯỚC việc nặng — hai tiến trình cùng kích thì tiến trình sau thấy marker và thoát
    TRACES_DIR.mkdir(exist_ok=True)
    MARKER_FILE.write_text(json.dumps(
        {"ngay": now.strftime("%Y-%m-%d"), "luc": now.isoformat(timespec="seconds"),
         "trang_thai": "dang_chay"}, ensure_ascii=False), encoding="utf-8")

    buoc: dict[str, str] = {}
    buoc["gom vết + chấm (collector, không token)"] = _chay_module(["llmops.turn_traces", "--days", "7"])
    buoc["chưng vòng học (hai kênh sẵn có)"] = _chay_module(["llmops.learning_loop", "--chung-cat"])
    if os.environ.get("QNOS_NIGHT_LLM", "1") != "0":
        buoc["chưng transcript (model rẻ, có trần)"] = _chay_module(["llmops.distill_transcript"])
    else:
        buoc["chưng transcript (model rẻ, có trần)"] = "tắt bằng QNOS_NIGHT_LLM=0"
    kq_lint, loi_lint = _lint_toan_vault()
    buoc["lint toàn vault file (C)"] = kq_lint
    # Gieo sổ dấu chuẩn TRƯỚC khi dò điểm mù: file (C) mới viết trong ngày nhận dấu
    # hiện hành, nên không bị báo lệch oan. Gieo không ghi đè dấu cũ nên chạy hằng
    # đêm không xóa tín hiệu lệch của file đang chờ đọc lại.
    buoc["gieo sổ dấu chuẩn (chỉ nhận file mới)"] = _chay_module(["llmops.standard_ledger", "--gieo"])

    from llmops.blind_spots import quet as quet_diem_mu
    try:
        blind_spots = quet_diem_mu(now)
        buoc["dò điểm mù (sáu máy dò tất định)"] = f"{len(blind_spots)} dòng"
    except Exception as e:  # máy dò hỏng không được làm sập cả ca
        blind_spots = []
        buoc["dò điểm mù (sáu máy dò tất định)"] = f"lỗi: {e}"

    co_do = _co_do_tu_trace(now) + loi_lint
    thong_ke = {"file_lint_do": len(loi_lint), "co_do_luot_24h": len(co_do) - len(loi_lint),
                "blind_spots": len(blind_spots)}

    bao_cao = duong_bao_cao(now)
    bao_cao.parent.mkdir(parents=True, exist_ok=True)
    bao_cao.write_text(viet_bao_cao(now, buoc, co_do, thong_ke, blind_spots), encoding="utf-8")

    MARKER_FILE.write_text(json.dumps(
        {"ngay": now.strftime("%Y-%m-%d"), "luc": now.isoformat(timespec="seconds"),
         "trang_thai": "xong", "buoc": buoc, "bao_cao": str(bao_cao)},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ ca đêm xong — báo cáo: {bao_cao}")


if __name__ == "__main__":
    main()
