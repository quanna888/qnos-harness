"""Bảng lân cận wikilink — hạng mục 1 ticket Hai máy dò cấp kho
(QN OS/03 Projects/Harness vận hành vault/(C) Ticket — Hai máy dò cấp kho.md).

Mọi hook và cổng kiểm khác của harness soi MỘT file tại thời điểm ghi. Module này
làm việc trên quan hệ giữa các file: dựng lại bảng liên kết hai chiều từ wikilink
có trong nội dung, rồi trả lời hai câu không hook nào trả lời được —

  1. FILE MỒ CÔI       — file (C) không có liên kết đi vào nào → tài liệu đã viết
                         xong nhưng không mạch công việc nào dùng.
  2. CÔ LẬP HAI CHIỀU  — file khai objective (tự nhận có vai) mà rỗng cả hai
                         chiều → nặng hơn mồ côi.

Bảng dựng lại từ nội dung mỗi lượt chạy, KHÔNG phải kho lưu riêng, nên không có
gì phải đồng bộ và không bao giờ lệch nguồn. Tất định, không gọi model, không cắt
đoạn, không nhúng vector — ranh giới với truy hồi ngữ nghĩa lấy theo hồ sơ
"QN OS/00 Notes/02 Quick note/(C) Thẩm định gbrain — quyết định chưa adopt.md".

Miễn trừ báo oan: file nằm trong thư mục đã có mục lục Dataview trỏ vào (bảng
truy vấn sống liệt kê cả thư mục) KHÔNG tính là mồ côi — mục lục máy sinh là một
đường dẫn tới hợp lệ, chỉ là nó không viết bằng wikilink.

Cửa tra trong phiên:  python3 -m llmops.wikilink_adjacency --quanh "<tên file>"
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import EXEMPT_SEGMENTS, VAULT_QN_OS
from llmops.blind_spots import tim_wikilink

# Vùng không tính là nguồn liên kết hợp lệ: rác công cụ, thùng rác mềm, template gốc
NGUON_LOAI_TRU = ["/.obsidian/", "/node_modules/", "/.venv/", "/.git/",
                  "/98 Ignore/", "/99 Templates/"]

# Vùng không xét làm ứng viên mồ côi. Ba nhóm, mỗi nhóm một lý do đứng-riêng-là-đúng-vai:
#   · bộ miễn sẵn có của các máy dò khác (EXEMPT_SEGMENTS) + vùng máy
#   · khuôn chờ duplicate: (PROJECT TEMPLATE)
#   · log theo mốc thời gian · bản đã gửi · nội dung gác lại: Iteration Logs,
#     Inbox, Report (báo cáo đã gửi ra ngoài), _Để sau
UNG_VIEN_LOAI_TRU = EXEMPT_SEGMENTS + [
    "/.claude/", "/tasks/", "/(PROJECT TEMPLATE)/",
    "/06 Iteration Logs/", "/11 Iteration Logs/", "/00 Inbox/", "/Report/",
    "/_Để sau (chi tiết triển khai)/",
]


# ---------------------------------------------------------------- hàm thuần

def chi_muc_ten(duong_dan: list[str]) -> dict[str, list[str]]:
    """Tên gốc (không đuôi .md) → danh sách đường dẫn mang tên đó.

    Obsidian giải wikilink theo tên gốc nên một tên có thể ứng nhiều file.
    """
    ra: dict[str, list[str]] = {}
    for d in duong_dan:
        ten = d.rsplit("/", 1)[-1]
        if ten.endswith(".md"):
            ten = ten[:-3]
        ra.setdefault(ten, []).append(d)
    return ra


def giai_dich(dich: str, chi_muc: dict[str, list[str]]) -> str | None:
    """Đích wikilink → đường dẫn file, hoặc None nếu vault không có file đó."""
    ten = dich.rsplit("/", 1)[-1]
    if ten.endswith(".md"):
        ten = ten[:-3]
    ung = chi_muc.get(ten)
    return ung[0] if ung else None


def dao_chieu(di_ra: dict[str, list[str]]) -> dict[str, list[str]]:
    """Bảng liên kết đi ra → bảng liên kết đi vào; bỏ liên kết tự trỏ chính mình."""
    ra: dict[str, list[str]] = {}
    for nguon, dichs in di_ra.items():
        for d in dichs:
            if d == nguon:
                continue
            if nguon not in ra.setdefault(d, []):
                ra[d].append(nguon)
    return ra


def tim_dataview_folder(text: str) -> list[str]:
    """Thư mục được mệnh đề FROM của một khối dataview trỏ vào."""
    ra = []
    for khoi in re.findall(r"```dataview\n(.*?)```", text, re.DOTALL):
        for m in re.finditer(r'^\s*FROM\s+"([^"]+)"', khoi, re.MULTILINE | re.IGNORECASE):
            ra.append(m.group(1))
    return ra


def co_objective(text: str) -> bool:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    return bool(m and re.search(r"^objective:\s*\S", m.group(1), re.MULTILINE))


def loc_mo_coi(ung_vien: list[str], di_vao: dict[str, list[str]],
               thu_muc_co_muc_luc: list[str]) -> list[str]:
    """Ứng viên không có liên kết đi vào và không nằm TRỰC TIẾP trong thư mục có mục lục.

    Miễn trừ chỉ áp cho tầng trực tiếp, không áp cho cả cây thư mục con: truy vấn
    Dataview thường kèm mệnh đề WHERE lọc hẹp (Projects Index chỉ chọn file
    README), nên coi «FROM một thư mục» là «mọi file trong cây đã được liệt kê»
    sẽ che mất mồ côi thật ở các thư mục con.
    """
    tap = {tm for tm in thu_muc_co_muc_luc if tm}
    return [d for d in ung_vien
            if not di_vao.get(d) and d.rsplit("/", 1)[0] not in tap]


def loc_co_lap(ung_vien: list[str], di_ra: dict[str, list[str]],
               di_vao: dict[str, list[str]], co_muc_tieu: set[str]) -> list[str]:
    """Ứng viên khai objective mà rỗng cả liên kết đi ra lẫn đi vào."""
    return [d for d in ung_vien
            if d in co_muc_tieu and not di_ra.get(d) and not di_vao.get(d)]


# ------------------------------------------------------------- máy quét vault

def _tuong_doi(p: Path) -> str:
    return str(p.relative_to(VAULT_QN_OS.parent))


def _la_nguon(duong: str) -> bool:
    return not any(seg in duong for seg in NGUON_LOAI_TRU)


def _la_ung_vien(duong: str) -> bool:
    return duong.rsplit("/", 1)[-1].startswith("(C)") \
        and not any(seg in duong for seg in UNG_VIEN_LOAI_TRU)


def dung() -> dict:
    """Đọc vault một lượt, trả về bảng lân cận và các tập phái sinh.

    Khóa trả về: di_ra · di_vao · ung_vien · co_muc_tieu · thu_muc_co_muc_luc.
    Mọi đường dẫn là đường tương đối tính từ thư mục cha của vault (khớp cách
    mệnh đề FROM của Dataview viết đường dẫn, ví dụ "QN OS/03 Projects/...").
    """
    duong_dan: list[str] = []
    for f in sorted(VAULT_QN_OS.rglob("*.md")):
        d = _tuong_doi(f)
        if _la_nguon("/" + d):
            duong_dan.append(d)

    chi_muc = chi_muc_ten(duong_dan)
    di_ra: dict[str, list[str]] = {}
    co_muc_tieu: set[str] = set()
    thu_muc: list[str] = []

    for d in duong_dan:
        try:
            text = (VAULT_QN_OS.parent / d).read_text(encoding="utf-8")
        except OSError:
            continue
        thu_muc += tim_dataview_folder(text)
        if co_objective(text):
            co_muc_tieu.add(d)
        dichs = []
        for dich in tim_wikilink(text):
            giai = giai_dich(dich, chi_muc)
            if giai and giai not in dichs:
                dichs.append(giai)
        if dichs:
            di_ra[d] = dichs

    return {"di_ra": di_ra, "di_vao": dao_chieu(di_ra),
            "ung_vien": [d for d in duong_dan if _la_ung_vien("/" + d)],
            "co_muc_tieu": co_muc_tieu,
            "thu_muc_co_muc_luc": sorted(set(thu_muc))}


def quanh(ten: str) -> tuple[list[str], list[str]]:
    """Cửa tra một bước: trả về (được trỏ tới bởi, trỏ tới).

    Tra quan hệ tất định — chỉ đọc lại wikilink người viết đã đặt, không suy
    diễn mức liên quan. Một bước, không đệ quy.
    """
    b = dung()
    chi_muc = chi_muc_ten(list(b["di_ra"].keys()) + [
        d for ds in b["di_ra"].values() for d in ds] + b["ung_vien"])
    dich = giai_dich(ten, chi_muc)
    if dich is None:
        return [], []
    return b["di_vao"].get(dich, []), b["di_ra"].get(dich, [])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quanh", metavar="TÊN FILE",
                    help="in liên kết hai chiều quanh một file")
    args = ap.parse_args()

    if args.quanh:
        di_vao, di_ra = quanh(args.quanh)
        if not di_vao and not di_ra:
            print(f"không thấy file «{args.quanh}» trong vault, hoặc file không có liên kết nào")
            return
        print(f"— được trỏ tới bởi ({len(di_vao)}):")
        for d in di_vao:
            print(f"    {d}")
        print(f"— trỏ tới ({len(di_ra)}):")
        for d in di_ra:
            print(f"    {d}")
        return

    b = dung()
    print(f"file nguồn liên kết: {len(b['di_ra'])} file có liên kết đi ra")
    print(f"ứng viên xét mồ côi: {len(b['ung_vien'])} file (C)")
    print(f"thư mục có mục lục Dataview: {len(b['thu_muc_co_muc_luc'])}")
    mo_coi = loc_mo_coi(b["ung_vien"], b["di_vao"], b["thu_muc_co_muc_luc"])
    co_lap = loc_co_lap(b["ung_vien"], b["di_ra"], b["di_vao"], b["co_muc_tieu"])
    print(f"mồ côi: {len(mo_coi)} · cô lập hai chiều: {len(co_lap)}")


if __name__ == "__main__":
    main()
