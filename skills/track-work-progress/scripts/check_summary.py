#!/usr/bin/env python3
"""Nút check-summary (bước 4, phần máy): kiểm bản tổng lược do nút write-summary viết, trước khi ghi vào vault.

  check_summary.py --period <period.json> --draft <draft.md> --run <run_id>

Đạt khi đủ cả năm điều: (1) dòng nội dung đầu tiên là "**Kết luận"; (2) có đủ các mục bắt buộc trong config;
(3) không quá summary.max_words từ; (4) mỗi gạch đầu dòng có ít nhất một link GSheet tới dòng việc, hoặc ghi
rõ cụm aggregate_marker (ý số đếm); (5) mọi link GSheet trỏ về một dòng có trong kết quả ba bước, và không còn
mã dòng tự chế dạng nvtt:244. Ghi summary_check.json; exit 1 khi trượt để nút write-summary viết lại.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402

LINK = re.compile(r"https://docs\.google\.com/spreadsheets/d/[\w-]+/edit#gid=(\d+)&range=A(\d+)")
RAW_REF = re.compile(r"\b(?:nvtt|dept):\d+\b")


def known_refs(*results) -> set[str]:
    found: set[str] = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "ref" and isinstance(v, str):
                    found.add(v)
                elif k == "rows" and isinstance(v, list):
                    found.update(i for i in v if isinstance(i, str) and ":" in i)
                walk(v)
        elif isinstance(x, list):
            for i in x:
                walk(i)
    for r in results:
        walk(r)
    return found


def check(draft: str, refs: set[str], cfg: dict) -> dict:
    s = cfg["summary"]
    gid_kind = {str(v): k for k, v in cfg["gsheet"]["gids"].items()}
    errors = []
    lines = [l for l in draft.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not lines or not lines[0].lstrip().startswith("**Kết luận"):
        errors.append("dòng nội dung đầu tiên phải là **Kết luận")
    for sec in s["required_sections"]:
        if sec not in draft:
            errors.append(f"thiếu mục '{sec}'")
    words = len(re.findall(r"\w+", LINK.sub("", re.sub(r"\]\([^)]*\)", "]", draft))))
    if words > s["max_words"]:
        errors.append(f"dài {words} từ, trần {s['max_words']}")
    for l in lines:
        if l.lstrip().startswith("- ") and not LINK.search(l) and s["aggregate_marker"] not in l:
            errors.append(f"ý không trỏ nguồn: {l.strip()[:70]}")
    for gid, row in LINK.findall(draft):
        kind = gid_kind.get(gid)
        if kind is None:
            errors.append(f"link tới tab lạ gid={gid}")
        elif f"{kind}:{row}" not in refs:
            errors.append(f"link tới dòng {kind}:{row} không có trong kết quả ba bước")
    if RAW_REF.search(draft):
        errors.append("còn mã dòng tự chế: " + ", ".join(sorted(set(RAW_REF.findall(draft)))[:5]))
    return {"pass": not errors, "words": words, "errors": errors}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--draft", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    cfg = tr.load_config(period["config"])
    work = Path(period["work_dir"])
    refs = known_refs(*(tr.read_json(work / f) for f in ("step1.json", "step2_raw.json", "step2.json", "step3.json")))
    res = check(Path(args.draft).read_text(encoding="utf-8"), refs, cfg)
    tr.write_json(work / "summary_check.json", res)
    print("đạt" if res["pass"] else "trượt: " + "; ".join(res["errors"]))
    tr.log_step(args.run, "check-summary", "ok" if res["pass"] else "fail",
                None if res["pass"] else "; ".join(res["errors"])[:200])
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
