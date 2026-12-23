"""Sổ bản sửa: theo dõi mỗi bản sửa trên việc thật sau phát hành, và giữ nó có điều kiện.

Mỗi phiếu sửa được duyệt ghi một dòng: nhóm lỗi nhắm tới, cách chữa, bậc trên thang chữa, loại
việc, commit, giờ phát hành. Sau phát hành bản sửa ở trạng thái đang theo dõi. Máy đếm số việc
có ca của nhóm lỗi trên số việc cùng loại, trước và sau giờ phát hành. Khi đủ MIN_JOBS việc
cùng loại hoặc hết WATCH_DAYS ngày, bản sửa nhận một kết luận:
- có tác dụng: tỉ lệ việc dính lỗi giảm; nhóm lỗi đóng;
- không tác dụng: tỉ lệ không giảm; máy đề xuất gỡ bản sửa và mở lại phiếu ở bậc chữa cao hơn;
- chưa đủ việc: hết hạn mà chưa đủ việc cùng loại để kết luận.
Mỗi nhóm lỗi chỉ có một bản sửa đang theo dõi tại một lúc.

Sổ: traces/fixes.jsonl. Chạy: python3 -m llmops.fixes
     python3 -m llmops.fixes --add --group nhom-1 --rung "máy kiểm" --what "..." --type "Tạo mới · file" --commit abc1234
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from llmops import error_groups as eg
from llmops import jobs as jobs_mod
from llmops import signals
from llmops.config import TRACES_DIR

FIX_FILE = TRACES_DIR / "fixes.jsonl"
MIN_JOBS, WATCH_DAYS, BEFORE_DAYS, TOO_FEW = 10, 14, 28, 3      # số đề xuất, chưa đo
DROP_POINTS, DROP_MIN_JOBS = 0.2, 5
WATCHING, WORKED, FAILED, TOO_EARLY, REMOVED = "đang theo dõi", "có tác dụng", "không tác dụng", "chưa đủ việc", "đã gỡ"


def _when(ts: str) -> datetime:
    when = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def watching(fixes: list[dict]) -> set[str]:
    return {f["group"] for f in fixes if f["status"] == WATCHING}


def add(fixes: list[dict], group: str, rung: str, what: str, job_type: str, commit: str, released_at: str) -> list[dict]:
    """Sổ mới có thêm một bản sửa đang theo dõi."""
    if not group or not job_type:
        raise ValueError("thiếu mã nhóm lỗi (--group) hoặc loại việc (--type)")
    _when(released_at)                                # giờ sai khuôn thì ném ValueError ngay lúc ghi, không để hỏng ca đêm
    if group in watching(fixes):
        raise ValueError(f"nhóm {group} đang có một bản sửa theo dõi; chờ kết luận rồi mới ghi bản sửa mới")
    row = {"id": f"sua-{len(fixes) + 1}", "group": group, "rung": rung, "what": what, "job_type": job_type,
           "commit": commit, "released_at": released_at, "status": WATCHING, "before": None, "after": None,
           "concluded_at": ""}
    return fixes + [row]


def measure(fix: dict, jobs: list[dict], group: dict) -> tuple[dict, dict]:
    """(trước, sau): số việc cùng loại và số việc trong đó có ca của nhóm lỗi, hai phía giờ phát hành."""
    cut = _when(fix["released_at"])
    since = cut - timedelta(days=BEFORE_DAYS)
    hit = {c["job"] for c in group["cases"]}
    before, after = {"jobs": 0, "cases": 0}, {"jobs": 0, "cases": 0}
    for job in jobs:
        if eg.type_name(job.get("type")) != fix["job_type"]:
            continue
        started = _when(job["started"])
        side = after if started >= cut else before if started >= since else None
        if side is not None:
            side["jobs"] += 1
            side["cases"] += job["id"] in hit
    return before, after


def conclude(fix: dict, before: dict, after: dict, now: datetime) -> str:
    due = now >= _when(fix["released_at"]) + timedelta(days=WATCH_DAYS)
    if after["jobs"] < MIN_JOBS and not due:
        return WATCHING
    if after["jobs"] < TOO_FEW or not before["jobs"] or not before["cases"]:   # trước không có ca thì không so được
        return TOO_EARLY
    return WORKED if after["cases"] / after["jobs"] < before["cases"] / before["jobs"] else FAILED


def evaluate(fixes: list[dict], jobs: list[dict], ledger: dict, now: datetime) -> tuple[list[dict], dict, list[dict]]:
    """(sổ bản sửa mới, sổ nhóm lỗi mới, các bản sửa vừa có kết luận)."""
    groups = {g["id"]: g for g in ledger["groups"]}
    out, concluded = [], []
    for fix in fixes:
        group = groups.get(fix["group"])
        if fix["status"] != WATCHING or not group:
            out.append(fix)
            continue
        before, after = measure(fix, jobs, group)
        status = conclude(fix, before, after, now)
        row = {**fix, "before": before, "after": after, "status": status,
               "concluded_at": now.isoformat(timespec="seconds") if status != WATCHING else ""}
        out.append(row)
        if status == WORKED:
            ledger = eg.update_group(ledger, group["id"], status=eg.CLOSED, note=f"bản sửa {fix['id']} có tác dụng")
        elif status == FAILED:
            ledger = eg.update_group(ledger, group["id"], ticket=None,
                                     note=f"bản sửa {fix['id']} ở bậc {fix['rung']} không tác dụng; cần cách chữa ở bậc cao hơn")
        if status != WATCHING:
            concluded.append(row)
    return out, ledger, concluded


def pass_rate_drops(jobs: list[dict], released_at: str) -> list[str]:
    """Loại việc có tỉ lệ đạt tụt sau lần phát hành gần nhất. Chỉ tính việc đã có kết luận đạt hoặc hỏng."""
    cut, sides = _when(released_at), {}
    for job in jobs:
        if job.get("verdict") not in (signals.PASS, signals.FAIL):
            continue
        side = sides.setdefault(eg.type_name(job.get("type")), {"before": [0, 0], "after": [0, 0]})
        cell = side["after" if _when(job["started"]) >= cut else "before"]
        cell[0] += job["verdict"] == signals.PASS
        cell[1] += 1
    out = []
    for name, side in sorted(sides.items()):
        (bp, bn), (ap, an) = side["before"], side["after"]
        if min(bn, an) >= DROP_MIN_JOBS and bp / bn - ap / an >= DROP_POINTS:
            out.append(f"Tỉ lệ đạt của loại việc {name} tụt từ {bp}/{bn} xuống {ap}/{an} sau lần phát hành {released_at[:10]}")
    return out


def load(path: Path = FIX_FILE) -> list[dict]:
    return jobs_mod.load(path)


def save(fixes: list[dict], path: Path = FIX_FILE) -> None:
    jobs_mod.write_atomic(path, "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in fixes))


def run(now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    fixes, ledger, concluded = evaluate(load(), jobs_mod.load(), eg.load(), now)
    save(fixes)
    eg.save(ledger)
    return concluded


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", action="store_true", help="ghi một bản sửa vừa phát hành")
    for name in ("group", "rung", "what", "type", "commit", "released-at"):
        ap.add_argument(f"--{name}", default="")
    args = ap.parse_args()
    if args.add:
        at = args.released_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        save(add(load(), args.group, args.rung, args.what, args.type, args.commit, at))
        print(f"đã ghi bản sửa cho nhóm {args.group}, theo dõi từ {at}")
        return
    concluded = run()
    print(f"{len(watching(load()))} bản sửa đang theo dõi · {len(concluded)} bản sửa vừa có kết luận")
    for fix in concluded:
        print(f"  {fix['id']} ({fix['group']}): {fix['status']}, trước {fix['before']['cases']}/{fix['before']['jobs']} việc, "
              f"sau {fix['after']['cases']}/{fix['after']['jobs']} việc")


if __name__ == "__main__":
    main()
