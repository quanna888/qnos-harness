"""Sổ dấu chuẩn — hạng mục 2 ticket Hai máy dò cấp kho
(QN OS/03 Projects/Harness vận hành vault/(C) Ticket — Hai máy dò cấp kho.md).

Bài toán: một file (C) chấm sạch hôm nay không có nghĩa nó còn sạch sau khi bộ
chuẩn đổi. Không có gì trong vault ghi lại file đã được chấm dưới bộ chuẩn nào,
nên sửa chuẩn là hành động mù — không ai biết bao nhiêu file rơi vào diện phải
đọc lại.

DẤU CHUẨN = chuỗi băm ngắn của hai file quyết định kết quả chấm: bản toàn văn
chuẩn (rules/full-text/document-standard.md) ghép với máy lint (gates/lint_document.py).
Hai file đó đổi thì kết quả chấm đổi, nên chúng là nguồn duy nhất của dấu.

SỔ để NGOÀI vault (traces/standard-ledger.jsonl) chứ không đóng dấu vào frontmatter:
chuẩn khai frontmatter đúng ba trường và linter kiểm điều đó, nên thêm trường thứ
tư buộc phải sửa chính bản chuẩn — mà sửa chuẩn lại làm lệch dấu của mọi file,
thành vòng tự ăn.

Máy chỉ SINH DANH SÁCH cho người đọc lại; cấm tự viết lại file nội dung. Đây là
chỗ cơ chế này lệch khỏi nguồn mượn (gbrain tái sinh tự động an toàn vì artifact
phái sinh của họ là vector, còn ở đây artifact là văn bản Giám đốc đọc).

  python3 -m llmops.standard_ledger --gieo   # lint toàn bộ file (C), ghi dấu file sạch
  python3 -m llmops.standard_ledger          # báo số file lệch dấu
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import (EXEMPT_SEGMENTS, LINTER, REPO_ROOT, TRACES_DIR,
                           VAULT_QN_OS)

SO_FILE = TRACES_DIR / "standard-ledger.jsonl"
CHUAN_TOAN_VAN = REPO_ROOT / "rules" / "full-text" / "document-standard.md"
DAI_DAU = 12

UNG_VIEN_LOAI_TRU = EXEMPT_SEGMENTS + ["/.claude/", "/tasks/"]


# ---------------------------------------------------------------- hàm thuần

def bam(*noi_dung: str) -> str:
    """Chuỗi băm ngắn của các nguồn, theo đúng thứ tự truyền vào."""
    h = hashlib.sha256()
    for phan in noi_dung:
        h.update(phan.encode("utf-8"))
        h.update(b"\x00")          # phân cách để "ab"+"c" khác "a"+"bc"
    return h.hexdigest()[:DAI_DAU]


def dong_so(duong: str, dau: str, luc: str) -> str:
    return json.dumps({"file": duong, "dau": dau, "luc": luc}, ensure_ascii=False)


def doc_so(p: Path) -> dict[str, str]:
    """Sổ → {đường dẫn: dấu}. Dòng sau thắng dòng trước; dòng hỏng bị bỏ qua."""
    ra: dict[str, str] = {}
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return ra
    for dong in text.splitlines():
        dong = dong.strip()
        if not dong:
            continue
        try:
            d = json.loads(dong)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and d.get("file"):
            ra[d["file"]] = d.get("dau", "")
    return ra


def ghi_so(p: Path, ban_ghi: dict[str, str], dau_mac_dinh: str, luc: str) -> None:
    """Ghi lại toàn sổ — mỗi file một dòng, thay vì bồi thêm để sổ không phình."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_suffix(p.suffix + ".tam")
    tam.write_text("".join(dong_so(f, d or dau_mac_dinh, luc) + "\n"
                           for f, d in sorted(ban_ghi.items())), encoding="utf-8")
    tam.replace(p)


def lech(so: dict[str, str], dau_hien_hanh: str) -> list[str]:
    """File có dấu khác dấu hiện hành — chấm sạch dưới bộ chuẩn đã đổi."""
    return sorted(f for f, d in so.items() if d != dau_hien_hanh)


# ------------------------------------------------------------- máy quét vault

def dau_hien_hanh() -> str:
    """Dấu của bộ chuẩn đang hiệu lực — băm bản toàn văn ghép máy lint."""
    return bam(CHUAN_TOAN_VAN.read_text(encoding="utf-8"),
               Path(LINTER).read_text(encoding="utf-8"))


def _ung_vien() -> list[Path]:
    ra = []
    for f in sorted(VAULT_QN_OS.rglob("(C)*.md")):
        duong = str(f)
        if any(seg in duong for seg in UNG_VIEN_LOAI_TRU):
            continue
        ra.append(f)
    return ra


def gieo(now: datetime | None = None) -> dict[str, int]:
    """Lint mọi file (C) ứng viên; file sạch CHƯA CÓ TRONG SỔ được ghi dấu hiện hành.

    Luật cứng: file đã có dấu thì KHÔNG bị ghi đè, kể cả khi nó vẫn lint sạch.
    Dấu mang nghĩa «file đã được người đọc lại dưới bộ chuẩn này», không phải
    «máy lint vừa cho qua» — bộ chuẩn có tám luật mà máy không kiểm được. Ghi đè
    sẽ tự xóa tín hiệu lệch trước khi ai kịp đọc, nên chạy trong ca đêm là an
    toàn: mỗi đêm chỉ nhận file mới, không bao giờ xóa việc đang chờ.

    Muốn đóng dấu lại sau khi đã đọc: danh_dau(<đường dẫn>).

    File chưa lint sạch KHÔNG vào sổ — chúng đã nằm ở kênh cờ đỏ lint của báo cáo
    sáng, không đếm hai lần. File máy sinh (linter trả None) cũng không vào sổ.
    """
    sys.path.insert(0, str(REPO_ROOT / "gates"))
    from lint_document import lint

    now = now or datetime.now()
    luc = now.isoformat(timespec="seconds")
    dau = dau_hien_hanh()
    so = doc_so(SO_FILE)
    dem = {"moi": 0, "da_co": 0, "loi": 0, "may_sinh": 0}

    for f in _ung_vien():
        khoa = str(f.relative_to(VAULT_QN_OS.parent))
        if khoa in so:
            dem["da_co"] += 1
            continue
        try:
            errs = lint(str(f))
        except Exception:
            dem["loi"] += 1
            continue
        if errs is None:
            dem["may_sinh"] += 1
            continue
        if errs:
            dem["loi"] += 1
            continue
        so[khoa] = dau
        dem["moi"] += 1

    ghi_so(SO_FILE, so, dau, luc)
    return dem


def danh_dau(duong_tuong_doi: str, now: datetime | None = None) -> None:
    """Đóng dấu hiện hành cho một file — dùng SAU khi người đã đọc lại file đó."""
    now = now or datetime.now()
    so = doc_so(SO_FILE)
    so[duong_tuong_doi] = dau_hien_hanh()
    ghi_so(SO_FILE, so, dau_hien_hanh(), now.isoformat(timespec="seconds"))


def danh_dau_tat_ca(now: datetime | None = None) -> int:
    """Đóng dấu lại MỌI file đang trong sổ — trả về số file đã đóng dấu.

    Đường thoát cho thay đổi thuần hình thức ở nguồn chuẩn (sửa một wikilink, sửa
    lỗi chính tả, thêm ví dụ): dấu là chuỗi băm toàn nội dung nên mọi sửa đổi đều
    làm nó chuyển, kể cả sửa không đụng tám luật nền. Băm toàn nội dung là cố ý —
    máy không bỏ sót thay đổi nào; đổi lại phải có chỗ cho người tuyên bố «thay
    đổi này không đòi đọc lại». Lệnh này là chỗ đó, và nó là quyết định của người,
    không phải bước tự động của ca đêm.

    Không nạp thêm file mới vào sổ — việc đó là của gieo().
    """
    now = now or datetime.now()
    so = doc_so(SO_FILE)
    if not so:
        return 0
    dau = dau_hien_hanh()
    ghi_so(SO_FILE, {f: dau for f in so}, dau, now.isoformat(timespec="seconds"))
    return len(so)


def quet_lech() -> list[str]:
    """Danh sách file trong sổ có dấu lệch bộ chuẩn hiện hành."""
    return lech(doc_so(SO_FILE), dau_hien_hanh())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gieo", action="store_true",
                    help="ghi dấu hiện hành cho file (C) lint sạch chưa có trong sổ")
    ap.add_argument("--danh-dau", metavar="ĐƯỜNG DẪN",
                    help="đóng dấu lại một file sau khi đã đọc lại theo chuẩn mới")
    ap.add_argument("--danh-dau-tat-ca", action="store_true",
                    help="đóng dấu lại mọi file trong sổ — chỉ dùng khi nguồn chuẩn "
                         "đổi thuần hình thức, không đụng tám luật nền")
    args = ap.parse_args()

    print(f"dấu chuẩn hiện hành: {dau_hien_hanh()}")
    if args.danh_dau:
        danh_dau(args.danh_dau)
        print(f"đã đóng dấu lại: {args.danh_dau}")
        return
    if args.danh_dau_tat_ca:
        n = danh_dau_tat_ca()
        print(f"đã đóng dấu lại toàn sổ: {n} file")
        return
    if args.gieo:
        dem = gieo()
        print(f"gieo sổ xong — mới {dem['moi']} · đã có giữ nguyên {dem['da_co']} · "
              f"còn lỗi {dem['loi']} · máy sinh {dem['may_sinh']}")
        print(f"sổ: {SO_FILE}")
        return

    lechs = quet_lech()
    print(f"sổ có {len(doc_so(SO_FILE))} file · lệch dấu: {len(lechs)}")
    for f in lechs[:20]:
        print(f"    {f}")


if __name__ == "__main__":
    main()
