#!/usr/bin/env python3
"""Nút prepare-period: kéo GSheet Sản xuất (hoặc nhận bản xlsx có sẵn), chốt kỳ rà soát, ghi period.json.

  prepare_period.py [--config config.yaml] [--month YYYY-MM] [--xlsx file.xlsx] [--today YYYY-MM-DD] --run <run_id>

Kỳ mặc định = tháng mới nhất ở cột Tháng của sheet nhiệm vụ trọng tâm (cùng luật detect của pipeline).
Ngày tham chiếu (tính quá hạn) = ngày kéo dữ liệu. In đường dẫn period.json ra stdout.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402


def prev_month(month: str) -> str:
    y, m = (int(x) for x in month.split("-"))
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def pull_source_c(cfg: dict) -> Path:
    sys.path.insert(0, tr.expand(cfg["pipeline_scripts"]))
    import serve_dashboard_v2 as sd  # noqa: WPS433

    ok, msg, _raw = sd.pull_source(tr.spreadsheet_id(cfg), "C")
    if not ok:
        raise RuntimeError(f"kéo GSheet Sản xuất lỗi: {msg}")
    return sd.CACHE_DIR / "source_C.xlsx"


def detect_month(xlsx: Path, cfg: dict) -> str:
    from openpyxl import load_workbook

    sys.path.insert(0, tr.expand(cfg["pipeline_scripts"]))
    import serve_dashboard_v2 as sd  # noqa: WPS433

    m = sd.detect_latest_month_from_c(load_workbook(xlsx, data_only=True))
    if not m:
        raise RuntimeError("không detect được tháng ở cột Tháng của sheet nhiệm vụ trọng tâm")
    return m


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(tr.DEFAULT_CONFIG))
    ap.add_argument("--month")
    ap.add_argument("--xlsx", help="dùng file xlsx có sẵn thay vì kéo GSheet (chạy lại, kiểm thử)")
    ap.add_argument("--today", help="ngày tham chiếu YYYY-MM-DD; mặc định hôm nay")
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    cfg = tr.load_config(args.config)
    try:
        xlsx = Path(args.xlsx) if args.xlsx else pull_source_c(cfg)
        month = args.month or detect_month(xlsx, cfg)
    except Exception as exc:  # noqa: BLE001
        print(f"prepare_period: {exc}", file=sys.stderr)
        tr.log_step(args.run, "prepare-period", "fail", str(exc)[:200])
        return 1
    today = date.fromisoformat(args.today) if args.today else date.today()
    work = Path(tr.expand(cfg["work_dir"])) / month
    period = {"month": month, "prev_month": prev_month(month), "today": today.isoformat(),
              "xlsx": str(xlsx.resolve()), "pulled": not args.xlsx, "work_dir": str(work),
              "config": str(Path(args.config).resolve()),
              "generated_at": datetime.now().astimezone().isoformat(timespec="seconds")}
    tr.write_json(work / "period.json", period)
    print(work / "period.json")
    tr.log_step(args.run, "prepare-period", "ok", f"month={month} pulled={not args.xlsx}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
