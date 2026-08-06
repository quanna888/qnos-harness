"""Thân kiểm dùng chung của các hook — chỉ GỌI gate có sẵn, không tự viết logic kiểm.

Hook là người gọi, gate là thân kiểm (lint_document của vault + gates/lint_ea_artifact của repo).
Dùng bởi lint_on_write (khám từng file lúc ghi) và check_session_end (khám lại lúc Stop).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gates import lint_ea_artifact
from llmops.config import EA_D_PATH, EA_DIR_SEGMENT, LINTER


def is_wayfinder(fp: str) -> bool:
    """File wayfinder (map / ticket) có frontmatter `wayfinder:` — khuôn riêng
    (status open/closed, ngày, ghi vết quyết định là ĐẶC THÙ), nằm ngoài chuẩn văn bản (C)."""
    try:
        with open(fp, encoding="utf-8") as fh:
            if fh.readline().strip() != "---":
                return False
            for _ in range(30):
                line = fh.readline()
                if not line or line.strip() == "---":
                    return False
                if line.startswith("wayfinder:"):
                    return True
    except OSError:
        pass
    return False


def lint_errors(fp: str, *, ea: bool = True) -> list[str]:
    """Chạy lint_document (+ lint_ea_artifact nếu là file EA và ea=True); trả danh sách dòng lỗi."""
    errors: list[str] = []

    try:
        proc = subprocess.run([sys.executable, str(LINTER), fp],
                              capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
            errors += ["  " + ln.strip() for ln in lines[1:]]  # bỏ dòng tiêu đề "✗ <file>"
    except (OSError, subprocess.SubprocessError):
        pass

    if ea and EA_DIR_SEGMENT in fp and Path(fp).name != EA_D_PATH.name:
        try:
            for f in lint_ea_artifact.lint_file(fp):
                errors.append(f"  [{f['loai']}] {f['chi_tiet']}")
        except (OSError, ValueError):
            pass

    return errors
