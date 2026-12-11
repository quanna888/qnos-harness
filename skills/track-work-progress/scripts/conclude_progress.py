#!/usr/bin/env python3
"""Nút conclude-progress (bước 2, kết luận): ghép phép kiểm máy với nhãn chấm kế hoạch-kết quả.

  conclude_progress.py --period <period.json> --run <run_id>

Đọc step2_raw.json và grades.json ({ref: {"label": dat|mot_phan|khong_dat|khong_so_duoc, "reason": "..."}},
do nút grade-plan-vs-result ghi; nhãn là take của máy chấm). Thiếu nhãn cho một cặp nào thì DỪNG.
Luật:
  - đứng yên thật = đứng yên và (không có cặp chấm, hoặc nhãn khác dat);
  - xanh giả = On Track và (quá hạn, hoặc nhãn khong_dat, hoặc đứng yên thật kèm nhãn mot_phan);
  - Done mâu thuẫn = Done và nhãn khong_dat;
  - khong_so_duoc = lỗi dữ liệu, trả về bước 1 (không tính vào tiến độ).
"""
from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402

LABELS = ("dat", "mot_phan", "khong_dat", "khong_so_duoc")


def validate_grades(raw: dict, grades: dict) -> list[str]:
    errs = []
    for p in raw["pairs"]:
        g = grades.get(p["ref"])
        if not g:
            errs.append(f"thiếu nhãn cho {p['ref']}")
        elif g.get("label") not in LABELS:
            errs.append(f"nhãn lạ {g.get('label')!r} ở {p['ref']}")
    return errs


def conclude(raw: dict, grades: dict) -> dict:
    lab = {ref: g["label"] for ref, g in grades.items()}
    why = {ref: g.get("reason", "") for ref, g in grades.items()}
    rows = {}
    for group in ("pairs", "overdue", "stalled"):
        for x in raw[group]:
            rows.setdefault(x["ref"], x)
    overdue = {x["ref"] for x in raw["overdue"]}
    stalled = {x["ref"] for x in raw["stalled"] if lab.get(x["ref"], "chua_cham") != "dat"}
    out = {"stalled_real": sorted(stalled), "stalled_dropped": sorted({x["ref"] for x in raw["stalled"]} - stalled),
           "false_green": [], "done_conflict": [], "back_to_step1": [], "label_counts": dict(collections.Counter(lab[p["ref"]] for p in raw["pairs"] if p["ref"] in lab)),
           "graded": [{**rows[r], "label": lab[r], "reason": why[r]} for r in lab if r in rows]}
    for ref, x in rows.items():
        label = lab.get(ref)
        if x["on_track"]:
            reasons = [w for w, c in (("quá hạn", ref in overdue), ("không đạt kế hoạch kỳ trước", label == "khong_dat"),
                                      ("đứng yên, đạt một phần", ref in stalled and label == "mot_phan")) if c]
            if reasons:
                out["false_green"].append({**x, "reasons": reasons, "reason_grade": why.get(ref, "")})
        if x["done"] and label == "khong_dat":
            out["done_conflict"].append({**x, "reason_grade": why.get(ref, "")})
        if label == "khong_so_duoc":
            out["back_to_step1"].append({**x, "reason_grade": why.get(ref, "")})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    work = Path(period["work_dir"])
    raw, grades = tr.read_json(work / "step2_raw.json"), tr.read_json(work / "grades.json")
    errs = validate_grades(raw, grades)
    if errs:
        print("conclude_progress: " + "; ".join(errs), file=sys.stderr)
        tr.log_step(args.run, "conclude-progress", "fail", "; ".join(errs)[:200])
        return 1
    out = conclude(raw, grades)
    tr.write_json(work / "step2.json", out)
    note = f"xanh_gia={len(out['false_green'])} done_mau_thuan={len(out['done_conflict'])} tra_ve_buoc_1={len(out['back_to_step1'])}"
    print(note)
    tr.log_step(args.run, "conclude-progress", "ok", note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
