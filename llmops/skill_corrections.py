"""Tỷ lệ việc thật bị Giám đốc sửa, theo từng skill và theo tuần: tín hiệu chính của vòng học.

Quyết định ngày 17/12/2026: vòng học chấm việc thật thay vì chạy lại bài dựng sẵn. Mỗi
Episode (hồ sơ trọn một việc, `llmops/episodes.py`) ghi các skill đã chạy và số câu sửa của
Giám đốc. Module này đếm, với từng skill và từng tuần, số việc có dùng skill đó và số việc
có ít nhất một câu sửa. Một bản sửa skill có tác dụng khi tỷ lệ bị sửa ở các tuần sau lần
phát hành thấp hơn các tuần trước.

Giới hạn của số đo:
  - câu sửa do model rẻ chấm (`llmops/correction_judge.py`); cặp chưa chấm lùi về bộ dò
    từ khóa `episodes.CORRECTION_RE`, vốn lẫn câu không chê và sót câu chê viết khác đi;
  - một việc chạy nhiều skill thì câu sửa được tính cho mọi skill của việc đó.
Chạy:  python3 -m llmops.skill_corrections
"""

from __future__ import annotations

from datetime import datetime

WEEKS = 4
DAYS = WEEKS * 7
TOP = 15                                   # số skill nhiều việc nhất đưa vào báo cáo sáng
NO_SKILL = "(không gọi skill nào)"


def _week(at: str, now: datetime) -> int | None:
    try:
        day = datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(now.tzinfo).date()
    except (AttributeError, TypeError, ValueError):
        return None
    days = (now.date() - day).days
    return days // 7 if days >= 0 else None


def tally(episodes: list[dict], now: datetime, weeks: int = WEEKS) -> dict[str, list[dict]]:
    """Với từng skill: danh sách theo tuần (tuần mới nhất đứng đầu) gồm số việc và số việc bị sửa."""
    now = now if now.tzinfo else now.astimezone()
    out: dict[str, list[dict]] = {}
    for e in episodes:
        w = _week(e.get("started", ""), now)
        if w is None or w >= weeks:
            continue
        for skill in e.get("skills") or [NO_SKILL]:
            cells = out.setdefault(skill, [{"viec": 0, "bi_sua": 0} for _ in range(weeks)])
            cells[w] = {"viec": cells[w]["viec"] + 1,
                        "bi_sua": cells[w]["bi_sua"] + (1 if e.get("n_corrections") else 0)}
    return out


def _cell(c: dict) -> str:
    if not c["viec"]:
        return "không có việc"
    return f"{c['viec']} việc, {c['bi_sua']} bị sửa ({round(100 * c['bi_sua'] / c['viec'])}%)"


def table(rows: dict[str, list[dict]], weeks: int = WEEKS, top: int = TOP) -> list[str]:
    """Bảng markdown: mỗi skill một dòng, xếp theo tổng số việc giảm dần."""
    names = ["Tuần này", "Tuần trước"] + [f"{i} tuần trước" for i in range(2, weeks)]
    head = ["| Skill | " + " | ".join(names[:weeks]) + " |", "|---" * (weeks + 1) + "|"]
    order = sorted(rows, key=lambda s: (-sum(c["viec"] for c in rows[s]), s))[:top]
    return head + [f"| {s} | " + " | ".join(_cell(c) for c in rows[s]) + " |" for s in order]


def run(now: datetime) -> list[str]:
    """Dựng lại Episode của bốn tuần từ transcript rồi trả bảng cho báo cáo sáng."""
    from llmops import episodes
    return table(tally(episodes.build(days=DAYS, judge=True), now))


if __name__ == "__main__":
    print("\n".join(run(datetime.now().astimezone())))
