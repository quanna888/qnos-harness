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

Luật cứng «cấm dòng mơ hồ»: mọi dòng điểm mù đi qua blind_spot_rows() — không có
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

LIVING_DOC_STALE_DAYS = 30
CAP_PER_DETECTOR = 8

_DETECTOR_LABELS = {"so-song-cu": "sổ sống nguội", "nhan-treo": "nhãn treo",
         "wikilink-gay": "liên kết gãy", "mo-coi": "file mồ côi",
         "co-lap": "cô lập hai chiều", "lech-dau": "lệch dấu chuẩn"}


# ---------------------------------------------------------------- hàm thuần

def is_living_doc(text: str) -> bool:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    return bool(m and re.search(r'^loai:\s*"?so-song"?\s*$', m.group(1), re.MULTILINE))


def find_dangling_labels(text: str) -> list[tuple[int, str]]:
    """Dòng chứa TODO/FIXME đứng như từ riêng (không bắt chuỗi giữa tên hàm)."""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if re.search(r"\b(TODO|FIXME)\b", line):
            out.append((lineno, line.strip()[:100]))
    return out


def find_wikilinks(text: str) -> list[str]:
    """Mọi đích wikilink trong văn bản — bỏ phần #heading và |alias."""
    out = []
    for m in re.finditer(r"\[\[([^\[\]]+?)\]\]", text):
        # trong bảng markdown, pipe của alias bị escape thành \| — trả về pipe thường trước khi tách
        target = m.group(1).replace("\\|", "|").split("|")[0].split("#")[0].strip()
        if target:
            out.append(target)
    return out


def broken_wikilinks(links: list[str], stems: set[str]) -> list[str]:
    """So đích link với kho tên: bỏ đường dẫn, bỏ đuôi .md (Obsidian resolve
    theo tên gốc); giữ nguyên đuôi khác (.pptx, .excalidraw…) để so tên đầy đủ."""
    out = []
    for l in links:
        item_name = l.rsplit("/", 1)[-1]
        if item_name.endswith(".md"):
            item_name = item_name[:-3]
        if item_name not in stems:
            out.append(l)
    return out


def blind_spot_rows(kind: str, source: str, detail: str) -> str:
    """Một dòng điểm mù chuẩn — nguồn rỗng là bug, chặn tại đây."""
    if not source.strip():
        raise ValueError("dòng điểm mù phải mang tên file/nguồn cụ thể")
    return f"[{_DETECTOR_LABELS.get(kind, kind)}] {source} — {detail}"


# ------------------------------------------------------------- máy quét vault

def _content_files():
    for f in sorted(VAULT_QN_OS.rglob("*.md")):
        fpath = str(f)
        if any(seg in fpath for seg in EXEMPT_SEGMENTS) or "/.claude/" in fpath \
                or "/tasks/" in fpath:
            continue
        yield f


def scan(now: datetime | None = None) -> list[str]:
    now = now or datetime.now()
    stale_living_docs: list[str] = []
    dangling: list[str] = []
    links: list[tuple[str, str]] = []          # (tên file nguồn, đích link)
    stems: set[str] = set()
    for f in VAULT_QN_OS.rglob("*"):
        if f.is_file():
            stems.add(f.stem if f.suffix == ".md" else f.name)

    for f in _content_files():
        try:
            text = f.read_text(encoding="utf-8")
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
        except OSError:
            continue
        if is_living_doc(text):
            age_days = (now - mtime).days
            if age_days > LIVING_DOC_STALE_DAYS:
                stale_living_docs.append(blind_spot_rows(
                    "so-song-cu", f.name,
                    f"{age_days} ngày không cập nhật — sổ sống là file phải lớn dần qua các phiên"))
        if f.name.startswith("(C)") and "Backlog" not in f.name:
            for lineno, line in find_dangling_labels(text)[:3]:
                dangling.append(blind_spot_rows(
                    "nhan-treo", f.name,
                    f"dòng {lineno}: «{line}» — việc chờ phải về Backlog/ticket, mệnh đề dang dở phải có chủ"))
        if f.name.startswith("(C)"):
            for target in find_wikilinks(text):
                links.append((f.name, target))

    broken: list[str] = []
    reported: set[tuple[str, str]] = set()
    for item_name, target in links:
        if broken_wikilinks([target], stems) and (item_name, target) not in reported:
            reported.add((item_name, target))
            broken.append(blind_spot_rows(
                "wikilink-gay", item_name,
                f"trỏ [[{target}]] — file này không tồn tại trong vault"))

    # Ba máy dò cấp kho — quét trên quan hệ giữa các file. Bọc riêng vì chúng đọc
    # lại toàn vault: một module cấp kho hỏng không được làm mất ba máy dò trên.
    orphans: list[str] = []
    isolated: list[str] = []
    stamp_drift: list[str] = []
    try:
        from llmops.wikilink_adjacency import summary, filter_isolated, filter_orphans
        b = summary()
        for d in filter_orphans(b["candidates"], b["incoming"], b["dirs_with_index"]):
            orphans.append(blind_spot_rows(
                "mo-coi", d,
                "không file nào trỏ tới — tài liệu viết xong mà không mạch nào dùng"))
        for d in filter_isolated(b["candidates"], b["outgoing"], b["incoming"], b["has_objective"]):
            isolated.append(blind_spot_rows(
                "co-lap", d,
                "khai objective nhưng không có liên kết vào lẫn ra — tự nhận có vai mà không nối vào đâu"))
    except Exception as e:
        orphans.append(blind_spot_rows("mo-coi", "llmops/wikilink_adjacency.py",
                                   f"máy dò lân cận không chạy được: {e}"))

    try:
        from llmops.standard_ledger import current_stamp, scan_drift
        stamp = current_stamp()
        for d in scan_drift():
            stamp_drift.append(blind_spot_rows(
                "lech-dau", d,
                f"chấm sạch dưới bộ chuẩn khác dấu hiện hành ({stamp}) — cần đọc lại theo chuẩn mới"))
    except Exception as e:
        stamp_drift.append(blind_spot_rows("lech-dau", "llmops/standard_ledger.py",
                                     f"máy dò dấu chuẩn không chạy được: {e}"))

    out = []
    for group in (stale_living_docs, dangling, broken, orphans, isolated, stamp_drift):
        out += group[:CAP_PER_DETECTOR]
        if len(group) > CAP_PER_DETECTOR:
            out.append(blind_spot_rows("tràn", group[0].split("] ", 1)[1].split(" — ")[0],
                                   f"… cùng nhóm còn {len(group) - CAP_PER_DETECTOR} mục nữa"))
    return out


if __name__ == "__main__":
    for line in scan():
        print(line)
