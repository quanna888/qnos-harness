#!/usr/bin/env python3
"""Phần tất định của Stage 2: đối chiếu signal lần này với state của các lần trước.

Luật (chép từ bản văn xuôi, phần cross-run):
  - id đã lên brief trước và KHÔNG nằm trong open_items đang mở -> bỏ (đã biết, tier cũ fyi/skip).
  - id đang nằm trong open_items status open -> không đưa như item mới; xếp vào carry-over kèm tuổi.
  - open item quá max_age_days -> gắn cờ expired_now (đưa một lần cuối "xử lý hay bỏ?"),
    TRỪ item có keep_reason (Giám đốc đã quyết giữ): vẫn ở carry_over, cờ kept_past_age = true.
  - id chưa từng thấy -> new.
Việc gộp signal cùng chủ đề trong cùng lần chạy và việc xét "có cập nhật đáng kể" là
phán đoán của model, nằm ở nút merge-same-topic và triage, không ở đây.

  carry_over.py --signals /tmp/signals.json --state <.state.json> --max-age-days 14 [--today YYYY-MM-DD]
In JSON: {new, seen_again_open, dropped_seen, carry_over, expired_now}
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path


def _log_step(run_id: str | None, node: str, status: str, note: str | None = None) -> None:
    """Tự ghi vết nút của chính script này khi được truyền --run, để dấu thời gian là thật."""
    if not run_id:
        return
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "write-document" / "scripts"))
        from skill_run_log import append  # noqa: WPS433
        append({"ts": datetime.now().astimezone().isoformat(timespec="seconds"), "event": "step",
                "run_id": run_id, "node": node, "status": status, "branch": None, "note": note})
    except Exception as exc:  # không để lỗi ghi vết làm hỏng việc chính
        print(f"{Path(__file__).name}: không ghi được vết: {exc}", file=sys.stderr)


def _age_days(first_seen: str | None, today: date) -> int | None:
    if not first_seen:
        return None
    try:
        return (today - datetime.fromisoformat(first_seen[:10]).date()).days
    except ValueError:
        return None


def classify(signals: list[dict], state: dict, max_age_days: int, today: date) -> dict:
    surfaced = set(state.get("surfaced_ids", []) or [])
    open_items = [o for o in (state.get("open_items", []) or []) if o.get("status") == "open"]
    open_by_id = {o["id"]: o for o in open_items if o.get("id")}

    new, seen_again_open, dropped_seen = [], [], []
    for s in signals:
        sid = s.get("id")
        if not sid:
            continue
        if sid in open_by_id:
            seen_again_open.append(sid)
        elif sid in surfaced:
            dropped_seen.append(sid)
        else:
            new.append(sid)

    carry_over, expired_now = [], []
    for o in open_items:
        age = _age_days(o.get("first_seen"), today)
        row = {"id": o.get("id"), "title": o.get("title"), "first_seen": o.get("first_seen"),
               "age_days": age, "tier": o.get("tier"), "link": o.get("link"),
               "due": o.get("due"), "keep_reason": o.get("keep_reason"),
               "seen_again": o.get("id") in seen_again_open,
               "kept_past_age": False}
        if age is not None and age > max_age_days:
            if o.get("keep_reason"):
                row["kept_past_age"] = True
                carry_over.append(row)
            else:
                expired_now.append(row)
        else:
            carry_over.append(row)
    carry_over.sort(key=lambda r: (r["age_days"] is None, -(r["age_days"] or 0)))
    return {"new": new, "seen_again_open": seen_again_open, "dropped_seen": dropped_seen,
            "carry_over": carry_over, "expired_now": expired_now,
            "counts": {"signals": len(signals), "new": len(new), "dropped_seen": len(dropped_seen),
                       "carry_over": len(carry_over), "expired_now": len(expired_now)}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--signals", required=True, help="file JSON: danh sách Signal (có trường id)")
    ap.add_argument("--state", required=True)
    ap.add_argument("--max-age-days", type=int, default=14)
    ap.add_argument("--today", help="YYYY-MM-DD, mặc định hôm nay")
    ap.add_argument("--run", help="mã lần chạy; có thì script tự ghi vết nút carry-over")
    args = ap.parse_args(argv)
    try:
        signals = json.loads(Path(args.signals).read_text(encoding="utf-8"))
        if isinstance(signals, dict):
            signals = signals.get("signals", [])
        state = json.loads(Path(args.state).read_text(encoding="utf-8")) if Path(args.state).exists() else {}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"carry_over: không đọc được đầu vào: {exc}", file=sys.stderr)
        _log_step(args.run, "carry-over", "fail", str(exc))
        return 1
    today = date.fromisoformat(args.today) if args.today else date.today()
    out = classify(signals, state, args.max_age_days, today)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    _log_step(args.run, "carry-over", "ok", f"new={out['counts']['new']} carry={out['counts']['carry_over']} expired={out['counts']['expired_now']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
