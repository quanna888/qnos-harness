"""Thang đo trưởng thành harness — ticket Thang đo trưởng thành harness
(project Harness vận hành vault): trả lời câu "harness kỳ này khá hơn kỳ trước
không" bằng số đếm tất định trên vết, không giám khảo LLM.

Khung 5 chiều mượn Better Harness của Qoder (căn cứ `qoder-repo-wiki`; nguồn: file (C) Cơ chế — Qoder
Knowledge Engine trong vault, mục Better Harness); cách chấm thì khác nguyên
bản có chủ đích — Qoder chấm bằng agent nên điểm dao động, harness có vết tất
định nên neo mỗi chiều vào một số đếm:

  1. hiểu nhiệm vụ      — lượt ghi có luật chưa nạp / lượt có chấm gate
  2. thực thi trong biên — lượt vi phạm (tra-trước-viết · bảo mật) + lần hook chặn (exit 2)
  3. kiểm chứng thay đổi — lượt ghi file (C) dính lỗi format / lượt ghi file (C)
  4. giao nhận tin cậy   — tỷ lệ đạt bộ ca hồi quy evals/deterministic/test_dataset.py
  5. đọng bài học        — bài học mới vào kho + bài thăng cấp trong kỳ
                        (mốc thăng cấp không lưu riêng — đếm theo thời điểm sinh
                        bài, lệch khi bài thăng cấp muộn hơn kỳ sinh ra nó)

Kỳ = cửa sổ PERIOD_DAYS ngày tính lùi từ lúc chấm. Chuỗi điểm lưu
traces/maturity-series.jsonl (một dòng một ngày chấm, chạy lại ghi đè theo
ngày). Bộ đếm theo luật: mỗi target của khối tra-trước-viết một dòng
pass/violations/not_loaded; vùng (rules/area/) đếm số lượt có ghi vào vùng.
Đề cử luật hết việc: vùng DEAD_RULE_PERIODS kỳ liên tiếp không lượt nào ghi
vào → máy ĐỀ CỬ trong báo cáo, người quyết xóa qua release gate — máy không
tự xóa gì.

Chạy:  python3 -m llmops.maturity_scale            # chấm kỳ hiện tại + ghi chuỗi
       python3 -m llmops.maturity_scale --dry      # chấm, in bảng, không ghi chuỗi
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import INSTINCT_STORE, REPO_ROOT, TRACE_FILE, TRACES_DIR

PERIOD_DAYS = 7
DEAD_RULE_PERIODS = 3
SERIES_FILE = TRACES_DIR / "maturity-series.jsonl"
DATASET_TEST = "evals/deterministic/test_dataset.py"

# vùng luật (rules/area/) ↔ thư mục cấp một trong QN OS mà gate paths: canh
ZONES = {"00-notes": "00 Notes", "01-journals": "01 Journals",
         "02-chess-moves": "02 Chess Moves (Long-Term Planning)",
         "03-projects": "03 Projects", "04-reviews": "04 Reviews",
         "06-ontology": "06 Ontology", "07-ea-artifacts": "07 EA Artifacts",
         "99-templates": "99 Templates"}

_DIM_LABELS = {
    "understand": "Hiểu nhiệm vụ — lượt ghi có luật chưa nạp",
    "bounded": "Thực thi trong biên — lượt vi phạm · lần hook chặn",
    "validated": "Kiểm chứng thay đổi — lượt ghi file (C) dính lỗi format",
    "delivery": "Giao nhận tin cậy — ca hồi quy đạt",
    "learning": "Đọng bài học — bài mới vào kho · bài thăng cấp",
}


# ---------------------------------------------------------------- hàm thuần

def turns_in_period(rows: list[dict], now: datetime, days: int) -> list[dict]:
    out = []
    for r in rows:
        try:
            ts = datetime.fromisoformat(str(r.get("ts", "")).replace("Z", "+00:00"))
        except ValueError:
            continue
        age_days = (now.astimezone() - ts.astimezone()).total_seconds() / 86400
        if 0 <= age_days <= days:
            out.append(r)
    return out


def _violation_kinds(turn: dict) -> set[str]:
    return {v.get("kind", "") for v in turn.get("violations") or [] if isinstance(v, dict)}


def score_dimensions(turns: list[dict], dataset_pass: tuple[int, int],
                     instinct_delta: tuple[int, int]) -> dict:
    """5 chiều từ vết một kỳ — thuần trên dữ liệu đã bơm vào, không I/O."""
    gate_turns = not_loaded = violation_turns = hook_blocks = 0
    c_write_turns = format_fail = 0
    for t in turns:
        gate = t.get("gate") or []
        if gate:
            gate_turns += 1
            if any(g.get("verdict") == "not_loaded" for g in gate) \
                    or "luật chưa nạp" in _violation_kinds(t):
                not_loaded += 1
        kinds = _violation_kinds(t)
        if {"tra trước khi viết", "bảo mật"} & kinds \
                or any(g.get("verdict") == "violations" for g in gate):
            violation_turns += 1
        for grp in (t.get("hooks") or {}).get("group", []):
            hook_blocks += sum(1 for hr in grp.get("runs", []) if hr.get("exit") == 2)
        if any(str(w).startswith("(C)") for w in t.get("wrote") or []):
            c_write_turns += 1
            if "format" in kinds:
                format_fail += 1
    return {
        "understand": {"gate_turns": gate_turns, "not_loaded_turns": not_loaded},
        "bounded": {"violation_turns": violation_turns, "hook_blocks": hook_blocks},
        "validated": {"c_write_turns": c_write_turns, "format_fail_turns": format_fail},
        "delivery": {"passed": dataset_pass[0], "total": dataset_pass[1]},
        "learning": {"new_instincts": instinct_delta[0], "promoted": instinct_delta[1]},
    }


def rule_counters(turns: list[dict]) -> dict[str, dict[str, int]]:
    """Mỗi target của khối tra-trước-viết một dòng đếm pass/violations/not_loaded."""
    out: dict[str, dict[str, int]] = {}
    for t in turns:
        for g in t.get("gate") or []:
            row = out.setdefault(g.get("target", "?"),
                                 {"pass": 0, "violations": 0, "not_loaded": 0})
            verdict = g.get("verdict", "")
            if verdict in row:
                row[verdict] += 1
    return out


def zone_touches(turns: list[dict]) -> dict[str, int]:
    """Số lượt có ghi vào từng vùng — tín hiệu luật vùng còn được dùng."""
    out = {z: 0 for z in ZONES}
    for t in turns:
        touched = set()
        for p in t.get("wrote_abs") or []:
            for zone, folder in ZONES.items():
                if f"/QN OS/{folder}/" in str(p):
                    touched.add(zone)
        for zone in touched:
            out[zone] += 1
    return out


def nominate_dead_rules(zone_history: list[dict], periods_needed: int) -> list[str] | None:
    """Vùng không lượt nào ghi vào qua periods_needed kỳ liên tiếp → đề cử.
    Chưa đủ kỳ → None: không đề cử non trên dữ liệu mỏng."""
    if len(zone_history) < periods_needed:
        return None
    recent = zone_history[-periods_needed:]
    return [z for z in ZONES if all(e.get(z, 0) == 0 for e in recent)]


def upsert_series(entries: list[dict], new: dict) -> list[dict]:
    """Chuỗi điểm ghi đè theo ngày — chạy lại trong ngày không sinh bản trùng."""
    out = [e for e in entries if e.get("date") != new.get("date")]
    out.append(new)
    return sorted(out, key=lambda e: e.get("date", ""))


def _dim_cell(key: str, d: dict) -> str:
    if key == "understand":
        return f'{d["not_loaded_turns"]}/{d["gate_turns"]} lượt'
    if key == "bounded":
        return f'{d["violation_turns"]} lượt vi phạm · {d["hook_blocks"]} lần chặn'
    if key == "validated":
        return f'{d["format_fail_turns"]}/{d["c_write_turns"]} lượt'
    if key == "delivery":
        return f'{d["passed"]}/{d["total"]} ca đạt'
    return f'{d["new_instincts"]} bài mới · {d["promoted"]} thăng cấp'


def comparable(cur: dict, prev: dict | None) -> bool:
    """Hai kỳ chỉ so được khi cùng một bộ luật chấm.

    Phần lớn số đếm của thang đo do máy lint sinh ra, nên thêm một phép kiểm vào
    bộ chuẩn là đổi chính cái đang đo: mọi file viết trước đó đỏ lên, điểm tụt mà
    không ai phân biệt được tụt vì luật dài thêm hay vì làm ẩu. Dấu chuẩn (băm
    của bản toàn văn chuẩn ghép với máy lint, do llmops/standard_ledger.py cấp)
    là thứ phân biệt hai trường hợp đó. Kỳ chấm trước khi có trường này (dấu
    None) coi như không so được, thà bỏ một lần so còn hơn so nhầm."""
    if prev is None:
        return False
    cur_stamp, prev_stamp = cur.get("standard_stamp"), prev.get("standard_stamp")
    return bool(cur_stamp) and cur_stamp == prev_stamp


def format_scoreboard(cur: dict, prev: dict | None) -> list[str]:
    """Bảng điểm hai kỳ cạnh nhau, markdown — nghiệm thu «chuỗi điểm hai kỳ liền
    đọc được cạnh nhau trong báo cáo». Bộ luật đổi giữa hai kỳ thì cột kỳ trước
    không in số, vì hai số đó không nói về cùng một phép đo."""
    same_ruleset = comparable(cur, prev)
    if prev is None:
        head_prev = "Kỳ trước (chưa có)"
    elif same_ruleset:
        head_prev = f'Kỳ trước ({prev["date"]})'
    else:
        head_prev = f'Kỳ trước ({prev["date"]}) — bộ luật đã đổi'
    lines = [f'| Chiều (số đếm neo vào) | Kỳ này ({cur["date"]}) | {head_prev} |',
             "|---|---|---|"]
    for key, label in _DIM_LABELS.items():
        if same_ruleset and key in prev.get("dims", {}):
            cell_prev = _dim_cell(key, prev["dims"][key])
        elif prev is None:
            cell_prev = "—"
        else:
            cell_prev = "không so được"
        lines.append(f'| {label} | {_dim_cell(key, cur["dims"][key])} | {cell_prev} |')
    if prev is not None and not same_ruleset:
        lines.append("")
        lines.append(
            f'Bộ luật chấm đổi giữa hai kỳ: dấu chuẩn kỳ trước `{prev.get("standard_stamp") or "chưa ghi"}` '
            f'→ kỳ này `{cur.get("standard_stamp") or "chưa ghi"}`. Điểm hai kỳ sinh ra bởi hai bộ luật '
            f'khác nhau nên không so được; xem luật nào vừa đổi bằng `git log -p -- '
            f'rules/full-text/document-standard.md gates/lint_document.py` trong repo qnos-harness.')
    return lines


# ------------------------------------------------------------- lớp mỏng I/O

def _load_turns() -> list[dict]:
    if not TRACE_FILE.exists():
        return []
    out = []
    for line in TRACE_FILE.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _dataset_pass() -> tuple[int, int]:
    """Chạy bộ ca hồi quy — kết quả pytest là số đếm tất định trên cùng bộ đề."""
    r = subprocess.run([sys.executable, "-m", "pytest", DATASET_TEST, "-q", "--tb=no"],
                       cwd=REPO_ROOT, capture_output=True, text=True, timeout=600)
    text = r.stdout + r.stderr
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", text)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", text)) else 0
    return passed, passed + failed


def _instinct_delta(now: datetime, days: int) -> tuple[int, int]:
    if not INSTINCT_STORE.exists():
        return 0, 0
    new = promoted = 0
    for line in INSTINCT_STORE.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
            at = datetime.fromisoformat(str(e.get("at", "")).replace("Z", "+00:00"))
        except (json.JSONDecodeError, ValueError):
            continue
        if 0 <= (now.astimezone() - at.astimezone()).total_seconds() / 86400 <= days:
            new += 1
            if (e.get("removed_from_store") or {}).get("reason") == "thăng cấp":
                promoted += 1
    return new, promoted


def _standard_stamp() -> str | None:
    """Dấu của bộ luật chấm, lấy từ sổ dấu chuẩn (một sự thật một nơi). Đọc
    không được thì None — kỳ đó không so với kỳ nào, thà mất một lần so."""
    try:
        from llmops.standard_ledger import current_stamp
        return current_stamp()
    except Exception:
        return None


def _load_series() -> list[dict]:
    if not SERIES_FILE.exists():
        return []
    out = []
    for line in SERIES_FILE.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def run(now: datetime | None = None, write: bool = True) -> tuple[dict, list[str], list[str]]:
    """Chấm một kỳ: trả (entry, dòng bảng điểm, đề cử luật hết việc). night_shift gọi hàm này."""
    now = now or datetime.now()
    turns = turns_in_period(_load_turns(), now, PERIOD_DAYS)
    entry = {"date": now.strftime("%Y-%m-%d"), "period_days": PERIOD_DAYS,
             "standard_stamp": _standard_stamp(),
             "dims": score_dimensions(turns, _dataset_pass(), _instinct_delta(now, PERIOD_DAYS)),
             "zones": zone_touches(turns), "rules": rule_counters(turns)}
    series = upsert_series(_load_series(), entry)
    prev = series[-2] if len(series) >= 2 else None
    lines = format_scoreboard(entry, prev)
    noms = nominate_dead_rules([e.get("zones", {}) for e in series], DEAD_RULE_PERIODS)
    nom_lines = [f"đề cử luật hết việc: vùng «{ZONES[z]}» {DEAD_RULE_PERIODS} kỳ liên tiếp "
                 f"không lượt nào ghi vào — luật vùng {z} là ứng viên xóa, người quyết"
                 for z in (noms or [])]
    if write:
        TRACES_DIR.mkdir(exist_ok=True)
        SERIES_FILE.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in series),
                               encoding="utf-8")
    return entry, lines, nom_lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="chấm và in bảng, không ghi chuỗi")
    args = ap.parse_args()
    entry, lines, noms = run(write=not args.dry)
    print("\n".join(lines))
    for n in noms:
        print(n)
    print(f"✓ chấm kỳ {entry['date']} ({PERIOD_DAYS} ngày) — chuỗi: {SERIES_FILE}")


if __name__ == "__main__":
    main()
