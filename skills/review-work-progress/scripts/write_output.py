#!/usr/bin/env python3
"""Nút write-output: ghi bản tổng lược đã qua check-summary vào vault.

  write_output.py --period <period.json> --draft <draft.md> --run <run_id>

Chỉ ghi khi summary_check.json đạt và khớp đúng bản nháp này. Đích = output.path/output.filename trong config;
file máy sinh (generated_from + do_not_edit), chạy lại cùng kỳ thì ghi đè. In đường dẫn file ra stdout.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_rows as tr  # noqa: E402
from check_summary import check, known_refs  # noqa: E402


def render(period: dict, draft: str) -> str:
    m = period["month"]
    src = "kéo trực tiếp GSheet Sản xuất" if period["pulled"] else f"bản xlsx {Path(period['xlsx']).name}"
    return (f'---\nobjective: "Bản tổng lược rà soát công việc kỳ {m} cho giao ban: việc cần Giám đốc quyết, '
            f'tình hình từng phòng, câu cần phòng trả lời."\nstatus: "nháp"\nloai: "bao-cao"\n'
            f"generated_from: skill review-work-progress\ndo_not_edit: true\n---\n"
            f"# (C) Rà soát công việc — {m}\n\n{draft.strip()}\n\n"
            f"Nguồn: {src}, ngày tham chiếu {period['today']}. Nhãn đạt hay không đạt kế hoạch và bản đối chiếu "
            f"Signal Brief là take của máy chấm. Kết quả từng bước: `{period['work_dir']}`.\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True)
    ap.add_argument("--draft", required=True)
    ap.add_argument("--run")
    args = ap.parse_args(argv)
    period = tr.read_json(args.period)
    cfg = tr.load_config(period["config"])
    work = Path(period["work_dir"])
    draft = Path(args.draft).read_text(encoding="utf-8")
    refs = known_refs(*(tr.read_json(work / f) for f in ("step1.json", "step2_raw.json", "step2.json", "step3.json")))
    res = check(draft, refs, cfg)
    if not res["pass"]:
        print("write_output: bản nháp chưa qua check-summary: " + "; ".join(res["errors"]), file=sys.stderr)
        tr.log_step(args.run, "write-output", "fail", "bản nháp chưa đạt")
        return 1
    target = Path(tr.expand(cfg["vault"])) / cfg["output"]["path"] / cfg["output"]["filename"].format(month=period["month"])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(period, draft), encoding="utf-8")
    print(target)
    tr.log_step(args.run, "write-output", "ok", target.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
