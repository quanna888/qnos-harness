"""Tỷ lệ việc thật bị Giám đốc sửa, theo từng skill và theo tuần: tín hiệu chính của vòng học.

Quyết định ngày 17/12/2026: vòng học chấm việc thật thay vì chạy lại bài dựng sẵn. Mỗi
Episode (hồ sơ trọn một việc, `llmops/episodes.py`) ghi các skill đã chạy và số câu sửa của
Giám đốc. Module này đếm, với từng skill và từng tuần, số việc có dùng skill đó và số việc
có ít nhất một câu sửa. Một bản sửa skill có tác dụng khi tỷ lệ bị sửa ở các tuần sau lần
phát hành thấp hơn các tuần trước.

Giới hạn của số đo:
  - câu sửa do model rẻ chấm (`llmops/correction_judge.py`); cặp chưa chấm lùi về bộ dò
    từ khóa `episodes.CORRECTION_RE`, vốn lẫn câu không chê và sót câu chê viết khác đi;
  - một việc chạy nhiều skill thì câu sửa được tính cho mọi skill của việc đó;
  - máy gom cắt một việc dài thành nhiều Episode (mỗi lần Claude lập danh sách việc mới), và
    chỉ Episode có lệnh gọi skill mới mang tên skill. Episode không gọi skill làm ra sản phẩm
    thì lần ngược chuỗi tiếp nối (`follows` của đoạn đầu) tới Episode gần nhất có skill đó và
    nhận skill ấy. Skill trợ giúp (`HELPER_SKILLS`: giải thích, hỏi lại, soát, chuyển đổi)
    vẫn tính cho Episode gọi nó, nhưng không truyền theo chuỗi. Chuỗi trôi sang việc khác mà
    vẫn khai tiếp nối thì gắn sai, nên mỗi bước của chuỗi được Haiku phán cùng việc hay khác
    việc (`llmops/same_task_judge.py`, quyết định 18/12/2026); khác việc thì chuỗi dừng.
Chạy:  python3 -m llmops.skill_corrections
"""

from __future__ import annotations

import re
from datetime import datetime

WEEKS = 4
DAYS = WEEKS * 7
TOP = 15                                   # số skill nhiều việc nhất đưa vào báo cáo sáng
NO_SKILL = "(không gọi skill nào)"
# Skill giúp nói, hỏi, soát hoặc chuyển đổi, không làm ra sản phẩm: không truyền theo chuỗi tiếp nối.
HELPER_SKILLS = frozenset((
    "explain-options", "explain-concept", "in-your-own-words", "verify", "humanizer", "ai-copywriter",
    "eli5:eli5", "grill-with-ontology", "grilling", "mattpocock-skills:grilling",
    "mattpocock-skills:wait-what", "mattpocock-skills:wayfinder", "review-c-file", "review-document",
    "review-van-ban", "markitdown", "playwright-cli", "notebooklm", "telegram-reader"))
# Tên skill hợp lệ; máy gom đôi khi bắt nhầm chữ trong câu trả lời ("$s", "<ten>", "([^").
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*(:[a-z0-9][a-z0-9._-]*)?$")


def _week(at: str, now: datetime) -> int | None:
    try:
        day = datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(now.tzinfo).date()
    except (AttributeError, TypeError, ValueError):
        return None
    days = (now.date() - day).days
    return days // 7 if days >= 0 else None


def _clean(skills) -> list[str]:
    return [s for s in skills or [] if NAME_RE.match(s)]


def _product(skills: list[str]) -> list[str]:
    return [s for s in skills if s not in HELPER_SKILLS]


def _inherited(episode: dict, by_seg: dict[str, dict], same: dict[str, bool] | None) -> list[str]:
    """Skill sản phẩm của Episode gần nhất trên chuỗi tiếp nối, kể cả chính nó. Bước nào máy
    phán cùng việc (`same`) kết luận khác việc thì chuỗi dừng ở đó; bước chưa phán thì đi tiếp."""
    seen: set[int] = set()
    e = episode
    while e is not None and id(e) not in seen:
        seen.add(id(e))
        product = _product(_clean(e.get("skills")))
        if product:
            return product
        if same is not None and same.get(e.get("id")) is False:
            return []
        first = min(e.get("segments") or [], key=lambda s: s.get("started", ""), default=None)
        e = by_seg.get(first.get("follows") or "") if first else None
    return []


def attribute(episodes: list[dict], same: dict[str, bool] | None = None) -> list[list[str]]:
    """Skill tính cho từng Episode: skill nó gọi (bỏ tên rác); chưa gọi skill sản phẩm thì
    thêm skill sản phẩm nhận theo chuỗi tiếp nối. Hàm thuần, thứ tự giữ như đầu vào."""
    by_seg = {s["id"]: e for e in episodes for s in e.get("segments") or [] if s.get("id")}
    out = []
    for e in episodes:
        own = _clean(e.get("skills"))
        out.append(own if _product(own) else sorted(set(own) | set(_inherited(e, by_seg, same))))
    return out


def tally(episodes: list[dict], now: datetime, weeks: int = WEEKS,
          same: dict[str, bool] | None = None) -> dict[str, list[dict]]:
    """Với từng skill: danh sách theo tuần (tuần mới nhất đứng đầu) gồm số việc và số việc bị sửa."""
    now = now if now.tzinfo else now.astimezone()
    out: dict[str, list[dict]] = {}
    for e, skills in zip(episodes, attribute(episodes, same)):
        w = _week(e.get("started", ""), now)
        if w is None or w >= weeks:
            continue
        for skill in skills or [NO_SKILL]:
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
    from llmops import episodes, same_task_judge
    eps = episodes.build(days=DAYS, judge=True)
    return table(tally(eps, now, same=same_task_judge.run(eps)))


if __name__ == "__main__":
    print("\n".join(run(datetime.now().astimezone())))
