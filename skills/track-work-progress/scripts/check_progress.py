#!/usr/bin/env python3
"""Nút check-progress (bước 2, phần máy): tiến độ có đảm bảo không.

  check_progress.py --period <period.json> --run <run_id>

Ghi step2_raw.json: dòng quá hạn chưa Done, dòng đứng yên (cùng phase và cùng % với kỳ trước),
và các cặp "kế hoạch kỳ trước so với kết quả kỳ này" để nút grade-plan-vs-result chấm.
Đứng yên chưa phải kết luận: % là tiến độ của phase hiện tại, việc có thể tiến trong cùng phase;
conclude_progress.py chỉ giữ cờ đứng yên khi nhãn chấm khác "dat".
"""
from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402

LABEL_KEYS = ("ref", "link", "don_vi", "ten_sp", "viec", "trang_thai", "phase", "tien_do", "on_track", "done")


def _label(r: dict) -> dict:
    return {k: r[k] for k in LABEL_KEYS}


def progress_checks(rows_by_kind: dict[str, list[dict]], month: str, prev: str, today: str) -> dict:
    out: dict = {"overdue": [], "stalled": [], "pairs": [], "status_counts": collections.Counter(), "coverage": {}}
    for kind, rows in rows_by_kind.items():
        cur = tr.of_month(rows, month)
        before = {r["key"]: r for r in tr.of_month(rows, prev)}
        out["coverage"][kind] = {"rows": len(cur), "matched_prev": sum(1 for r in cur if r["key"] in before)}
        for r in cur:
            out["status_counts"][f"{kind} {r['trang_thai'] or '(trống)'}"] += 1
            if r["deadline"] and r["deadline"] < today and not r["done"]:
                out["overdue"].append({**_label(r), "deadline": r["deadline"]})
            p = before.get(r["key"])
            if p is None:
                continue
            if (not r["done"] and p["phase_key"] == r["phase_key"] and r["tien_do"] is not None
                    and p["tien_do"] == r["tien_do"]):  # ô % trống hai kỳ: không đủ căn cứ nói đứng yên
                out["stalled"].append({**_label(r), "phase_prev": p["phase"], "tien_do_prev": p["tien_do"]})
            if p["plan"]:
                out["pairs"].append({**_label(r), "plan_prev": p["plan"], "result": r["result"]})
    out["status_counts"] = dict(out["status_counts"])
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    cfg = tr.load_config(period["config"])
    try:
        out = progress_checks(tr.load_views(cfg, period["xlsx"]), period["month"], period["prev_month"], period["today"])
    except Exception as exc:  # noqa: BLE001
        print(f"check_progress: {exc}", file=sys.stderr)
        tr.log_step(args.run, "check-progress", "fail", str(exc)[:200])
        return 1
    tr.write_json(Path(period["work_dir"]) / "step2_raw.json", out)
    note = f"qua_han={len(out['overdue'])} dung_yen={len(out['stalled'])} cap_cham={len(out['pairs'])}"
    print(note)
    tr.log_step(args.run, "check-progress", "ok", note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
