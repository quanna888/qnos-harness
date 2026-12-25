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
"QN OS/00 Notes/01 Working/_Đã xong/(C) Thẩm định gbrain — quyết định chưa adopt.md".

Miễn trừ báo oan: file nằm trong thư mục đã có mục lục Dataview trỏ vào (bảng
truy vấn sống liệt kê cả thư mục) KHÔNG tính là mồ côi — mục lục máy sinh là một
đường dẫn tới hợp lệ, chỉ là nó không viết bằng wikilink.

Cửa tra trong phiên:  python3 -m llmops.wikilink_adjacency --around "<tên file>"
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import EXEMPT_SEGMENTS, VAULT_QN_OS
from llmops.blind_spots import find_wikilinks

# Vùng không tính là nguồn liên kết hợp lệ: rác công cụ, thùng rác mềm, template gốc
SOURCE_EXCLUDES = ["/.obsidian/", "/node_modules/", "/.venv/", "/.git/",
                  "/98 Ignore/", "/99 Templates/"]

# Vùng không xét làm ứng viên mồ côi. Ba nhóm, mỗi nhóm một lý do đứng-riêng-là-đúng-vai:
#   · bộ miễn sẵn có của các máy dò khác (EXEMPT_SEGMENTS) + vùng máy
#   · khuôn chờ duplicate: (PROJECT TEMPLATE)
#   · log theo mốc thời gian · bản đã gửi · nội dung gác lại: Iteration Logs,
#     Inbox, Report (báo cáo đã gửi ra ngoài), _Để sau
CANDIDATE_EXCLUDES = EXEMPT_SEGMENTS + [
    "/.claude/", "/tasks/", "/(PROJECT TEMPLATE)/",
    "/06 Iteration Logs/", "/11 Iteration Logs/", "/00 Inbox/", "/Report/",
    "/_Để sau (chi tiết triển khai)/",
]


# ---------------------------------------------------------------- hàm thuần

def index_names(paths: list[str]) -> dict[str, list[str]]:
    """Tên gốc (không đuôi .md) → danh sách đường dẫn mang tên đó.

    Obsidian giải wikilink theo tên gốc nên một tên có thể ứng nhiều file.
    """
    ra: dict[str, list[str]] = {}
    for d in paths:
        item_name = d.rsplit("/", 1)[-1]
        if item_name.endswith(".md"):
            item_name = item_name[:-3]
        ra.setdefault(item_name, []).append(d)
    return ra


def gloss(target: str, index: dict[str, list[str]]) -> str | None:
    """Đích wikilink → đường dẫn file, hoặc None nếu vault không có file đó."""
    item_name = target.rsplit("/", 1)[-1]
    if item_name.endswith(".md"):
        item_name = item_name[:-3]
    cand = index.get(item_name)
    return cand[0] if cand else None


def reverse_map(outgoing: dict[str, list[str]]) -> dict[str, list[str]]:
    """Bảng liên kết đi ra → bảng liên kết đi vào; bỏ liên kết tự trỏ chính mình."""
    ra: dict[str, list[str]] = {}
    for source, targets in outgoing.items():
        for d in targets:
            if d == source:
                continue
            if source not in ra.setdefault(d, []):
                ra[d].append(source)
    return ra


def tim_dataview_folder(text: str) -> list[str]:
    """Thư mục được mệnh đề FROM của một khối dataview trỏ vào."""
    ra = []
    for block in re.findall(r"```dataview\n(.*?)```", text, re.DOTALL):
        for m in re.finditer(r'^\s*FROM\s+"([^"]+)"', block, re.MULTILINE | re.IGNORECASE):
            ra.append(m.group(1))
    return ra


NAME_EXCLUDE = re.compile(r'^file\.name\s*!=\s*"([^"]+)"$', re.IGNORECASE)
NAME_NOT_CONTAINS = re.compile(r'^!\s*contains\(\s*file\.name\s*,\s*"([^"]+)"\s*\)$', re.IGNORECASE)


DATAVIEW_KEYWORDS = ("TABLE", "LIST", "TASK", "CALENDAR", "FROM", "WHERE", "SORT",
                     "GROUP", "FLATTEN", "LIMIT")
FROM_SINGLE_FOLDER = re.compile(r'^"([^"]+)"$')


def _dataview_clauses(block: str) -> list[tuple[str, str]]:
    """Khối dataview → danh sách (từ khóa, phần thân); dòng không mở bằng từ khóa
    là phần nối của mệnh đề ngay trước (ví dụ vế AND xuống dòng)."""
    clauses: list[list[str]] = []
    for line in block.splitlines():
        s = line.strip()
        if not s:
            continue
        word = s.split(None, 1)[0].upper()
        if word in DATAVIEW_KEYWORDS:
            clauses.append([word, s[len(word):].strip()])
        elif clauses:
            clauses[-1][1] += " " + s
    return [(k, v) for k, v in clauses]


def parse_dataview_blocks(text: str) -> list[dict]:
    """Mỗi khối dataview → thư mục FROM, điều kiện lọc, giới hạn.

    name_only = True CHỈ khi khối liệt kê từng file của cả cây thư mục: truy vấn
    TABLE hay LIST, FROM đúng một thư mục trong nháy, không GROUP BY / FLATTEN,
    và mọi vế WHERE (gộp mọi dòng WHERE) chỉ loại theo tên file nối bằng AND.
    Còn lại là lọc hẹp hoặc chưa đọc được: không tính là liệt kê cả cây.
    """
    ra = []
    for block in re.findall(r"```dataview\n(.*?)```", text, re.DOTALL):
        clauses = _dataview_clauses(block)
        froms = [v for k, v in clauses if k == "FROM"]
        if len(froms) != 1:
            continue
        folder = FROM_SINGLE_FOLDER.match(froms[0])
        kinds = [k for k, _ in clauses]
        name_only = bool(folder) and bool(kinds) and kinds[0] in ("TABLE", "LIST") \
            and "GROUP" not in kinds and "FLATTEN" not in kinds
        names, contains = [], []
        where = " AND ".join(v for k, v in clauses if k == "WHERE")
        if where:
            for clause in re.split(r"\s+AND\s+", where, flags=re.IGNORECASE):
                a, b = NAME_EXCLUDE.match(clause.strip()), NAME_NOT_CONTAINS.match(clause.strip())
                if a:
                    names.append(a.group(1))
                elif b:
                    contains.append(b.group(1))
                else:
                    name_only = False
        limits = [v for k, v in clauses if k == "LIMIT"]
        sorts = [v for k, v in clauses if k == "SORT"]
        limit = int(limits[-1]) if limits and limits[-1].isdigit() else None
        if limits and limit is None:
            name_only = False
        sort_ok = bool(sorts) and re.fullmatch(r"file\.mtime\s+DESC", sorts[-1], re.IGNORECASE)
        ra.append({"folder": (folder.group(1) if folder else froms[0]).rstrip("/"),
                   "name_only": name_only,
                   "excluded_names": names, "excluded_contains": contains,
                   "limit": limit, "sort_mtime_desc": bool(sort_ok) and len(sorts) == 1})
    return ra


def _listed(path: str, b: dict) -> bool:
    if not path.startswith(b["folder"] + "/"):
        return False
    name = path.rsplit("/", 1)[-1]
    name = name[:-3] if name.endswith(".md") else name
    return name not in b["excluded_names"] and not any(c in name for c in b["excluded_contains"])


def dataview_covered(blocks: list[dict], mtimes: dict[str, float],
                     rank_mtimes: dict[str, float] | None = None) -> set[str]:
    """File (trong `mtimes`) mà một mục lục Dataview liệt kê qua cả cây thư mục con.

    Có LIMIT thì chỉ tính khi sắp đúng một lần theo ngày sửa mới nhất, và xếp hạng
    trên MỌI file .md của cây (`rank_mtimes`, kể cả file ngoài vùng quét) vì Dataview
    cũng đếm chúng vào N dòng đầu.
    """
    rank = rank_mtimes if rank_mtimes is not None else mtimes
    covered: set[str] = set()
    for b in blocks:
        if not b["name_only"] or (b["limit"] is not None and not b["sort_mtime_desc"]):
            continue
        if b["limit"] is None:
            covered.update(p for p in mtimes if _listed(p, b))
            continue
        rows = sorted(((m, p) for p, m in rank.items() if _listed(p, b)), reverse=True)
        top = {p for _, p in rows[:b["limit"]]}
        covered.update(p for p in mtimes if p in top)
    return covered


def has_objective(text: str) -> bool:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    return bool(m and re.search(r"^objective:\s*\S", m.group(1), re.MULTILINE))


def filter_orphans(candidates: list[str], incoming: dict[str, list[str]],
               dirs_with_index: list[str], covered: set[str] | frozenset = frozenset()) -> list[str]:
    """Ứng viên không có liên kết đi vào và không nằm TRỰC TIẾP trong thư mục có mục lục.

    Miễn trừ chỉ áp cho tầng trực tiếp, không áp cho cả cây thư mục con: truy vấn
    Dataview thường kèm mệnh đề WHERE lọc hẹp (Projects Index chỉ chọn file
    README), nên coi «FROM một thư mục» là «mọi file trong cây đã được liệt kê»
    sẽ che mất mồ côi thật ở các thư mục con. File mà mục lục liệt kê cả cây
    (`covered`, xem dataview_covered) thì được miễn ở mọi tầng.
    """
    dirs_set = {tm for tm in dirs_with_index if tm}
    return [d for d in candidates
            if not incoming.get(d) and d not in covered
            and d.rsplit("/", 1)[0] not in dirs_set]


def filter_isolated(candidates: list[str], outgoing: dict[str, list[str]],
               incoming: dict[str, list[str]], with_objective: set[str],
               covered: set[str] | frozenset = frozenset()) -> list[str]:
    """Ứng viên khai objective mà rỗng cả liên kết đi ra lẫn đi vào
    (được mục lục Dataview liệt kê cũng tính là có đường đi vào)."""
    return [d for d in candidates
            if d in with_objective and not outgoing.get(d) and not incoming.get(d)
            and d not in covered]


# ------------------------------------------------------------- máy quét vault

def _relative(p: Path) -> str:
    return str(p.relative_to(VAULT_QN_OS.parent))


def _is_source(fpath: str) -> bool:
    return not any(seg in fpath for seg in SOURCE_EXCLUDES)


def _is_candidate(fpath: str) -> bool:
    return fpath.rsplit("/", 1)[-1].startswith("(C)") \
        and not any(seg in fpath for seg in CANDIDATE_EXCLUDES)


def _all_mtimes() -> dict[str, float]:
    """Ngày sửa của MỌI file .md trong vault, kể cả vùng không quét — để xếp hạng LIMIT."""
    ra: dict[str, float] = {}
    for f in VAULT_QN_OS.rglob("*.md"):
        try:
            ra[_relative(f)] = f.stat().st_mtime
        except OSError:
            continue
    return ra


def summary() -> dict:
    """Đọc vault một lượt, trả về bảng lân cận và các tập phái sinh.

    Khóa trả về: di_ra · di_vao · ung_vien · co_muc_tieu · thu_muc_co_muc_luc.
    Mọi đường dẫn là đường tương đối tính từ thư mục cha của vault (khớp cách
    mệnh đề FROM của Dataview viết đường dẫn, ví dụ "QN OS/03 Projects/...").
    """
    paths: list[str] = []
    for f in sorted(VAULT_QN_OS.rglob("*.md")):
        d = _relative(f)
        if _is_source("/" + d):
            paths.append(d)

    index = index_names(paths)
    outgoing: dict[str, list[str]] = {}
    with_objective: set[str] = set()
    directory: list[str] = []
    blocks: list[dict] = []
    mtimes: dict[str, float] = {}

    for d in paths:
        try:
            text = (VAULT_QN_OS.parent / d).read_text(encoding="utf-8")
        except OSError:
            continue
        directory += tim_dataview_folder(text)
        blocks += parse_dataview_blocks(text)
        try:
            mtimes[d] = (VAULT_QN_OS.parent / d).stat().st_mtime
        except OSError:
            pass
        if has_objective(text):
            with_objective.add(d)
        targets = []
        for target in find_wikilinks(text):
            gloss_text = gloss(target, index)
            if gloss_text and gloss_text not in targets:
                targets.append(gloss_text)
        if targets:
            outgoing[d] = targets

    return {"outgoing": outgoing, "incoming": reverse_map(outgoing),
            "candidates": [d for d in paths if _is_candidate("/" + d)],
            "has_objective": sorted(with_objective),
            "dirs_with_index": sorted(set(directory)),
            "dataview_covered": dataview_covered(blocks, mtimes, _all_mtimes())}


def around(item_name: str) -> tuple[list[str], list[str]]:
    """Cửa tra một bước: trả về (được trỏ tới bởi, trỏ tới).

    Tra quan hệ tất định — chỉ đọc lại wikilink người viết đã đặt, không suy
    diễn mức liên quan. Một bước, không đệ quy.
    """
    b = summary()
    index = index_names(list(b["outgoing"].keys()) + [
        d for ds in b["outgoing"].values() for d in ds] + b["candidates"])
    target = gloss(item_name, index)
    if target is None:
        return [], []
    return b["incoming"].get(target, []), b["outgoing"].get(target, [])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--around", metavar="TÊN FILE",
                    help="in liên kết hai chiều quanh một file")
    args = ap.parse_args()

    if args.around:
        incoming, outgoing = around(args.around)
        if not incoming and not outgoing:
            print(f"không thấy file «{args.around}» trong vault, hoặc file không có liên kết nào")
            return
        print(f"— được trỏ tới bởi ({len(incoming)}):")
        for d in incoming:
            print(f"    {d}")
        print(f"— trỏ tới ({len(outgoing)}):")
        for d in outgoing:
            print(f"    {d}")
        return

    b = summary()
    print(f"file nguồn liên kết: {len(b['outgoing'])} file có liên kết đi ra")
    print(f"ứng viên xét mồ côi: {len(b['candidates'])} file (C)")
    print(f"thư mục có mục lục Dataview: {len(b['dirs_with_index'])}")
    orphans = filter_orphans(b["candidates"], b["incoming"], b["dirs_with_index"],
                             b["dataview_covered"])
    isolated = filter_isolated(b["candidates"], b["outgoing"], b["incoming"],
                               set(b["has_objective"]), b["dataview_covered"])
    print(f"mồ côi: {len(orphans)} · cô lập hai chiều: {len(isolated)}")


if __name__ == "__main__":
    main()
