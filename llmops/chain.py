"""Dữ liệu cho máy dò chuỗi toàn trình của một việc.

Khi một sản phẩm hỏng, máy dò đi qua tám mắt xích của đúng lượt đó (mục "Vòng tối ưu
theo việc trọn vẹn" của bản thiết kế sáu tầng). Nhật ký lượt `traces/turn-traces.jsonl`
đã ghi phần lớn các mắt xích; module này bù hai chỗ nhật ký không tự ghi:

  bộ luật có hiệu lực   luật luôn nạp không có dòng riêng trong nhật ký; tra ra từ lần
                        phát hành gần nhất trước lượt (sổ `traces/release-log.jsonl`)
                        và nội dung `rules/user` ở commit của lần đó
  lần chạy skill        sổ `traces/skill-runs.jsonl`, gom theo mã phiên, kèm các nút đã
                        đi qua và nhánh đã chọn (ví dụ loại văn bản ở nút load-type-package)
"""
from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from llmops.config import REPO_ROOT, TRACES_DIR

RELEASE_LOG = TRACES_DIR / "release-log.jsonl"
RULES_SRC = "rules/user"


def _when(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _has_paths(text: str) -> bool:
    return text.startswith("---\n") and "paths:" in text[4:].split("\n---", 1)[0]


def rules_in_effect(ts: str, releases: list[dict],
                    files_at: Callable[[str], dict[str, str] | None]) -> dict | None:
    """Bộ luật cấp người dùng có hiệu lực ở thời điểm `ts`: luật luôn nạp và luật nạp theo
    điều kiện, theo lần phát hành gần nhất trước `ts`. Trả None khi chưa có lần nào."""
    before = [r for r in releases if _when(r["at"]) <= _when(ts)]
    if not before:
        return None
    commit = max(before, key=lambda r: _when(r["at"]))["commit"]
    files = files_at(commit) or {}
    if not files:
        return None
    return {"commit": commit,
            "always": sorted(k for k, v in files.items() if not _has_paths(v)),
            "conditional": sorted(k for k, v in files.items() if _has_paths(v))}


def git_rule_files(commit: str) -> dict[str, str]:
    """Nội dung các file luật trong `rules/user` ở một commit của repo harness."""
    ls = subprocess.run(["git", "ls-tree", "-r", "--name-only", commit, RULES_SRC],
                        cwd=REPO_ROOT, capture_output=True, text=True)
    out = {}
    for path in ls.stdout.split():
        if path.endswith(".md"):
            show = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=REPO_ROOT,
                                  capture_output=True, text=True)
            out[path[len(RULES_SRC) + 1:]] = show.stdout
    return out


def runs_by_session(events: list[dict]) -> dict[str, list[dict]]:
    """Các lần chạy skill có mã phiên, gom theo phiên, mỗi lần kèm các nút đã đi qua."""
    runs: dict[str, dict] = {}
    owner: dict[str, str] = {}
    for e in events:
        rid = e.get("run_id")
        if e.get("event") == "start" and e.get("session"):
            owner[rid] = e["session"]
            runs[rid] = {"run_id": rid, "skill": e.get("skill"), "steps": []}
        elif e.get("event") == "step" and rid in runs:
            runs[rid]["steps"].append({"node": e.get("node"), "branch": e.get("branch")})
    out: dict[str, list[dict]] = {}
    for rid, run in runs.items():
        out.setdefault(owner[rid], []).append(run)
    return out


def load_releases(path: Path = RELEASE_LOG) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
