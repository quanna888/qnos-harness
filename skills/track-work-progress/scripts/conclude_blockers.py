#!/usr/bin/env python3
"""Nút conclude-blockers (bước 3, kết luận): ghép vướng mắc trên sheet với bản đối chiếu Signal Brief.

  conclude_blockers.py --period <period.json> --run <run_id>

Đọc step3_raw.json và signal_map.json ({"items": [{"unit", "issue", "on_sheet": bool, "refs": [...]}]},
do nút map-track-signals ghi; đối chiếu là take của máy chấm). Ghi step3.json, thêm:
  - phòng im lặng: không khai Khó khăn nào mà có vướng mắc ẩn hoặc có mục Signal Brief chưa lên sheet;
  - phòng khai thiếu: có khai nhưng Signal Brief còn mục chưa lên sheet.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402


def validate_signal_map(raw: dict, smap: dict) -> list[str]:
    errs = []
    for i, m in enumerate(smap.get("items", [])):
        if not {"unit", "issue", "on_sheet"} <= set(m):
            errs.append(f"mục {i} thiếu unit/issue/on_sheet")
        elif m["unit"] not in raw["units"]:
            errs.append(f"mục {i}: phòng {m['unit']!r} không có trong dòng kỳ này")
    return errs


def conclude(raw: dict, smap: dict) -> dict:
    items = smap.get("items", [])
    silent, partial = [], []
    for u in raw["units"]:
        hidden = [h["ref"] for h in raw["hidden"] if h["don_vi"] == u]
        sig = [m["issue"] for m in items if m["unit"] == u and not m["on_sheet"]]
        if u not in raw["units_declared"] and (hidden or sig):
            silent.append({"don_vi": u, "hidden": hidden, "signal_not_on_sheet": sig})
        elif u in raw["units_declared"] and sig:
            partial.append({"don_vi": u, "hidden": hidden, "signal_not_on_sheet": sig})
    return {**raw, "signal_confirmed": [m for m in items if m["on_sheet"]], "silent_units": silent,
            "partial_units": partial}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    work = Path(period["work_dir"])
    raw, smap = tr.read_json(work / "step3_raw.json"), tr.read_json(work / "signal_map.json")
    errs = validate_signal_map(raw, smap)
    if errs:
        print("conclude_blockers: " + "; ".join(errs), file=sys.stderr)
        tr.log_step(args.run, "conclude-blockers", "fail", "; ".join(errs)[:200])
        return 1
    out = conclude(raw, smap)
    tr.write_json(work / "step3.json", out)
    note = f"im_lang={len(out['silent_units'])} khai_thieu={len(out['partial_units'])}"
    print(note)
    tr.log_step(args.run, "conclude-blockers", "ok", note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
