#!/usr/bin/env python3
"""Nút check-blockers (bước 3, phần sheet): vướng mắc có gì không.

  check_blockers.py --period <period.json> --run <run_id>

Đọc dòng kỳ này theo tên cột và step2.json (dòng xanh giả, Done mâu thuẫn). Ghi step3_raw.json:
  - vướng mắc đang mở: từng câu trong cột Khó khăn (tách câu và khóa theo issue_extractor của vault, cùng luật object Issue);
  - vướng mắc kéo dài: đo theo DÒNG VIỆC (dòng có Khó khăn ở cả kỳ trước và kỳ này), vì phòng viết lại câu mỗi tháng;
  - thiếu lối ra: câu khó khăn trên dòng không có Giải pháp và không có Đề xuất BGĐ;
  - vướng mắc ẩn: dòng bỏ trống Khó khăn nhưng bị bước 2 gắn cờ, hoặc báo At Risk/Blocked, hoặc kết quả có dấu hiệu chờ;
  - cần BGĐ: dòng có Đề xuất BGĐ.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402

KEYS = ("ref", "link", "don_vi", "ten_sp", "viec", "trang_thai")
NO_PROPOSAL = {"không", "khong", "không có", "khong co"}


def has_proposal(text: str) -> bool:
    """Ô Đề xuất BGĐ ghi "Không" là không có đề xuất (contract cấm ghi vậy, nhưng phòng vẫn ghi)."""
    return bool(text) and text.lower().strip(" .") not in NO_PROPOSAL


def blocker_checks(rows_by_kind: dict[str, list[dict]], month: str, prev: str, flagged: set[str],
                   hint: str, split, issue_key) -> dict:
    hint_re = re.compile(hint, re.I)
    first, seen = {}, {}
    for rows in rows_by_kind.values():
        for r in rows:
            if not r["month"] or r["month"] > month:  # chạy lại kỳ cũ: bỏ các tháng sau kỳ rà soát
                continue
            for s in split(r["kho_khan"]):
                k = issue_key(r["don_vi"], s)
                first[k] = min(first.get(k, r["month"]), r["month"])
                seen.setdefault(k, set()).add(r["month"])
    issues: dict = {}
    out = {"issues": [], "persistent_rows": [], "hidden": [], "need_bgd": [], "units": [], "units_declared": []}
    units = set()
    for rows in rows_by_kind.values():
        before = {r["key"]: r for r in tr.of_month(rows, prev)}
        for r in tr.of_month(rows, month):
            units.add(r["don_vi"])
            base = {k: r[k] for k in KEYS}
            sents = split(r["kho_khan"])
            no_way = not r["giai_phap"] and not has_proposal(r["de_xuat"])
            for s in sents:
                k = issue_key(r["don_vi"], s)
                it = issues.setdefault(k, {"issue": tr.flat(s, 200), "don_vi": r["don_vi"], "first_month": first[k],
                                           "months": len(seen[k]), "rows": [], "links": [], "no_way_out": True})
                it["rows"].append(r["ref"])
                it["links"].append(r["link"])
                it["no_way_out"] = it["no_way_out"] and no_way
            p = before.get(r["key"])
            if sents and p is not None and split(p["kho_khan"]):
                out["persistent_rows"].append({**base, "kho_khan_prev": tr.flat(p["kho_khan"], 200),
                                               "kho_khan": tr.flat(r["kho_khan"], 200)})
            if has_proposal(r["de_xuat"]):
                out["need_bgd"].append({**base, "de_xuat": r["de_xuat"]})
            if not sents:
                why = [w for w, c in (("bước 2 gắn xanh giả hoặc Done mâu thuẫn", r["ref"] in flagged),
                                      (f"trạng thái {r['trang_thai']}", r["risk"]),
                                      ("kết quả có dấu hiệu chờ", bool(hint_re.search(r["result"])))) if c]
                if why:
                    out["hidden"].append({**base, "reasons": why, "result": tr.flat(r["result"], 200)})
    out["issues"] = sorted(issues.values(), key=lambda x: (x["first_month"], x["don_vi"]))
    out["units"] = sorted(units)
    out["units_declared"] = sorted({x["don_vi"] for x in out["issues"]})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    cfg = tr.load_config(period["config"])
    work = Path(period["work_dir"])
    try:
        sys.path.insert(0, tr.expand(cfg["issue_extractor_dir"]))
        import issue_extractor as ie  # noqa: WPS433

        step2 = tr.read_json(work / "step2.json")
        flagged = {x["ref"] for x in step2["false_green"]} | {x["ref"] for x in step2["done_conflict"]}
        out = blocker_checks(tr.load_views(cfg, period["xlsx"]), period["month"], period["prev_month"], flagged,
                             cfg["blocker_hint"], ie.split_sentences, lambda u, s: ie.issue_id(u, ie.normalize(s)))
    except Exception as exc:  # noqa: BLE001
        print(f"check_blockers: {exc}", file=sys.stderr)
        tr.log_step(args.run, "check-blockers", "fail", str(exc)[:200])
        return 1
    tr.write_json(work / "step3_raw.json", out)
    note = (f"vuong_mac={len(out['issues'])} keo_dai_dong={len(out['persistent_rows'])} "
            f"an={len(out['hidden'])} can_bgd={len(out['need_bgd'])}")
    print(note)
    tr.log_step(args.run, "check-blockers", "ok", note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
