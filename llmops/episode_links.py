"""Nối các đoạn Episode nằm ở nhiều phiên thành một Episode.

Máy gom `llmops/episodes.py` cắt mỗi phiên thành các ĐOẠN (một đoạn là phần của một việc
nằm trong một phiên). Một việc có thể đi qua nhiều phiên; file này nối các đoạn đó lại.

Quan hệ giữa hai phiên lấy từ hai nguồn, đều là dấu chắc chắn:
  - bản ghi phiên của app Claude desktop (`claude-code-sessions/*/*/local_*.json`):
    `spawnedFrom` ghi phiên mẹ của phiên được tạo bằng lệnh mở phiên, `handOff` = true
    khi việc đang làm được chuyển nguyên sang phiên con; `forkedFromSessionId` ghi phiên
    mẹ của phiên rẽ nhánh. Định dạng này là nội bộ của app, có thể đổi theo phiên bản;
  - transcript của phiên rẽ nhánh: bản ghi chép từ phiên mẹ giữ nguyên `sessionId` cũ.

Luật nối:
  - chuyển việc (`handoff`): đoạn đầu của phiên con gộp vào Episode chứa lệnh chuyển việc
    cùng tên; không tìm thấy lệnh thì gộp vào Episode đang mở ở phiên mẹ lúc phiên con bắt đầu;
  - mở phiên theo yêu cầu người dùng (lệnh mở phiên với `initiation` là `offer` hoặc
    `user_asked`): đoạn đầu của phiên con gộp vào Episode chứa lượt giao việc đó;
  - mở phiên do Claude tự đề xuất, và rẽ nhánh thường: KHÔNG gộp, vì đó là việc riêng;
    Episode của phiên con ghi `spawned_by` trỏ về Episode của phiên mẹ.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

APP_SESSIONS_DIR = Path.home() / "Library" / "Application Support" / "Claude" / "claude-code-sessions"
MERGE_INITIATIONS = ("offer", "user_asked")
FORK_SUFFIX = " (fork)"                   # app gắn đuôi này vào tên việc của phiên con dạng rẽ nhánh


def _same_title(a: str, b: str) -> bool:
    return bool(a) and a.removesuffix(FORK_SUFFIX).strip() == b.removesuffix(FORK_SUFFIX).strip()


def _parent_kind(rec: dict) -> tuple[str, str, str]:
    spawned = rec.get("spawnedFrom") or {}
    if spawned.get("sessionId"):
        return spawned["sessionId"], "handoff" if spawned.get("handOff") else "spawn", spawned.get("title", "")
    if rec.get("forkedFromSessionId"):
        return rec["forkedFromSessionId"], "fork", ""
    return "", "", ""


def app_links(root: Path = APP_SESSIONS_DIR) -> dict[str, dict]:
    """Đọc bản ghi phiên của app, trả {mã phiên CLI con: {parent, kind, title}}."""
    records = []
    for path in sorted(Path(root).glob("*/*/local_*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict) and rec.get("sessionId") and rec.get("cliSessionId"):
            records.append(rec)
    cli_of = {r["sessionId"]: r["cliSessionId"] for r in records}
    links = {}
    for rec in records:
        parent_local, kind, title = _parent_kind(rec)
        if parent_local in cli_of:
            links[rec["cliSessionId"]] = {"parent": cli_of[parent_local], "kind": kind, "title": title}
    return links


def fork_parent(lines, stem: str) -> str:
    """Mã phiên mẹ của một phiên rẽ nhánh: `sessionId` lạ phổ biến nhất trong các bản ghi
    có `uuid`. Phiên không rẽ nhánh trả chuỗi rỗng."""
    foreign = Counter()
    for line in lines:
        try:
            obj = json.loads(line)
        except (TypeError, ValueError):
            continue
        if isinstance(obj, dict) and obj.get("uuid") and obj.get("sessionId") not in (None, stem):
            foreign[obj["sessionId"]] += 1
    return foreign.most_common(1)[0][0] if foreign else ""


def _target(parent_segs: list[dict], child: dict, link: dict) -> tuple[dict, bool]:
    """Đoạn của phiên mẹ mà phiên con nối vào, và có gộp hay không."""
    if link["kind"] in ("spawn", "handoff") and link["title"]:
        for seg in parent_segs:
            for turn in seg["turns"]:
                for spawn in turn.get("spawns", []):
                    if _same_title(spawn.get("title", ""), link["title"]):
                        return seg, link["kind"] == "handoff" or spawn.get("initiation") in MERGE_INITIATIONS
    started = [s for s in parent_segs if s["started"] <= child["started"]]
    return (started or parent_segs)[-1], link["kind"] == "handoff"


def _merge(group: list[dict], spawned_by: str, kind: str) -> dict:
    segs = sorted(group, key=lambda s: s["started"])
    first = segs[0]
    return {"id": first["id"], "sessions": list(dict.fromkeys(s["session"] for s in segs)),
            "scope": first["scope"], "title": first["title"], "started": first["started"],
            "ended": max(s["ended"] for s in segs), "n_turns": sum(s["n_turns"] for s in segs),
            "files": sorted({f for s in segs for f in s["files"]}),
            "skills": sorted({k for s in segs for k in s.get("skills", [])}),
            "commits": sum(s["commits"] for s in segs),
            "n_hook_blocks": sum(s["n_hook_blocks"] for s in segs),
            "n_corrections": sum(s["n_corrections"] for s in segs),
            "spawned_by": spawned_by, "link": kind,
            "candidates": [{**c, "segment": s["id"]} for s in segs for c in s["candidates"]],
            "segments": segs}


def link(segments: list[dict], links: dict[str, dict]) -> list[dict]:
    """Nối đoạn thành Episode. Hàm thuần — bộ đề kiểm trực tiếp."""
    by_session: dict[str, list[dict]] = {}
    for seg in segments:
        by_session.setdefault(seg["session"], []).append(seg)
    root = {s["id"]: s["id"] for s in segments}

    def find(seg_id: str) -> str:
        while root[seg_id] != seg_id:
            seg_id = root[seg_id]
        return seg_id

    merged: list[tuple[str, str]] = []           # (đoạn đích, loại quan hệ)
    sourced: list[tuple[str, str, str]] = []     # (đoạn con, đoạn mẹ, loại quan hệ)
    for child_session, lk in links.items():
        if child_session not in by_session or lk["parent"] not in by_session:
            continue
        child = min(by_session[child_session], key=lambda s: s["started"])
        parent = sorted(by_session[lk["parent"]], key=lambda s: s["started"])
        target, merge = _target(parent, child, lk)
        if merge:
            root[child["id"]] = find(target["id"])
            merged.append((target["id"], lk["kind"]))
        else:
            sourced.append((child["id"], target["id"], lk["kind"]))
    # Ghi nguồn sau khi đã gộp xong, để kết quả không phụ thuộc thứ tự duyệt và `spawned_by`
    # luôn trỏ vào mã của một Episode có trong đầu ra. Nguồn ngoài thắng gộp bên trong.
    meta: dict[str, tuple[str, str]] = {}
    for child_id, parent_id, kind in sourced:
        meta[find(child_id)] = (find(parent_id), kind)
    for target_id, kind in merged:
        meta.setdefault(find(target_id), ("", kind))
    groups: dict[str, list[dict]] = {}
    for seg in segments:
        groups.setdefault(find(seg["id"]), []).append(seg)
    return [_merge(g, *meta.get(r, ("", ""))) for r, g in groups.items()]
