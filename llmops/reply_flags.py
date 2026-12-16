"""Đếm theo tuần các câu trả lời có đoạn bị chấm nặng, đọc từ sổ của hook check_reply.

Từ 16/12/2026 hook `hooks/check_reply.py` chỉ đo: sau mỗi câu trả lời, model rẻ đọc lại
hai lượt và ghi vào sổ `~/.config/qnos/check-reply/log.jsonl` các đoạn nó chấm nặng
(người đọc không nắm được ý chính của cả đoạn) hoặc nhẹ. Module này gom sổ đó thành bảng
bốn tuần gần nhất cho báo cáo sáng của ca đêm, để xem lỗi cách viết tăng hay giảm sau
mỗi lần sửa luật hoặc skill viết.

Hai cột đếm:
  - có ít nhất một lượt đọc chấm nặng một đoạn: nhạy, nhưng lẫn chấm nhầm;
  - cả hai lượt đọc cùng chấm nặng một đoạn: chắc hơn, nhưng bỏ sót nhiều.
Dòng sổ trước 11/12/2026 chỉ có một lượt đọc (không có trường `votes`), nên chỉ vào cột thứ nhất.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

LOG_FILE = Path.home() / ".config" / "qnos" / "check-reply" / "log.jsonl"
WEEKS = 4
NONE = "không có"
HEADER = ["| Tuần | Câu trả lời hook đã đọc | Câu trả lời có ít nhất một đoạn bị chấm nặng "
          "| Tỉ lệ trên 100 câu trả lời | Câu trả lời có đoạn cả hai lượt đọc cùng chấm nặng |",
          "|---|---|---|---|---|"]


def _week_index(at: str, today, tz) -> int | None:
    try:
        day = datetime.fromisoformat(at).astimezone(tz).date()
    except (TypeError, ValueError):
        return None
    days = (today - day).days
    return days // 7 if days >= 0 else None


def weekly(rows: list[dict], now: datetime, weeks: int = WEEKS) -> list[dict]:
    """Bốn tuần lùi từ hôm nay, tuần mới nhất đứng đầu. Lần đọc hỏng (answered rỗng) không tính."""
    now = now if now.tzinfo else now.astimezone()
    today = now.date()
    out = [{"start": today - timedelta(days=7 * i + 6), "end": today - timedelta(days=7 * i),
            "read": 0, "heavy_any": 0, "two_vote_read": 0, "heavy_both": 0}
           for i in range(weeks)]
    for row in rows:
        idx = _week_index(row.get("at", ""), today, now.tzinfo)
        if idx is None or idx >= weeks or not row.get("answered"):
            continue
        week = out[idx]
        both = int(row.get("n_heavy") or 0)
        one = int(row.get("n_heavy_one_vote") or 0)
        week["read"] += 1
        week["heavy_any"] += (both + one) > 0
        if row.get("votes", 1) >= 2:
            week["two_vote_read"] += 1
            week["heavy_both"] += both > 0
    return out


def report_lines(weeks: list[dict]) -> list[str]:
    lines = list(HEADER)
    for w in weeks:
        rate = round(100 * w["heavy_any"] / w["read"]) if w["read"] else NONE
        both = w["heavy_both"] if w["two_vote_read"] else NONE
        lines.append(f"| {w['start']:%d/%m} đến {w['end']:%d/%m} | {w['read']} | "
                     f"{w['heavy_any']} | {rate} | {both} |")
    return lines


def _read_log(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue                        # dòng hỏng không được làm sập ca đêm
    return rows


def run(now: datetime, log_path: Path = LOG_FILE) -> list[str]:
    """Bảng markdown cho báo cáo sáng; sổ chưa có thì trả rỗng để báo cáo bỏ mục."""
    if not log_path.exists():
        return []
    return report_lines(weekly(_read_log(log_path), now))
