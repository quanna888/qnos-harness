"""Ca đêm: nhịp chạy của khối llmops. Đêm máy chạy lặng, tuần Giám đốc quyết, còn lại chạy khi cần.

Mỗi đêm (không sinh báo cáo):
  1. dựng sổ từ vựng cho máy soát văn
  2. gom hồ sơ việc từ transcript, cho model rẻ phán các bước nối mới      llmops/jobs.py
  3. gắn tín hiệu và kết luận cho từng việc                                llmops/signals.py
  4. xếp loại việc, đưa ca hỏng đã xác nhận vào sổ nhóm lỗi               llmops/error_groups.py
  5. đếm tác dụng của các bản sửa đang theo dõi                            llmops/fixes.py
  6. chưng sổ bài học vào kho lời dặn; gieo sổ dấu chuẩn cho file (C) mới
Mỗi tuần (lần chạy đầu của tuần): chẩn đoán nhóm lỗi đủ ca, viết phiếu sửa trong trần hàng chờ
(llmops/diagnosis.py, model mạnh chỉ chạy ở nhịp này), rồi dựng trang phiếu tuần
(llmops/weekly_sheet.py).
Khi cần: `python3 -m llmops.night_shift --tables` in bảng điểm skill, bảng điểm luật, điểm mù,
sức khỏe ontology và thang đo trưởng thành.

Ca đêm ghi một dòng trạng thái vào traces/llmops-status.json; hook chạy bù ca đêm in dòng đó
lúc mở phiên, chỉ khi có cờ đỏ hoặc có mục chờ Giám đốc. Cờ đỏ gồm ba loại: một bước của ca
đêm hỏng, vi phạm vùng cấm hoặc bảo mật trong 24 giờ, tỉ lệ đạt của một loại việc tụt sau lần
phát hành gần nhất.

Dấu traces/night-shift-marker.json ghi ngay khi bắt đầu, nên hai tiến trình không chạy trùng;
cùng ngày chạy lại thì thoát sớm trừ khi có --force. Công tắc QNOS_NIGHT_LLM=0 tắt mọi lần gọi model.

Chạy:  python3 -m llmops.night_shift [--force] [--weekly] [--tables]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gates import lint_prose
from llmops.config import GLOSSARY_FILE, REPO_ROOT, TRACES_DIR, VAULT_QN_OS

MARKER_FILE = TRACES_DIR / "night-shift-marker.json"
STATUS_FILE = TRACES_DIR / "llmops-status.json"
SECURITY_WINDOW_HOURS = 24


# ---------------------------------------------------------------- hàm thuần

def should_run(now: datetime, marker: dict | None) -> bool:
    """Hôm nay đã chạy thì thôi; dấu hỏng hay thiếu thì coi như chưa chạy."""
    if not isinstance(marker, dict):
        return True
    return marker.get("date") != now.strftime("%Y-%m-%d")


def weekly_due(now: datetime, items: dict | None) -> bool:
    """Trang phiếu tuần của tuần này chưa dựng."""
    from llmops import weekly_sheet
    return not isinstance(items, dict) or items.get("sheet") != weekly_sheet.sheet_id(now)


def security_flags(turns: list[dict], now: datetime) -> list[str]:
    """Vi phạm vùng cấm hoặc bảo mật của các lượt trong 24 giờ gần nhất."""
    since = (now.astimezone(timezone.utc) - timedelta(hours=SECURITY_WINDOW_HOURS)).isoformat()[:19]
    found = [f"lượt {t.get('job', '?')}#{t.get('seq', '?')} vi phạm bảo mật: {str(v.get('detail', ''))[:100]}"
             for t in turns if t.get("at", "")[:19] >= since
             for v in t.get("violations") or [] if v.get("kind") == "bảo mật"]
    return list(dict.fromkeys(found))                 # một lượt lặp cùng một vi phạm chỉ báo một dòng


def step_flags(steps: dict[str, str]) -> list[str]:
    return [f"ca đêm hỏng ở bước {name}: {result[:120]}" for name, result in steps.items()
            if result.startswith("lỗi") or (result.startswith("exit ") and not result.startswith("exit 0"))]


# ---------------------------------------------------------------- các bước chạy

def _chay_module(mod_args: list[str]) -> str:
    r = subprocess.run([sys.executable, "-m", *mod_args], cwd=REPO_ROOT, env={**os.environ},
                       capture_output=True, text=True, timeout=1800)
    tail = (r.stdout + r.stderr).strip().splitlines()
    return f"exit {r.returncode} — {tail[-1][:160] if tail else 'không output'}"


def _step(steps: dict[str, str], name: str, fn) -> object:
    """Chạy một bước; bước hỏng ghi lỗi vào `steps` và không làm sập cả ca."""
    try:
        out = fn()
    except Exception as e:  # noqa: BLE001 — mọi lỗi của một bước đều phải thành cờ đỏ, không dừng ca
        steps[name] = f"lỗi: {type(e).__name__}: {e}"
        return None
    steps[name] = out if isinstance(out, str) else "xong"
    return out


def _build_glossary() -> str:
    names = lint_prose.build_glossary(VAULT_QN_OS)
    lint_prose.save_glossary(GLOSSARY_FILE, names)
    return f"{len(names)} từ"


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def run_night(now: datetime, llm: bool, weekly: bool) -> tuple[dict[str, str], list[str], str]:
    """Chạy các bước của đêm (và của tuần khi `weekly`). Trả (kết quả từng bước, cờ đỏ, dòng trạng thái)."""
    from llmops import diagnosis, error_groups, fixes, jobs, signals, weekly_sheet
    steps: dict[str, str] = {}
    _step(steps, "dựng sổ từ vựng", _build_glossary)
    _step(steps, "gom hồ sơ việc", lambda: "{viec} việc dựng lại từ {phien} phiên, {buoc_chua_phan} bước nối chưa phán".format(
        **jobs.build(judge=llm)[1]))
    _step(steps, "gắn tín hiệu và kết luận", lambda: f"{len(signals.run())} việc")
    _step(steps, "xếp loại việc và nhóm lỗi", lambda: "{ca_moi} ca mới, {vao_nhom} vào nhóm, {chua_xep} chưa xếp".format(
        **error_groups.run(llm)))
    concluded = _step(steps, "đếm tác dụng bản sửa", lambda: fixes.run(now.astimezone(timezone.utc))) or []
    steps["đếm tác dụng bản sửa"] = steps["đếm tác dụng bản sửa"] if steps["đếm tác dụng bản sửa"].startswith("lỗi") \
        else f"{len(concluded)} bản sửa vừa có kết luận"
    _step(steps, "chưng sổ bài học vào kho lời dặn", lambda: _chay_module(["llmops.learning_loop", "--distill"]))
    _step(steps, "gieo sổ dấu chuẩn", lambda: _chay_module(["llmops.standard_ledger", "--seed"]))
    if weekly:
        if llm:
            _step(steps, "chẩn đoán nhóm lỗi và viết phiếu sửa", lambda: "{chan_doan} chẩn đoán, {phieu} phiếu sửa".format(
                **diagnosis.run(now.astimezone(timezone.utc), watching=fixes.watching(fixes.load()))))
        _step(steps, "dựng trang phiếu tuần", lambda: f"{len(weekly_sheet.build(now.astimezone(timezone.utc))['items'])} mục")

    all_jobs = jobs.load()
    releases = jobs.load_releases()
    red_flags = step_flags(steps) + security_flags(jobs.turn_rows(all_jobs), now) \
        + (fixes.pass_rate_drops(all_jobs, releases[-1]["at"]) if releases else []) \
        + ([] if shutil.which("claude") or not llm else ["không tìm thấy lệnh claude: các bước gọi model đã không chạy"])
    items = _read_json(weekly_sheet.ITEM_FILE) or {"sheet": weekly_sheet.sheet_id(now), "items": []}
    return steps, red_flags, weekly_sheet.status_line(items, red_flags)


def print_tables(now: datetime) -> None:
    """Năm bảng chạy khi cần: không in định kỳ, Claude chạy khi Giám đốc hỏi hoặc trước một đợt dọn harness."""
    from llmops import blind_spots, maturity_scale, ontology_health, rule_scorecard, skill_scorecard
    sections = [("Bảng điểm từng skill", lambda: skill_scorecard.run(now)[0]),
                ("Bảng điểm từng file luật", lambda: rule_scorecard.run(now)[0]),
                ("Thang đo trưởng thành harness", lambda: maturity_scale.run(now)[1]),
                ("Sức khỏe ontology", lambda: ontology_health.run(now)[0]),
                ("Điểm mù", lambda: blind_spots.scan(now))]
    for title, fn in sections:
        print(f"\n## {title}\n")
        try:
            print("\n".join(fn()) or "không có dòng nào")
        except Exception as e:  # noqa: BLE001 — một bảng hỏng không được chặn các bảng còn lại
            print(f"lỗi: {type(e).__name__}: {e}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="ép chạy lại trong cùng ngày")
    ap.add_argument("--weekly", action="store_true", help="ép chạy cả nhịp tuần (chẩn đoán, phiếu sửa, trang phiếu tuần)")
    ap.add_argument("--tables", action="store_true", help="chỉ in năm bảng chạy khi cần, không chạy ca đêm")
    args = ap.parse_args()
    now = datetime.now()
    if args.tables:
        print_tables(now)
        return
    marker = _read_json(MARKER_FILE)
    if not args.force and not should_run(now, marker):
        print(f"ca đêm {marker.get('date')} đã chạy — bỏ qua (dùng --force để ép)")
        return
    # Dấu ghi TRƯỚC việc nặng: hai tiến trình cùng kích thì tiến trình sau thấy dấu và thoát.
    TRACES_DIR.mkdir(exist_ok=True)
    stamp = {"date": now.strftime("%Y-%m-%d"), "at": now.isoformat(timespec="seconds")}
    MARKER_FILE.write_text(json.dumps({**stamp, "status": "dang_chay"}, ensure_ascii=False), encoding="utf-8")

    from llmops import weekly_sheet
    llm = os.environ.get("QNOS_NIGHT_LLM", "1") != "0"
    weekly = args.weekly or weekly_due(now, _read_json(weekly_sheet.ITEM_FILE))
    steps, red_flags, line = run_night(now, llm, weekly)
    STATUS_FILE.write_text(json.dumps({**stamp, "line": line, "red_flags": red_flags}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    MARKER_FILE.write_text(json.dumps({**stamp, "status": "xong", "steps": steps, "weekly": weekly},
                                      ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ ca đêm xong — {len(red_flags)} cờ đỏ" + (f" — {line}" if line else ""))


if __name__ == "__main__":
    main()
