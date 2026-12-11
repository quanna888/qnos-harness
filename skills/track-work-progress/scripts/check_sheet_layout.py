#!/usr/bin/env python3
"""Nút check-sheet-layout: cổng đầu của bước 1. Kiểm khuôn hai sheet nhiệm vụ bằng sheet_columns của pipeline.

  check_sheet_layout.py --period <period.json> --run <run_id>

Ghi layout.json cạnh period.json. Exit 2 khi có lỗi chặn (cột bắt buộc không tìm thấy, thiếu sheet):
quy trình DỪNG, không nút nào sau được đọc số. Cột lạ (phòng chèn thêm) chỉ là cảnh báo.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    cfg = tr.load_config(period["config"])
    _cv, sc = tr.import_pipeline(cfg)
    from openpyxl import load_workbook

    problems = sc.check_layout(load_workbook(period["xlsx"], data_only=True))
    blocking = [p for p in problems if p["blocking"]]
    out = {"pass": not blocking, "blocking": blocking, "warnings": [p for p in problems if not p["blocking"]]}
    tr.write_json(Path(period["work_dir"]) / "layout.json", out)
    odd = ", ".join(f"[{w['sheet']}] {w['cell']} '{w['text']}'" for w in out["warnings"])
    if blocking:
        print("DỪNG, khuôn sheet lệch: " + sc.describe(blocking) + (f". Ô tiêu đề lạ: {odd}" if odd else ""))
    else:
        print(f"khuôn sheet đạt" + (f"; cảnh báo cột lạ: {odd}" if odd else ""))
    tr.log_step(args.run, "check-sheet-layout", "fail" if blocking else "ok",
                sc.describe(blocking)[:200] if blocking else None)
    return 2 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
