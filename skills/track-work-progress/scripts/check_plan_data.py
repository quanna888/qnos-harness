#!/usr/bin/env python3
"""Nút check-plan-data (bước 1): dữ liệu khai báo công việc đã đúng và đủ chưa.

  check_plan_data.py --period <period.json> --run <run_id>

Ba phép kiểm, ghi step1.json:
  - hợp đồng nội dung: contract_validator.run_validation của pipeline (lỗi đỏ/vàng theo phòng);
  - cỡ hạt tên việc: granularity_validator của pipeline trên dòng trích theo tên cột;
  - dòng biến mất: dòng CHƯA Done ở kỳ trước mà kỳ này không còn, đếm theo phòng.
Chỉ cảnh báo, không loại dòng nào khỏi các bước sau (chế độ chỉ cảnh báo đã chốt cho validator).
"""
from __future__ import annotations

import argparse
import collections
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402

NVTT_HINTS = ("nv trong tam", "nv trọng tâm", "nhiệm vụ lớn")  # cùng gợi ý tên sheet với sheet_columns.SHEETS


def missing_rows(rows_by_kind: dict[str, list[dict]], month: str, prev: str) -> dict[str, list[dict]]:
    """{phòng: [dòng kỳ trước chưa Done, kỳ này không còn]} — ghép theo tên sản phẩm + công việc, trong cùng sheet."""
    out: dict[str, list[dict]] = collections.defaultdict(list)
    for rows in rows_by_kind.values():
        cur = {r["key"] for r in tr.of_month(rows, month)}
        for r in tr.of_month(rows, prev):
            if r["key"] not in cur and not r["done"]:
                out[r["don_vi"]].append({k: r[k] for k in ("ref", "link", "don_vi", "ten_sp", "viec", "trang_thai")})
    return dict(out)


def contract_summary(res: dict, cfg: dict) -> dict:
    by_unit: dict = collections.defaultdict(lambda: {"do": 0, "vang": 0})
    red = []
    for v in res.get("violations", []):
        unit = str(v.get("don_vi") or "?").strip()
        by_unit[unit]["do" if v.get("severity") == "do" else "vang"] += 1
        if v.get("severity") == "do":
            kind = "nvtt" if any(h in tr.norm_text(v.get("sheet")) for h in NVTT_HINTS) else "dept"
            ref = f"{kind}:{v.get('row')}"
            red.append({"ref": ref, "link": tr.row_link(cfg, ref), "don_vi": unit, "cot": v.get("cot"),
                        "rule": v.get("rule"), "ly_do": tr.flat(v.get("ly_do"), 160)})
    return {"n_do": res.get("n_do"), "n_vang": res.get("n_vang"), "by_unit": dict(by_unit), "red": red,
            "skipped": res.get("skipped_checks", [])}


def granularity_summary(cfg: dict, xlsx: str, month: str) -> dict:
    from openpyxl import load_workbook

    sys.path.insert(0, tr.expand(cfg["pipeline_scripts"]))
    import granularity_validator as gv  # noqa: WPS433
    import serve_dashboard_v2 as sd  # noqa: WPS433

    wb = load_workbook(xlsx, data_only=True)
    data = {"nvtt": sd.extract_nvtt(wb, month), "dept_tasks": sd.extract_dept_tasks(wb, month)}
    rep = gv.validate_rows(gv.build_rows(data), gv.load_history(month), gv.load_config(), month)
    red = [{"don_vi": r.unit, "viec": tr.flat(r.name, 120), "ly_do": [f.message for f in r.findings if f.severity == "do"]}
           for r in rep.rows if any(f.severity == "do" for f in r.findings)]
    return {"by_unit": rep.summary, "red": red}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    cfg = tr.load_config(period["config"])
    try:
        cv, _sc = tr.import_pipeline(cfg)
        res = cv.run_validation(month=period["month"], xlsx=Path(period["xlsx"]), save=False,
                                today=date.fromisoformat(period["today"]))
        views = tr.load_views(cfg, period["xlsx"])
        out = {"contract": contract_summary(res, cfg),
               "granularity": granularity_summary(cfg, period["xlsx"], period["month"]),
               "missing_rows": missing_rows(views, period["month"], period["prev_month"])}
    except Exception as exc:  # noqa: BLE001
        print(f"check_plan_data: {exc}", file=sys.stderr)
        tr.log_step(args.run, "check-plan-data", "fail", str(exc)[:200])
        return 1
    tr.write_json(Path(period["work_dir"]) / "step1.json", out)
    n_miss = sum(len(v) for v in out["missing_rows"].values())
    note = f"do={out['contract']['n_do']} vang={out['contract']['n_vang']} bien_mat={n_miss}"
    print(note)
    tr.log_step(args.run, "check-plan-data", "ok", note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
