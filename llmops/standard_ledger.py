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

  python3 -m llmops.standard_ledger --seed   # lint toàn bộ file (C), ghi dấu file sạch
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

LEDGER_FILE = TRACES_DIR / "standard-ledger.jsonl"
STANDARD_FULL_TEXT = REPO_ROOT / "rules" / "full-text" / "document-standard.md"
STAMP_LEN = 12

CANDIDATE_EXCLUDES = EXEMPT_SEGMENTS + ["/.claude/", "/tasks/"]


# ---------------------------------------------------------------- hàm thuần

def hash_of(*content: str) -> str:
    """Chuỗi băm ngắn của các nguồn, theo đúng thứ tự truyền vào."""
    h = hashlib.sha256()
    for part in content:
        h.update(part.encode("utf-8"))
        h.update(b"\x00")          # phân cách để "ab"+"c" khác "a"+"bc"
    return h.hexdigest()[:STAMP_LEN]


def ledger_row(fpath: str, stamp: str, at: str) -> str:
    return json.dumps({"file": fpath, "stamp": stamp, "at": at}, ensure_ascii=False)


def read_ledger(p: Path) -> dict[str, str]:
    """Sổ → {đường dẫn: dấu}. Dòng sau thắng dòng trước; dòng hỏng bị bỏ qua."""
    ra: dict[str, str] = {}
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return ra
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and d.get("file"):
            ra[d["file"]] = d.get("stamp", "")
    return ra


def write_ledger(p: Path, record: dict[str, str], default_stamp: str, at: str) -> None:
    """Ghi lại toàn sổ — mỗi file một dòng, thay vì bồi thêm để sổ không phình."""
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix(p.suffix + ".tam")
    temp.write_text("".join(ledger_row(f, d or default_stamp, at) + "\n"
                           for f, d in sorted(record.items())), encoding="utf-8")
    temp.replace(p)


def drift_of(ledger: dict[str, str], current_stamp: str) -> list[str]:
    """File có dấu khác dấu hiện hành — chấm sạch dưới bộ chuẩn đã đổi."""
    return sorted(f for f, d in ledger.items() if d != current_stamp)


# ------------------------------------------------------------- máy quét vault

def current_stamp() -> str:
    """Dấu của bộ chuẩn đang hiệu lực — băm bản toàn văn ghép máy lint."""
    return hash_of(STANDARD_FULL_TEXT.read_text(encoding="utf-8"),
               Path(LINTER).read_text(encoding="utf-8"))


def _candidates() -> list[Path]:
    ra = []
    for f in sorted(VAULT_QN_OS.rglob("(C)*.md")):
        fpath = str(f)
        if any(seg in fpath for seg in CANDIDATE_EXCLUDES):
            continue
        ra.append(f)
    return ra


def seed(now: datetime | None = None) -> dict[str, int]:
    """Lint mọi file (C) ứng viên; file sạch CHƯA CÓ TRONG SỔ được ghi dấu hiện hành.

    Luật cứng: file đã có dấu thì KHÔNG bị ghi đè, kể cả khi nó vẫn lint sạch.
    Dấu mang nghĩa «file đã được người đọc lại dưới bộ chuẩn này», không phải
    «máy lint vừa cho qua» — bộ chuẩn có tám luật mà máy không kiểm được. Ghi đè
    sẽ tự xóa tín hiệu lệch trước khi ai kịp đọc, nên chạy trong ca đêm là an
    toàn: mỗi đêm chỉ nhận file mới, không bao giờ xóa việc đang chờ.

    Muốn đóng dấu lại sau khi đã đọc: mark(<đường dẫn>).

    File chưa lint sạch KHÔNG vào sổ — chúng đã nằm ở kênh cờ đỏ lint của báo cáo
    sáng, không đếm hai lần. File máy sinh (linter trả None) cũng không vào sổ.
    """
    sys.path.insert(0, str(REPO_ROOT / "gates"))
    from lint_document import lint

    now = now or datetime.now()
    at = now.isoformat(timespec="seconds")
    stamp = current_stamp()
    ledger = read_ledger(LEDGER_FILE)
    count = {"new": 0, "existing": 0, "errors": 0, "generated": 0}

    for f in _candidates():
        key = str(f.relative_to(VAULT_QN_OS.parent))
        if key in ledger:
            count["existing"] += 1
            continue
        try:
            errs = lint(str(f))
        except Exception:
            count["errors"] += 1
            continue
        if errs is None:
            count["generated"] += 1
            continue
        if errs:
            count["errors"] += 1
            continue
        ledger[key] = stamp
        count["new"] += 1

    write_ledger(LEDGER_FILE, ledger, stamp, at)
    return count


def mark(rel_path: str, now: datetime | None = None) -> None:
    """Đóng dấu hiện hành cho một file — dùng SAU khi người đã đọc lại file đó."""
    now = now or datetime.now()
    ledger = read_ledger(LEDGER_FILE)
    ledger[rel_path] = current_stamp()
    write_ledger(LEDGER_FILE, ledger, current_stamp(), now.isoformat(timespec="seconds"))


def mark_all(now: datetime | None = None) -> int:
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
    ledger = read_ledger(LEDGER_FILE)
    if not ledger:
        return 0
    stamp = current_stamp()
    write_ledger(LEDGER_FILE, {f: stamp for f in ledger}, stamp, now.isoformat(timespec="seconds"))
    return len(ledger)


def scan_drift() -> list[str]:
    """Danh sách file trong sổ có dấu lệch bộ chuẩn hiện hành."""
    return drift_of(read_ledger(LEDGER_FILE), current_stamp())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", action="store_true",
                    help="ghi dấu hiện hành cho file (C) lint sạch chưa có trong sổ")
    ap.add_argument("--mark", metavar="ĐƯỜNG DẪN",
                    help="đóng dấu lại một file sau khi đã đọc lại theo chuẩn mới")
    ap.add_argument("--mark-all", action="store_true",
                    help="đóng dấu lại mọi file trong sổ — chỉ dùng khi nguồn chuẩn "
                         "đổi thuần hình thức, không đụng tám luật nền")
    args = ap.parse_args()

    print(f"dấu chuẩn hiện hành: {current_stamp()}")
    if args.mark:
        mark(args.mark)
        print(f"đã đóng dấu lại: {args.mark}")
        return
    if args.mark_all:
        n = mark_all()
        print(f"đã đóng dấu lại toàn sổ: {n} file")
        return
    if args.seed:
        count = seed()
        print(f"gieo sổ xong — mới {count['new']} · đã có giữ nguyên {count['existing']} · "
              f"còn lỗi {count['errors']} · máy sinh {count['generated']}")
        print(f"sổ: {LEDGER_FILE}")
        return

    drifts = scan_drift()
    print(f"sổ có {len(read_ledger(LEDGER_FILE))} file · lệch dấu: {len(drifts)}")
    for f in drifts[:20]:
        print(f"    {f}")


if __name__ == "__main__":
    main()
