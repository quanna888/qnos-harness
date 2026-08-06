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

Máy dò thứ bảy hiện thực hạng mục 5 (phiếu nguồn) của cùng ticket, mượn cơ chế
canh lệch của Qoder Repo Wiki rút về mức file:

  7. NGUỒN ĐỔI        — file (C) khai phiếu nguồn trong frontmatter (sources:
                     danh sách nguồn · sources_checked: mốc tra nguồn web ·
                     intent_notes: ghi chú định hướng để sinh lại). Nguồn local
                     có commit mới hơn lần sửa cuối của file đích, nguồn web có
                     mốc tra già quá URL_SOURCE_STALE_DAYS, hoặc nguồn khai mà
                     không tồn tại → một dòng điểm mù. Máy chỉ BÁO — việc sinh
                     lại chạy trong phiên có người ra lệnh, đọc phiếu làm đầu bài.

Luật cứng «cấm dòng mơ hồ»: mọi dòng điểm mù đi qua blind_spot_rows() — không có
tên file/nguồn cụ thể là ValueError, không bao giờ ra báo cáo. Mỗi máy dò có
trần dòng; không LLM, chạy trong ca đêm tất định.
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import EXEMPT_SEGMENTS, VAULT_ROOT, VAULT_QN_OS

LIVING_DOC_STALE_DAYS = 30
URL_SOURCE_STALE_DAYS = 90    # khớp cửa sổ nguồn 3 tháng của luật tra nguồn AI
CAP_PER_DETECTOR = 8

_DETECTOR_LABELS = {"so-song-cu": "sổ sống nguội", "nhan-treo": "nhãn treo",
         "wikilink-gay": "liên kết gãy", "mo-coi": "file mồ côi",
         "co-lap": "cô lập hai chiều", "lech-dau": "lệch dấu chuẩn",
         "nguon-doi": "nguồn đổi"}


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


def parse_source_ticket(text: str) -> dict | None:
    """Bóc phiếu nguồn từ frontmatter: sources (danh sách) · sources_checked (mốc
    tra nguồn web) · intent_notes (ghi chú định hướng). Không khai sources → None.
    Hàm thuần trên chuỗi — bộ đề máy kiểm được."""
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return None
    fm = m.group(1)
    block = re.search(r"^sources:\s*\n((?:[ \t]+-[^\n]*\n?)+)", fm, re.MULTILINE)
    if not block:
        return None
    sources = []
    for line in block.group(1).splitlines():
        entry = line.strip().lstrip("-").strip().strip("\"'")
        if entry:
            sources.append(entry)
    checked = re.search(r"^sources_checked:\s*[\"']?(\d{4}-\d{2}-\d{2})[\"']?\s*$", fm, re.MULTILINE)
    notes = re.search(r"^intent_notes:\s*(.+)$", fm, re.MULTILINE)
    return {"sources": sources,
            "sources_checked": checked.group(1) if checked else None,
            "intent_notes": notes.group(1).strip().strip("\"'") if notes else None}


def is_url_source(entry: str) -> bool:
    return entry.startswith(("http://", "https://"))


def source_newer(source_ts: float, target_ts: float) -> bool:
    """Nguồn đổi sau lần sửa cuối của file đích thì file đích có thể lỗi thời."""
    return source_ts > target_ts


def url_source_stale(checked: str, now: datetime, cap_days: int) -> int | None:
    """Tuổi mốc tra của nguồn web nếu vượt trần, không thì None; mốc hỏng → None
    (dòng lỗi định dạng do parse phía trên lo, không báo oan ở đây)."""
    try:
        age = (now - datetime.strptime(checked, "%Y-%m-%d")).days
    except (ValueError, TypeError):
        return None
    return age if age > cap_days else None


def blind_spot_rows(kind: str, source: str, detail: str) -> str:
    """Một dòng điểm mù chuẩn — nguồn rỗng là bug, chặn tại đây."""
    if not source.strip():
        raise ValueError("dòng điểm mù phải mang tên file/nguồn cụ thể")
    return f"[{_DETECTOR_LABELS.get(kind, kind)}] {source} — {detail}"


# ------------------------------------------------------------- máy quét vault

def _last_commit_ts(p: Path) -> float | None:
    """Thời điểm commit cuối chạm file/thư mục p, hỏi repo git chứa nó; ngoài git
    hoặc chưa commit lần nào → mtime (nguồn sửa tay chưa commit vẫn tính là đổi)."""
    run_dir = p if p.is_dir() else p.parent
    try:
        out = subprocess.run(["git", "-C", str(run_dir), "log", "-1", "--format=%ct",
                              "--", str(p)], capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return float(out.stdout.strip())
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    try:
        return p.stat().st_mtime
    except OSError:
        return None


def _resolve_source(entry: str) -> Path:
    """Nguồn khai dạng đường dẫn: `~` nở ra nhà, đường dẫn tương đối neo vào
    gốc AI Brain (VAULT_ROOT) — cùng quy ước với bảng lô khai phiếu đầu."""
    p = Path(entry).expanduser()
    return p if p.is_absolute() else VAULT_ROOT / entry


def source_drift_rows(target: Path, ticket: dict, now: datetime) -> list[str]:
    """Các dòng điểm mù của MỘT file đã khai phiếu nguồn. Ba loại: nguồn khai
    không tồn tại · nguồn local có commit mới hơn lần sửa cuối file đích ·
    nguồn web có mốc tra già quá trần."""
    rows: list[str] = []
    try:
        target_ts = target.stat().st_mtime
    except OSError:
        return rows
    urls = [s for s in ticket["sources"] if is_url_source(s)]
    for entry in ticket["sources"]:
        if is_url_source(entry):
            continue
        p = _resolve_source(entry)
        if not p.exists():
            rows.append(blind_spot_rows("nguon-doi", target.name,
                f"nguồn khai không tồn tại: {entry} — phiếu hỏng thì canh lệch bỏ sót trong im lặng"))
            continue
        ts = _last_commit_ts(p)
        if ts and source_newer(ts, target_ts):
            rows.append(blind_spot_rows("nguon-doi", target.name,
                f"nguồn {p.name} đổi sau lần sửa cuối ({datetime.fromtimestamp(ts):%d/%m/%Y}) — file có thể đang mô tả bản cũ; sinh lại theo phiếu trong frontmatter"))
    if urls:
        if ticket["sources_checked"] is None:
            rows.append(blind_spot_rows("nguon-doi", target.name,
                f"khai {len(urls)} nguồn web mà thiếu sources_checked — không có mốc tra thì không đo được tuổi nguồn"))
        else:
            age = url_source_stale(ticket["sources_checked"], now, URL_SOURCE_STALE_DAYS)
            if age is not None:
                rows.append(blind_spot_rows("nguon-doi", target.name,
                    f"mốc tra nguồn web đã {age} ngày (trần {URL_SOURCE_STALE_DAYS}) — tra lại {urls[0]} trước khi viện dẫn"))
    return rows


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
    source_tickets: list[tuple[Path, dict]] = []   # (file đích, phiếu nguồn đã bóc)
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
        ticket = parse_source_ticket(text)
        if ticket and ticket["sources"]:
            source_tickets.append((f, ticket))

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

    # Máy dò 7 — nguồn đổi: gọi git nên bọc riêng như hai module cấp kho.
    src_drift: list[str] = []
    try:
        for target, ticket in source_tickets:
            src_drift += source_drift_rows(target, ticket, now)
    except Exception as e:
        src_drift.append(blind_spot_rows("nguon-doi", "llmops/blind_spots.py",
                                     f"máy dò nguồn đổi không chạy được: {e}"))

    out = []
    for group in (stale_living_docs, dangling, broken, orphans, isolated, stamp_drift, src_drift):
        out += group[:CAP_PER_DETECTOR]
        if len(group) > CAP_PER_DETECTOR:
            out.append(blind_spot_rows("tràn", group[0].split("] ", 1)[1].split(" — ")[0],
                                   f"… cùng nhóm còn {len(group) - CAP_PER_DETECTOR} mục nữa"))
    return out


if __name__ == "__main__":
    for line in scan():
        print(line)
