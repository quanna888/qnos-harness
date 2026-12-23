"""Chẩn đoán theo nhóm lỗi, có đối chứng, và viết phiếu sửa một màn hình.

Máy chạy theo tuần, trên một nhóm lỗi đã đủ ca xác nhận, không chạy trên từng việc.
- Script dựng bảng mắt xích từ dữ kiện đã ghi: mỗi dòng một việc, mỗi cột một trong tám mắt
  xích từ câu lệnh của Giám đốc tới lúc Giám đốc chấm. Bảng gồm các ca hỏng của nhóm và các
  việc đạt cùng loại việc để đối chứng.
- Model mạnh đọc bảng và các file liên quan rồi trả lời ba câu: nguyên nhân thuộc loại nào
  trong ba loại; nếu là lỗi harness thì mắt xích sớm nhất nào khác giữa ca hỏng và ca đạt;
  bằng chứng là mấy trên mấy ca. Kết luận là take của máy cho tới khi Giám đốc xác nhận.
- Nhóm đã được xác nhận nguyên nhân nhận một phiếu sửa: bảng các cách chữa xếp theo thang
  chữa (cấu trúc, máy kiểm, bài kiểm, lời dặn). Hàng chờ có trần MAX_TICKETS phiếu.

Chạy: python3 -m llmops.diagnosis [--dry]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime, timedelta, timezone

from llmops import error_groups as eg
from llmops import jobs as jobs_mod
from llmops import signals
from llmops.config import REPO_ROOT, TRACES_DIR, VAULT_QN_OS

RUNS_FILE = TRACES_DIR / "skill-runs.jsonl"
MODEL = "sonnet"
TIMEOUT_S = 900
MAX_DIAGNOSES, MAX_TICKETS, CONTROLS = 3, 3, 5      # số đề xuất, chưa đo
RECENT_DAYS = 28
CAUSE_KINDS = ("lỗi harness", "giới hạn model", "thay đổi bên ngoài")
LADDER = ("cấu trúc", "máy kiểm", "bài kiểm", "lời dặn")
LINKS = ("1 Giám đốc ra câu lệnh", "2 cửa vào chọn hoạt động", "3 đồ thị chạy các bước", "4 khuôn sản phẩm",
         "5 ngữ cảnh và luật nạp vào", "6 thợ và máy soát", "7 sản phẩm cuối", "8 Giám đốc chấm")

CAUSE_PROMPT = """Bạn chẩn đoán một nhóm lỗi của harness qnos-harness (bộ luật, skill, hook quanh Claude).

Nhóm lỗi: {name}
Mô tả: {description}

Bảng mắt xích (JSON). "hong" là các việc có lỗi của nhóm, "dat" là các việc đạt cùng loại việc
để đối chứng. Mỗi cột là một mắt xích: {links}.
{table}

Bạn được đọc file: kho harness ở thư mục hiện tại (skills/, rules/, hooks/, gates/, llmops/) và
vault ở {vault}. Đọc skill, luật và hook liên quan trước khi kết luận. Không bịa tên file hay số.

Trả lời ba câu theo thứ tự:
1. Nguyên nhân thuộc loại nào: "lỗi harness", "giới hạn model", hay "thay đổi bên ngoài".
2. Nếu là lỗi harness: mắt xích sớm nhất nào khác nhau giữa ca hỏng và ca đạt (số 1 đến 8).
   Không có ca đạt để so thì ghi co_doi_chung là false và chọn mắt xích theo ca hỏng.
3. Bằng chứng: mấy trên mấy ca hỏng có đặc điểm đó, mấy trên mấy ca đạt có.
"Máy soát không bắt" chỉ được là nguyên nhân khi đã có một phép kiểm cho đúng lỗi này mà nó bỏ
sót; chưa có phép kiểm thì đó là một cách chữa, không phải nguyên nhân.

Chỉ in một JSON:
{{"loai": "...", "mat_xich": 0, "co_doi_chung": true, "bang_chung": "...", "nguyen_nhan": "<một câu đủ chủ ngữ và động từ>"}}"""

TICKET_PROMPT = """Bạn viết phiếu sửa cho một nhóm lỗi của harness qnos-harness, để Giám đốc chọn cách chữa.

Nhóm lỗi: {name} ({n} ca đã xác nhận)
Nguyên nhân đã được Giám đốc xác nhận: {cause}
Cách chữa đã thử trước đó: {note}. Bậc đã thử mà không tác dụng thì không đề xuất lại; chọn bậc cao hơn.

Bạn được đọc file trong kho harness ở thư mục hiện tại. Nêu từ hai đến bốn cách chữa, mỗi cách
ở một bậc của thang chữa, xếp từ chắc tới lỏng: "cấu trúc" (đổi đồ thị skill, khuôn, cách nạp
ngữ cảnh để lỗi không thể xảy ra), "máy kiểm" (script hoặc hook bắt lỗi), "bài kiểm" (ca mẫu
trong bộ hồi quy), "lời dặn" (thêm câu vào luật). Mỗi cách một dòng: làm gì (một câu, nêu tên
thành phần sẽ đụng tới nhưng không liệt kê từng file), được gì, mất gì. Chọn cách khuyến nghị
ở bậc cao nhất mà khả thi. Câu ngắn, không gạch ngang dài, không tự chế cụm danh từ nén.

Chỉ in một JSON:
{{"cach_chua": [{{"bac": "cấu trúc", "lam_gi": "...", "duoc": "...", "mat": "..."}}], "khuyen_nghi": 0}}"""


# ---------------------------------------------------------------- bảng mắt xích (hàm thuần)

def runs_by_session(events: list[dict]) -> dict[str, list[dict]]:
    """Các lần chạy skill dạng đồ thị, gom theo mã phiên, mỗi lần kèm các nút đã đi qua."""
    runs: dict[str, dict] = {}
    for e in events:
        rid = e.get("run_id")
        if e.get("event") == "start" and e.get("session"):
            runs[rid] = {"session": e["session"], "skill": e.get("skill") or "", "nodes": []}
        elif e.get("event") == "step" and rid in runs:
            runs[rid]["nodes"].append(str(e.get("node")))
    out: dict[str, list[dict]] = {}
    for found in runs.values():
        out.setdefault(found["session"], []).append(found)
    return out


def link_row(job: dict, runs: dict[str, list[dict]]) -> dict:
    """Một việc trải ra tám mắt xích, chỉ từ dữ kiện đã ghi trong hồ sơ việc."""
    turns = [t for r in job["requests"] for t in r["turns"]]
    graph = [f"{found['skill']}: {' → '.join(found['nodes']) or 'chưa qua nút nào'}"
             for s in job["sessions"] for found in runs.get(s, [])]
    kinds = Counter(v.get("kind", "") for t in turns for v in t.get("violations") or [])
    blocks = Counter(b["hook"] for t in turns for b in t.get("hook_blocks") or [])
    loaded = {p for t in turns for p in t.get("loaded") or []}
    job_type = job.get("type") or {}
    return {
        "viec": job["id"],
        LINKS[0]: job["title"][:140],
        LINKS[1]: ", ".join(job["skills"]) or "không skill nào bật",
        LINKS[2]: "; ".join(graph) or "không có lần chạy đồ thị",
        LINKS[3]: eg.type_name(job_type) + (" (không qua đồ thị nào)" if job_type.get("no_graph") else ""),
        LINKS[4]: f"{len(loaded)} file luật nạp theo thư mục; {kinds['luật chưa nạp']} lần luật chưa nạp",
        LINKS[5]: "; ".join([f"hook {h} chặn {n} lần" for h, n in blocks.items()]
                            + [f"phép kiểm {k}: {n}" for k, n in kinds.items() if k != "luật chưa nạp"])
                  or "không hook nào chặn, phép kiểm file không báo",
        LINKS[6]: f"{len(job['files'])} file ghi, {job['commits']} commit, {job['n_turns']} lượt",
        LINKS[7]: f"{job.get('verdict', '')}: " + "; ".join(s["kind"] for s in job.get("signals", [])),
    }


def build_table(group: dict, jobs: list[dict], runs: dict[str, list[dict]], controls: int = CONTROLS) -> dict:
    """Bảng mắt xích của một nhóm: các ca hỏng, và các việc đạt cùng loại việc để đối chứng."""
    by_id = {j["id"]: j for j in jobs}
    case_jobs = list(dict.fromkeys(c["job"] for c in group["cases"]))
    fails = [link_row(by_id[j], runs) if j in by_id else {"viec": j, "ghi_chu": "hồ sơ cũ, không còn dữ kiện từng mắt xích"}
             for j in case_jobs]
    types = Counter(eg.type_name(by_id[j].get("type")) for j in case_jobs if j in by_id)
    job_type = types.most_common(1)[0][0] if types else ""
    passed = sorted((j for j in jobs if j.get("verdict") == signals.PASS and eg.type_name(j.get("type")) == job_type),
                    key=lambda j: j["started"], reverse=True)[:controls]
    return {"loai_viec": job_type, "mo_ta_ca": [c["text"] for c in group["cases"] if c["text"]][:12],
            "hong": fails, "dat": [link_row(j, runs) for j in passed]}


def _json(out: str | None) -> dict | None:
    found = re.search(r"\{.*\}", out or "", re.DOTALL)
    try:
        data = json.loads(found.group(0)) if found else None
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def parse_cause(out: str | None, has_control: bool, now: str) -> dict | None:
    data = _json(out)
    if not data or data.get("loai") not in CAUSE_KINDS or not str(data.get("nguyen_nhan") or "").strip():
        return None
    link = data.get("mat_xich") if isinstance(data.get("mat_xich"), int) and 1 <= data["mat_xich"] <= 8 else 0
    return {"kind": data["loai"], "link": link, "has_control": has_control and bool(data.get("co_doi_chung")),
            "evidence": str(data.get("bang_chung") or "")[:600], "statement": str(data["nguyen_nhan"])[:400],
            "confirmed": False, "at": now}


def parse_ticket(out: str | None, n_cases: int, now: str) -> dict | None:
    data = _json(out)
    rows = [{"rung": r.get("bac"), "what": str(r.get("lam_gi") or "")[:400], "gain": str(r.get("duoc") or "")[:300],
             "loss": str(r.get("mat") or "")[:300]}
            for r in (data or {}).get("cach_chua") or [] if isinstance(r, dict) and r.get("bac") in LADDER]
    if not rows:
        return None
    rows.sort(key=lambda r: LADDER.index(r["rung"]))
    pick = data.get("khuyen_nghi") if isinstance(data.get("khuyen_nghi"), int) else 0
    return {"status": "chờ", "remedies": rows, "recommended": min(max(pick, 0), len(rows) - 1), "chosen": None,
            "cases_at_draft": n_cases, "at": now}


def _recent_cases(group: dict, now: datetime) -> int:
    since = (now - timedelta(days=RECENT_DAYS)).isoformat()[:10]
    return sum(c["at"][:10] >= since for c in group["cases"])


def plan(ledger: dict, now: datetime, watching: set[str] = frozenset()) -> tuple[list[str], list[str]]:
    """(nhóm cần chẩn đoán, nhóm cần viết phiếu sửa) của tuần này, nhóm nhiều ca gần đây trước.
    Hàng chờ đủ MAX_TICKETS phiếu thì không viết phiếu mới."""
    ranked = sorted(ledger["groups"], key=lambda g: (-_recent_cases(g, now), -len(g["cases"])))
    to_diagnose = [g["id"] for g in ranked if eg.stage(g, watching) == "chờ chẩn đoán"][:MAX_DIAGNOSES]
    pending = sum(eg.stage(g, watching) == "có phiếu sửa chờ quyết" for g in ledger["groups"])
    to_ticket = [g["id"] for g in ranked if eg.stage(g, watching) == "chờ viết phiếu sửa"][:max(0, MAX_TICKETS - pending)]
    return to_diagnose, to_ticket


def call_model(prompt: str) -> str | None:
    try:
        r = subprocess.run(["claude", "-p", "--model", MODEL, "--tools", "Read,Grep,Glob", "--allowedTools", "Read", "Grep", "Glob",
                            "--no-session-persistence"],
                           input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=REPO_ROOT,
                           env={**os.environ, "QNOS_CHECK_REPLY_CHILD": "1"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def run(now: datetime | None = None, call_fn=None, watching: set[str] = frozenset(), dry: bool = False) -> dict:
    now = now or datetime.now(timezone.utc)
    stamp, call_fn = now.isoformat(timespec="seconds"), call_fn or call_model
    ledger, jobs = eg.load(), jobs_mod.load()
    runs = runs_by_session(jobs_mod.load(RUNS_FILE))
    to_diagnose, to_ticket = plan(ledger, now, watching)
    stats = {"can_chan_doan": len(to_diagnose), "can_phieu": len(to_ticket), "chan_doan": 0, "phieu": 0}
    if dry:
        return stats
    groups = {g["id"]: g for g in ledger["groups"]}
    changes: list[tuple[str, dict]] = []              # gom thay đổi, ghi sau khi nạp lại sổ
    for gid in to_diagnose:
        table = build_table(groups[gid], jobs, runs)
        out = call_fn(CAUSE_PROMPT.format(name=groups[gid]["name"], description=groups[gid]["description"],
                                          links="; ".join(LINKS), vault=VAULT_QN_OS,
                                          table=json.dumps(table, ensure_ascii=False, indent=1)))
        cause = parse_cause(out, bool(table["dat"]), stamp)
        if cause:
            changes.append((gid, {"cause": cause}))
            stats["chan_doan"] += 1
    for gid in to_ticket:
        group = groups[gid]
        out = call_fn(TICKET_PROMPT.format(name=group["name"], n=len(group["cases"]), cause=group["cause"]["statement"],
                                           note=group.get("note") or "chưa thử cách chữa nào"))
        ticket = parse_ticket(out, len(group["cases"]), stamp)
        if ticket:
            changes.append((gid, {"ticket": ticket}))
            stats["phieu"] += 1
    ledger = eg.load()                                # gọi model có thể mất nhiều phút: nạp lại rồi mới ghi
    for gid, change in changes:
        ledger = eg.update_group(ledger, gid, **change)
    eg.save(ledger)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="chỉ đếm nhóm đến lượt, không gọi model")
    stats = run(dry=ap.parse_args().dry)
    print(f"{stats['can_chan_doan']} nhóm đến lượt chẩn đoán ({stats['chan_doan']} đã có kết luận) · "
          f"{stats['can_phieu']} nhóm đến lượt viết phiếu sửa ({stats['phieu']} đã viết)")


if __name__ == "__main__":
    main()
