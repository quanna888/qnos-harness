"""Sổ nhóm lỗi: xếp loại việc và gom các lỗi đã xác nhận thành nhóm sửa được bằng một bản sửa.

- Loại việc là cặp hoạt động và sản phẩm (ba mặt ở điều 8 trong CLAUDE.md của kho này). Việc
  có skill thì lấy hoạt động theo động từ của skill. Việc không có skill mang cờ "không qua
  đồ thị nào"; model rẻ chọn hoạt động trong danh sách đóng.
- Mỗi tín hiệu hỏng đã xác nhận thành một ca, mang một câu: Claude làm gì khi lẽ ra phải làm
  gì. Model rẻ so câu đó với tên các nhóm đang có. Hai lỗi là một nhóm khi bỏ tên file, con
  số, chủ đề đi thì cùng một câu mô tả đúng cho cả hai và một bản sửa chặn được cả hai.
- Ca chưa khớp nhóm nào nằm ở hàng chưa xếp nhóm; Giám đốc duyệt mở nhóm mới ở phiếu tuần.
- Nhóm đủ CASES_TO_DIAGNOSE ca mới sang bước tìm nguyên nhân (`llmops/diagnosis.py`).

Sổ: traces/error-groups.json. Chạy: python3 -m llmops.error_groups [--seed file.json] [--no-llm]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from llmops import jobs as jobs_mod
from llmops import signals, step_judge
from llmops.config import REPO_ROOT, TRACES_DIR

LEDGER_FILE = TRACES_DIR / "error-groups.json"
TYPE_CACHE = TRACES_DIR / "job-types.json"
CASES_TO_DIAGNOSE = 3      # số đề xuất, chưa đo
REOPEN_AFTER = 3           # phiếu bị bác chỉ mở lại khi nhóm có thêm ngần này ca
MATCH_CAP, TYPE_CAP = 40, 60
OPEN, CLOSED = "mở", "đóng"
NO_ACTIVITY = "chưa xếp"
CHAT, FILE_PRODUCT = "câu trả lời trong chat", "file"

ACTIVITY_BY_VERB = {
    "write": "Tạo mới", "build": "Tạo mới", "revise": "Sửa theo góp ý", "review": "Soát và kiểm",
    "research": "Nghiên cứu", "track": "Theo dõi định kỳ", "explain": "Tìm hiểu",
    "solve": "Hỗ trợ quyết định", "grill": "Hỗ trợ quyết định", "present": "Hỗ trợ quyết định",
    "sync": "Đồng bộ dữ liệu", "improve": "Cải tiến bộ công cụ"}
ACTIVITIES = sorted(set(ACTIVITY_BY_VERB.values()))

TYPE_PROMPT = """Một việc Giám đốc giao cho trợ lý Claude mở bằng câu sau:
<cau_lenh>{title}</cau_lenh>
Việc này {product}.
Chọn đúng một hoạt động trong danh sách: {activities}.
Chỉ in một JSON: {{"hoat_dong": "<tên hoạt động trong danh sách>"}}"""

MATCH_PROMPT = """Một lỗi của trợ lý Claude được mô tả bằng câu sau:
<loi>{text}</loi>

Các nhóm lỗi đang có (mã: mô tả):
{groups}

Lỗi thuộc một nhóm khi bỏ tên file, con số và chủ đề đi thì mô tả của nhóm vẫn đúng cho lỗi
này, và một bản sửa chặn được cả hai. Không nhóm nào đúng thì để rỗng.
Chỉ in một JSON: {{"nhom": "<mã nhóm hoặc rỗng>"}}"""


# ---------------------------------------------------------------- loại việc

def harness_skills() -> set[str]:
    return {p.parent.name for p in (REPO_ROOT / "skills").glob("*/SKILL.md")}


def classify(job: dict, skills: set[str], activity_of=None) -> dict:
    """Loại việc của một việc. `activity_of(job)` trả tên hoạt động cho việc không có skill; hàm thuần."""
    used = [s.split(":")[-1] for s in job["skills"] if s.split(":")[-1] in skills]
    product = FILE_PRODUCT if job["has_file_product"] else CHAT
    for skill in used:
        activity = ACTIVITY_BY_VERB.get(skill.split("-")[0])
        if activity:
            return {"activity": activity, "product": product, "skill": skill, "no_graph": False}
    picked = activity_of(job) if activity_of else None
    return {"activity": picked if picked in ACTIVITIES else NO_ACTIVITY, "product": product,
            "skill": "", "no_graph": True}


def type_name(job_type: dict | None) -> str:
    return f"{job_type['activity']} · {job_type['product']}" if job_type else NO_ACTIVITY


def _ask_json(prompt: str, field: str, call_fn) -> str | None:
    found = re.search(r"\{.*\}", call_fn(prompt) or "", re.DOTALL)
    try:
        value = json.loads(found.group(0)).get(field) if found else None
    except (ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


def classify_all(jobs: list[dict], cache: dict, call_fn=None, cap: int = TYPE_CAP) -> tuple[list[dict], dict]:
    skills, cache, budget = harness_skills(), dict(cache), cap

    def activity_of(job: dict) -> str | None:
        nonlocal budget
        if job["id"] in cache:
            return cache[job["id"]]
        if not call_fn or budget <= 0:
            return None
        budget -= 1
        product = "có ghi file" if job["has_file_product"] else "chỉ trả lời trong chat, không ghi file"
        picked = _ask_json(TYPE_PROMPT.format(title=job["title"], product=product,
                                              activities="; ".join(ACTIVITIES)), "hoat_dong", call_fn)
        if picked in ACTIVITIES:
            cache[job["id"]] = picked
        return picked

    newest_first = sorted(jobs, key=lambda j: j["started"], reverse=True)
    types = {j["id"]: classify(j, skills, activity_of) for j in newest_first}
    return [{**j, "type": types[j["id"]]} for j in jobs], cache


# ---------------------------------------------------------------- sổ nhóm lỗi

def load(path: Path = LEDGER_FILE) -> dict:
    """Sổ chưa có thì rỗng. Sổ có mà hỏng thì ném lỗi: đọc thành rỗng rồi ghi đè sẽ mất mọi nhóm."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {"groups": [], "unsorted": [], "dropped": []}
    data = json.loads(text)
    return {"groups": data.get("groups", []), "unsorted": data.get("unsorted", []), "dropped": data.get("dropped", [])}


def save(ledger: dict, path: Path = LEDGER_FILE) -> None:
    jobs_mod.write_atomic(path, json.dumps(ledger, ensure_ascii=False, indent=1))


def _slug(name: str, taken: set[str]) -> str:
    base = "nhom-" + str(len(taken) + 1)
    while base in taken:
        base += "x"
    return base


def new_group(ledger: dict, name: str, description: str = "", cases: list[dict] | None = None,
              status: str = OPEN, note: str = "", now: str = "") -> dict:
    """Sổ mới có thêm một nhóm. Không sửa sổ cũ."""
    gid = _slug(name, {g["id"] for g in ledger["groups"]})
    group = {"id": gid, "name": name, "description": description, "status": status, "note": note,
             "created": now, "cases": list(cases or []), "cause": None, "ticket": None}
    return {**ledger, "groups": ledger["groups"] + [group]}


def _known(ledger: dict) -> set[str]:
    return {c["id"] for g in ledger["groups"] for c in g["cases"]} | {c["id"] for c in ledger["unsorted"]} \
        | set(ledger.get("dropped", []))              # ca Giám đốc đã bấm bỏ không quay lại


def cases_from(jobs: list[dict]) -> list[dict]:
    """Mỗi tín hiệu hỏng đã xác nhận thành một ca."""
    out = []
    for job in jobs:
        if job.get("verdict") != signals.FAIL:
            continue
        seen: set = set()
        for s in job.get("signals", []):
            if (s["grader"] == signals.AI and not job.get("ai_trusted")) or (s["kind"], s["text"]) in seen:
                continue                  # cùng một lỗi lặp lại trong một việc chỉ tính một ca
            seen.add((s["kind"], s["text"]))
            tail = s["item"] or f"{s['kind']}:{hashlib.sha1(s['text'].encode('utf-8')).hexdigest()[:8]}"
            out.append({"id": f"{job['id']}|{tail}", "job": job["id"], "at": s["at"],
                        "text": s["text"], "source": s["kind"], "type": type_name(job.get("type")),
                        "hint": s.get("group", "")})
    return out


def add_case(ledger: dict, case: dict, group_id: str) -> dict:
    """Sổ mới với ca nằm ở nhóm `group_id`, hoặc ở hàng chưa xếp nhóm khi không có nhóm đó."""
    rest = [c for c in ledger["unsorted"] if c["id"] != case["id"]]
    if not any(g["id"] == group_id and g["status"] == OPEN for g in ledger["groups"]):
        return {**ledger, "unsorted": rest + [case]}
    groups = [{**g, "cases": g["cases"] + [case]} if g["id"] == group_id else g for g in ledger["groups"]]
    return {**ledger, "groups": groups, "unsorted": rest}


def match(case: dict, ledger: dict, call_fn) -> str:
    """Mã nhóm khớp với ca, hoặc rỗng. Mục sổ bài học đã ghi tên nhóm thì dùng luôn."""
    open_groups = [g for g in ledger["groups"] if g["status"] == OPEN]
    if case.get("hint") in {g["id"] for g in open_groups}:
        return case["hint"]
    if not case["text"].strip() or not open_groups or not call_fn:
        return ""
    listing = "\n".join(f"{g['id']}: {g['name']}. {g['description']}" for g in open_groups)
    picked = _ask_json(MATCH_PROMPT.format(text=case["text"], groups=listing), "nhom", call_fn) or ""
    return picked if picked in {g["id"] for g in open_groups} else ""


def absorb(ledger: dict, cases: list[dict], call_fn=None, cap: int = MATCH_CAP) -> tuple[dict, dict]:
    """Đưa các ca mới vào sổ: khớp nhóm thì vào nhóm, không thì vào hàng chưa xếp nhóm."""
    fresh = [c for c in cases if c["id"] not in _known(ledger)]
    for case, gid in place(ledger, fresh, call_fn, cap):
        ledger = add_case(ledger, case, gid)
    return ledger, {"ca_moi": len(fresh), "chua_xep": sum(c["id"] in {u["id"] for u in ledger["unsorted"]} for c in fresh),
                    "vao_nhom": sum(c["id"] not in {u["id"] for u in ledger["unsorted"]} for c in fresh)}


def place(ledger: dict, cases: list[dict], call_fn=None, cap: int = MATCH_CAP) -> list[tuple[dict, str]]:
    """(ca, mã nhóm khớp hoặc rỗng) cho từng ca. Phần gọi model nằm ở đây, tách khỏi phần ghi sổ."""
    return [(case, match(case, ledger, call_fn if i < cap else None)) for i, case in enumerate(cases)]


def stage(group: dict, watching: set[str] = frozenset()) -> str:
    """Nhóm đang ở khâu nào của vòng học."""
    ticket, cause, n = group.get("ticket"), group.get("cause"), len(group["cases"])
    if group["status"] == CLOSED:
        return "đã đóng"
    if group["id"] in watching:
        return "đang theo dõi bản sửa"
    if ticket and ticket["status"] == "bác" and n < ticket.get("cases_at_reject", 0) + REOPEN_AFTER:
        return "phiếu bị bác, chờ thêm ca"
    if ticket and ticket["status"] == "chờ":
        return "có phiếu sửa chờ quyết"
    if ticket and ticket["status"] == "duyệt":
        return "đã chọn cách chữa, chờ sửa"
    if cause and cause.get("confirmed"):
        return "chờ viết phiếu sửa"
    if cause:
        return "chờ xác nhận nguyên nhân"
    if n < group.get("cause_rejected_at", -REOPEN_AFTER) + REOPEN_AFTER:
        return "nguyên nhân bị bác, chờ thêm ca"
    return "chờ chẩn đoán" if n >= CASES_TO_DIAGNOSE else "đang gom ca"


def update_group(ledger: dict, group_id: str, **changes) -> dict:
    return {**ledger, "groups": [{**g, **changes} if g["id"] == group_id else g for g in ledger["groups"]]}


def seed(ledger: dict, rows: list[dict], now: str) -> dict:
    """Nạp các nhóm khởi đầu đã được Giám đốc duyệt. Nhóm trùng tên thì bỏ qua."""
    names = {g["name"] for g in ledger["groups"]}
    for row in rows:
        if row["name"] in names:
            continue
        cases = [{"id": f"{c}|phiếu cũ", "job": c, "at": row.get("at", ""), "text": row.get("description", ""),
                  "source": "phiếu cũ", "type": "", "hint": ""} for c in row.get("cases", [])]
        ledger = new_group(ledger, row["name"], row.get("description", ""), cases,
                           row.get("status", OPEN), row.get("note", ""), now)
    return ledger


def run(use_llm: bool = True) -> dict:
    call_fn = step_judge.call if use_llm else None
    types = step_judge.load_cache(TYPE_CACHE)
    jobs, types = classify_all(jobs_mod.load(), types, call_fn)
    step_judge.save_cache(types, TYPE_CACHE)
    jobs_mod.save(jobs)
    base, cases = load(), cases_from(jobs)
    placed = place(base, [c for c in cases if c["id"] not in _known(base)], call_fn)   # chậm: có gọi model
    ledger = load()                                   # nạp lại: lựa chọn Giám đốc ghi trong lúc gọi model không bị đè
    fresh = [(c, g) for c, g in placed if c["id"] not in _known(ledger)]
    for case, gid in fresh:
        ledger = add_case(ledger, case, gid)
    save(ledger)
    loose = {u["id"] for u in ledger["unsorted"]}
    stats = {"ca_moi": len(fresh), "chua_xep": sum(c["id"] in loose for c, _ in fresh),
             "vao_nhom": sum(c["id"] not in loose for c, _ in fresh)}
    return {**stats, "nhom": len(ledger["groups"]), "hang_chua_xep": len(ledger["unsorted"])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", help="file JSON các nhóm khởi đầu đã được duyệt")
    ap.add_argument("--no-llm", action="store_true", help="không gọi model: chỉ xếp theo skill và tên nhóm ghi sẵn")
    args = ap.parse_args()
    if args.seed:
        rows = json.loads(Path(args.seed).read_text(encoding="utf-8"))
        save(seed(load(), rows, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    stats = run(not args.no_llm)
    print(f"{stats['ca_moi']} ca mới: {stats['vao_nhom']} vào nhóm, {stats['chua_xep']} chưa xếp · "
          f"sổ có {stats['nhom']} nhóm, hàng chưa xếp nhóm {stats['hang_chua_xep']} ca → {LEDGER_FILE}")


if __name__ == "__main__":
    main()
