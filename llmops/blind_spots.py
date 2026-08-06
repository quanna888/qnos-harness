"""Máy dò điểm mù — hạng mục 4 ticket Nhịp bảo trì đêm: mục «máy biết là mình
không biết» trong báo cáo sáng, hiện thực nhánh «chưa đủ fact» của luật take
vs fact (QN OS/.claude/rules/vault-take-vs-fact.md) bằng ba máy dò tất định:

  1. SỔ SỐNG CŨ    — file loai: so-song (nội dung phải lớn dần qua các phiên)
                     quá NGUONG_SO_SONG_NGAY không ai đụng → vùng tri thức nguội.
  2. NHÃN TREO     — TODO/FIXME nằm trong file trạng thái (ngoài vùng miễn và
                     ngoài Backlog — nhà hợp lệ của việc chờ) → mệnh đề dang dở.
  3. WIKILINK GÃY  — liên kết trỏ file không tồn tại → nguồn được viện dẫn
                     mà vault không có, hai nơi vênh nhau về sự tồn tại.

Ba máy dò cấp kho (ticket Hai máy dò cấp kho) làm việc trên quan hệ giữa nhiều
file thay vì một file, nên chúng lấy dữ liệu từ hai module riêng:

  4. FILE MỒ CÔI      — file (C) không có liên kết đi vào (llmops/wikilink_adjacency.py).
  5. CÔ LẬP HAI CHIỀU — file khai objective mà rỗng cả hai chiều liên kết.
  6. LỆCH DẤU CHUẨN   — file chấm sạch dưới bộ chuẩn nay đã đổi (llmops/standard_ledger.py).

Luật cứng «cấm dòng mơ hồ»: mọi dòng điểm mù đi qua dong_diem_mu() — không có
tên file/nguồn cụ thể là ValueError, không bao giờ ra báo cáo. Mỗi máy dò có
trần dòng; không LLM, chạy trong ca đêm tất định.
"""

from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import EXEMPT_SEGMENTS, VAULT_QN_OS

NGUONG_SO_SONG_NGAY = 30
TRAN_MOI_MAY_DO = 8

_NHAN = {"so-song-cu": "sổ sống nguội", "nhan-treo": "nhãn treo",
         "wikilink-gay": "liên kết gãy", "mo-coi": "file mồ côi",
         "co-lap": "cô lập hai chiều", "lech-dau": "lệch dấu chuẩn"}


# ---------------------------------------------------------------- hàm thuần

def la_so_song(text: str) -> bool:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    return bool(m and re.search(r'^loai:\s*"?so-song"?\s*$', m.group(1), re.MULTILINE))


def tim_nhan_treo(text: str) -> list[tuple[int, str]]:
    """Dòng chứa TODO/FIXME đứng như từ riêng (không bắt chuỗi giữa tên hàm)."""
    ra = []
    for so, dong in enumerate(text.splitlines(), 1):
        if re.search(r"\b(TODO|FIXME)\b", dong):
            ra.append((so, dong.strip()[:100]))
    return ra


def tim_wikilink(text: str) -> list[str]:
    """Mọi đích wikilink trong văn bản — bỏ phần #heading và |alias."""
    ra = []
    for m in re.finditer(r"\[\[([^\[\]]+?)\]\]", text):
        # trong bảng markdown, pipe của alias bị escape thành \| — trả về pipe thường trước khi tách
        dich = m.group(1).replace("\\|", "|").split("|")[0].split("#")[0].strip()
        if dich:
            ra.append(dich)
    return ra


def wikilink_gay(links: list[str], stems: set[str]) -> list[str]:
    """So đích link với kho tên: bỏ đường dẫn, bỏ đuôi .md (Obsidian resolve
    theo tên gốc); giữ nguyên đuôi khác (.pptx, .excalidraw…) để so tên đầy đủ."""
    ra = []
    for l in links:
        ten = l.rsplit("/", 1)[-1]
        if ten.endswith(".md"):
            ten = ten[:-3]
        if ten not in stems:
            ra.append(l)
    return ra


def dong_diem_mu(loai: str, nguon: str, chi_tiet: str) -> str:
    """Một dòng điểm mù chuẩn — nguồn rỗng là bug, chặn tại đây."""
    if not nguon.strip():
        raise ValueError("dòng điểm mù phải mang tên file/nguồn cụ thể")
    return f"[{_NHAN.get(loai, loai)}] {nguon} — {chi_tiet}"


# ------------------------------------------------------------- máy quét vault

def _file_noi_dung():
    for f in sorted(VAULT_QN_OS.rglob("*.md")):
        duong = str(f)
        if any(seg in duong for seg in EXEMPT_SEGMENTS) or "/.claude/" in duong \
                or "/tasks/" in duong:
            continue
        yield f


def quet(now: datetime | None = None) -> list[str]:
    now = now or datetime.now()
    so_song_cu: list[str] = []
    nhan_treo: list[str] = []
    links: list[tuple[str, str]] = []          # (tên file nguồn, đích link)
    stems: set[str] = set()
    for f in VAULT_QN_OS.rglob("*"):
        if f.is_file():
            stems.add(f.stem if f.suffix == ".md" else f.name)

    for f in _file_noi_dung():
        try:
            text = f.read_text(encoding="utf-8")
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
        except OSError:
            continue
        if la_so_song(text):
            tuoi = (now - mtime).days
            if tuoi > NGUONG_SO_SONG_NGAY:
                so_song_cu.append(dong_diem_mu(
                    "so-song-cu", f.name,
                    f"{tuoi} ngày không cập nhật — sổ sống là file phải lớn dần qua các phiên"))
        if f.name.startswith("(C)") and "Backlog" not in f.name:
            for so, dong in tim_nhan_treo(text)[:3]:
                nhan_treo.append(dong_diem_mu(
                    "nhan-treo", f.name,
                    f"dòng {so}: «{dong}» — việc chờ phải về Backlog/ticket, mệnh đề dang dở phải có chủ"))
        if f.name.startswith("(C)"):
            for dich in tim_wikilink(text):
                links.append((f.name, dich))

    gay: list[str] = []
    da_bao: set[tuple[str, str]] = set()
    for ten, dich in links:
        if wikilink_gay([dich], stems) and (ten, dich) not in da_bao:
            da_bao.add((ten, dich))
            gay.append(dong_diem_mu(
                "wikilink-gay", ten,
                f"trỏ [[{dich}]] — file này không tồn tại trong vault"))

    # Ba máy dò cấp kho — quét trên quan hệ giữa các file. Bọc riêng vì chúng đọc
    # lại toàn vault: một module cấp kho hỏng không được làm mất ba máy dò trên.
    mo_coi: list[str] = []
    co_lap: list[str] = []
    lech_dau: list[str] = []
    try:
        from llmops.wikilink_adjacency import dung, loc_co_lap, loc_mo_coi
        b = dung()
        for d in loc_mo_coi(b["ung_vien"], b["di_vao"], b["thu_muc_co_muc_luc"]):
            mo_coi.append(dong_diem_mu(
                "mo-coi", d,
                "không file nào trỏ tới — tài liệu viết xong mà không mạch nào dùng"))
        for d in loc_co_lap(b["ung_vien"], b["di_ra"], b["di_vao"], b["co_muc_tieu"]):
            co_lap.append(dong_diem_mu(
                "co-lap", d,
                "khai objective nhưng không có liên kết vào lẫn ra — tự nhận có vai mà không nối vào đâu"))
    except Exception as e:
        mo_coi.append(dong_diem_mu("mo-coi", "llmops/wikilink_adjacency.py",
                                   f"máy dò lân cận không chạy được: {e}"))

    try:
        from llmops.standard_ledger import dau_hien_hanh, quet_lech
        dau = dau_hien_hanh()
        for d in quet_lech():
            lech_dau.append(dong_diem_mu(
                "lech-dau", d,
                f"chấm sạch dưới bộ chuẩn khác dấu hiện hành ({dau}) — cần đọc lại theo chuẩn mới"))
    except Exception as e:
        lech_dau.append(dong_diem_mu("lech-dau", "llmops/standard_ledger.py",
                                     f"máy dò dấu chuẩn không chạy được: {e}"))

    ra = []
    for nhom in (so_song_cu, nhan_treo, gay, mo_coi, co_lap, lech_dau):
        ra += nhom[:TRAN_MOI_MAY_DO]
        if len(nhom) > TRAN_MOI_MAY_DO:
            ra.append(dong_diem_mu("tràn", nhom[0].split("] ", 1)[1].split(" — ")[0],
                                   f"… cùng nhóm còn {len(nhom) - TRAN_MOI_MAY_DO} mục nữa"))
    return ra


if __name__ == "__main__":
    for dong in quet():
        print(dong)
