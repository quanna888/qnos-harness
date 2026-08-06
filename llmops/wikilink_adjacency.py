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


def has_objective(text: str) -> bool:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    return bool(m and re.search(r"^objective:\s*\S", m.group(1), re.MULTILINE))


def filter_orphans(candidates: list[str], incoming: dict[str, list[str]],
               dirs_with_index: list[str]) -> list[str]:
    """Ứng viên không có liên kết đi vào và không nằm TRỰC TIẾP trong thư mục có mục lục.

    Miễn trừ chỉ áp cho tầng trực tiếp, không áp cho cả cây thư mục con: truy vấn
    Dataview thường kèm mệnh đề WHERE lọc hẹp (Projects Index chỉ chọn file
    README), nên coi «FROM một thư mục» là «mọi file trong cây đã được liệt kê»
    sẽ che mất mồ côi thật ở các thư mục con.
    """
    dirs_set = {tm for tm in dirs_with_index if tm}
    return [d for d in candidates
            if not incoming.get(d) and d.rsplit("/", 1)[0] not in dirs_set]


def filter_isolated(candidates: list[str], outgoing: dict[str, list[str]],
               incoming: dict[str, list[str]], with_objective: set[str]) -> list[str]:
    """Ứng viên khai objective mà rỗng cả liên kết đi ra lẫn đi vào."""
    return [d for d in candidates
            if d in with_objective and not outgoing.get(d) and not incoming.get(d)]


# ------------------------------------------------------------- máy quét vault

def _relative(p: Path) -> str:
    return str(p.relative_to(VAULT_QN_OS.parent))


def _is_source(fpath: str) -> bool:
    return not any(seg in fpath for seg in SOURCE_EXCLUDES)


def _is_candidate(fpath: str) -> bool:
    return fpath.rsplit("/", 1)[-1].startswith("(C)") \
        and not any(seg in fpath for seg in CANDIDATE_EXCLUDES)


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

    for d in paths:
        try:
            text = (VAULT_QN_OS.parent / d).read_text(encoding="utf-8")
        except OSError:
            continue
        directory += tim_dataview_folder(text)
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
            "dirs_with_index": sorted(set(directory))}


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
    orphans = filter_orphans(b["candidates"], b["incoming"], b["dirs_with_index"])
    isolated = filter_isolated(b["candidates"], b["outgoing"], b["incoming"], b["has_objective"])
    print(f"mồ côi: {len(orphans)} · cô lập hai chiều: {len(isolated)}")


if __name__ == "__main__":
    main()
