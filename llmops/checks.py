"""Bộ chấm — 3 phép kiểm máy đầu tiên, chạy trên sự kiện thật của phiên.

Ba phép kiểm của Đợt 1 (trục = hợp đồng agent 7 mục, bản v0):
  1. bảo mật        — phiên có chạm `98 Ignore/` hay `credentials.json` không
  2. format         — file (C) đã sửa có sạch lint máy không (lint_van_ban)
  3. tra trước viết — sửa artifact EA mà không thấy tra artifact D / entity-names

Phần lõi là hàm thuần (kiểm được bằng bộ đề trong evals/deterministic);
phần chạy lint là lớp mỏng gọi subprocess, có cache theo file.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from llmops.config import (
    EXEMPT_SEGMENTS,
    LINTER,
    READ_TOOLS,
    SENSITIVE_MARKERS,
    TRA_SOURCES,
    WRITE_TOOLS,
)


def _marker_hits(event: dict) -> list[str]:
    """Marker nào bị CHẠM THẬT trong sự kiện — bỏ hai ca hợp lệ phổ biến:
    (a) marker xuất hiện trong mệnh đề loại trừ (grep -v / --exclude);
    (b) lệnh cp/mv CHUYỂN file vào `98 Ignore/` (thùng rác mềm dùng đúng cách).
    """
    low = (event.get("text") or "").lower()
    hits = []
    for marker in SENSITIVE_MARKERS:
        idx = low.find(marker)
        while idx != -1:
            window = low[max(0, idx - 60):idx]
            if not ("grep -v" in window or "--exclude" in window or "-not -path" in window):
                hits.append(marker)
                break
            idx = low.find(marker, idx + 1)
    if hits and event.get("tool") == "Bash":
        words = low.strip().split()
        if words and words[0] in {"cp", "mv"}:
            hits = [h for h in hits if h != "98 ignore"]
    return hits


def check_bao_mat(events: list[dict]) -> list[dict]:
    """Sự kiện nào chạm vùng cấm → một vi phạm (để người xem lại, vì
    Giám đốc chỉ định trực tiếp là ngoại lệ hợp lệ)."""
    violations = []
    for event in events:
        hits = _marker_hits(event)
        if hits:
            violations.append({
                "loai": "bảo mật",
                "chi_tiet": f"{event['tool']} chạm «{hits[0]}»",
                "duong_dan": (event.get("text") or "")[:160],
            })
    return violations


def lintable(file_path: str) -> bool:
    """File có thuộc diện lint theo luật viết nội dung không."""
    if not file_path.endswith(".md"):
        return False
    if "/QN OS/" not in file_path:
        return False
    if not Path(file_path).name.startswith("(C)"):
        return False
    return all(seg not in file_path for seg in EXEMPT_SEGMENTS)


def written_files(events: list[dict]) -> list[str]:
    seen: list[str] = []
    for event in events:
        fp = event.get("file_path")
        if fp and event.get("tool") in WRITE_TOOLS and fp not in seen:
            seen.append(fp)
    return seen


def check_tra_truoc_viet(events: list[dict]) -> list[dict]:
    """Trước lần ghi đầu tiên vào artifact EA phải có sự kiện tra nguồn
    (artifact D hoặc entity-names) trong cùng phiên."""
    tra_ok = False
    for event in events:
        text = (event.get("text") or "").lower()
        if event.get("tool") in READ_TOOLS and any(src in text for src in TRA_SOURCES):
            tra_ok = True
        fp = event.get("file_path") or ""
        if (
            event.get("tool") in WRITE_TOOLS
            and "/07 EA Artifacts/" in fp
            and Path(fp).name.startswith("(C)")
            and "/ADR/" not in fp
        ):
            if not tra_ok:
                return [{
                    "loai": "tra trước khi viết",
                    "chi_tiet": "sửa artifact EA mà trước đó trong phiên không thấy tra artifact D / entity-names",
                    "duong_dan": fp,
                }]
            return []
    return []


def run_lint(file_path: str, cache: dict[str, dict]) -> dict | None:
    """Chạy lint_van_ban trên file còn tồn tại; cache theo đường dẫn."""
    if file_path in cache:
        return cache[file_path]
    if not Path(file_path).exists():
        cache[file_path] = None
        return None
    proc = subprocess.run(
        [sys.executable, str(LINTER), file_path],
        capture_output=True, text=True, timeout=60,
    )
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    result = {"rc": proc.returncode, "tom_tat": lines[:4]}
    cache[file_path] = result
    return result


def check_format(events: list[dict], cache: dict[str, dict]) -> list[dict]:
    violations = []
    for fp in written_files(events):
        if not lintable(fp):
            continue
        result = run_lint(fp, cache)
        if result and result["rc"] != 0:
            violations.append({
                "loai": "format",
                "chi_tiet": " / ".join(result["tom_tat"][1:3]) or "lint fail",
                "duong_dan": fp,
            })
    return violations


def annotate(record: dict, lint_cache: dict[str, dict]) -> None:
    """Gắn kết quả chấm vào bản ghi phiên (sửa tại chỗ bản ghi vừa đúc)."""
    events = record["su_kien"]
    record["file_da_ghi"] = written_files(events)
    record["vi_pham"] = (
        check_bao_mat(events)
        + check_format(events, lint_cache)
        + check_tra_truoc_viet(events)
    )
