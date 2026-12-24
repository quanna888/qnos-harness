"""Sức khỏe ontology, in khi chạy `make tables`: chạy máy kiểm của vault, so với đêm trước, chỉ nêu điểm đổi.

Máy kiểm nằm trong vault (check_ontology.py, chạy bằng .venv của vault vì cần driver Neo4j); module này chỉ gọi nó,
so kết quả và viết mục báo cáo. Báo cáo tách hai phần vì người xử lý khác nhau: thiết kế và cơ chế sửa ở ontology
hay script, dữ liệu sửa ở nơi nhập. Sổ so sánh ở traces/ontology-health.json, nằm ngoài git.

Chạy:  python3 -m llmops.ontology_health      (in mục báo cáo và ghi sổ như ca đêm)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import TRACES_DIR, VAULT_QN_OS

STATE_FILE = TRACES_DIR / "ontology-health.json"
CHECKER = VAULT_QN_OS / "03 Projects" / "Quản lý TTCN" / "08 System" / "neo4j" / "check_ontology.py"
VAULT_PYTHON = VAULT_QN_OS / ".venv" / "bin" / "python"
TIMEOUT_SECONDS = 300
NEW_CAP = 15  # trần số điểm mới in ra mỗi phần
PARTS = (("design", "Thiết kế và cơ chế vận hành ontology"), ("data", "Dữ liệu"))
SOURCE_LABELS = {"schema": "khai báo ontology", "data": "dữ liệu Grist", "golden": "câu nghiệm thu trên Neo4j"}


def measure_vault() -> dict:
    """{nguồn đo: {error, findings}} từ máy kiểm của vault."""
    r = subprocess.run([str(VAULT_PYTHON), str(CHECKER), "--json"], cwd=CHECKER.parent,
                       capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=TIMEOUT_SECONDS)
    if r.returncode != 0:
        raise RuntimeError(f"máy kiểm ontology thoát mã {r.returncode}: {(r.stderr.strip().splitlines() or ['không output'])[-1]}")
    return json.loads(r.stdout)


def _read_state(path: Path) -> dict:
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        return state if isinstance(state.get("current"), dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _current(report: dict, previous: dict) -> dict:
    """Điểm đang mở theo id; nguồn không đo được thì giữ điểm của lần đo trước, không coi là đã hết."""
    now = {f["id"]: {**f, "source": source} for source, part in report.items() for f in part["findings"]}
    off = {source for source, part in report.items() if part["error"]}
    return {**{k: f for k, f in previous.items() if f["source"] in off}, **now}


def _part_lines(number: int, part: str, title: str, current: dict, previous: dict) -> list[str]:
    mine = {k: f for k, f in current.items() if f["part"] == part}
    new = [f"- **Mới:** {f['text']}" for k, f in mine.items() if k not in previous]
    worse = [f"- **Tăng từ {previous[k]['value']:g} lên {f['value']:g}:** {f['text']}" for k, f in mine.items()
             if k in previous and f["value"] > previous[k]["value"]]
    gone = [f"- **Đã hết:** {f['text']}" for k, f in previous.items() if f["part"] == part and k not in current]
    more = [f"- … còn {len(new) - NEW_CAP} điểm mới nữa"] if len(new) > NEW_CAP else []
    changes = new[:NEW_CAP] + more + worse + gone
    return [f"### {number}. {title}", "", f"Đang mở {len(mine)} điểm.", "",
            *(changes or ["Không có gì đổi so với lần đo trước."]), ""]


def run(now: datetime, state_file: Path = STATE_FILE, measure=measure_vault) -> tuple[list[str], str]:
    """(dòng của mục báo cáo, một câu tóm cho bảng việc đã làm). Chạy lại trong ngày vẫn so với ngày trước."""
    report, state = measure(), _read_state(state_file)
    today = now.strftime("%Y-%m-%d")
    previous = state.get("baseline" if state.get("date") == today else "current", {})
    current = _current(report, previous)
    off = [f"- Không đo được {SOURCE_LABELS.get(source, source)} đêm nay, giữ kết quả lần đo trước: {part['error']}"
           for source, part in report.items() if part["error"]]
    lines = off + ([""] if off else [])
    for number, (part, title) in enumerate(PARTS, 1):
        lines += _part_lines(number, part, title, current, previous)
    state_file.write_text(json.dumps({"date": today, "baseline": previous, "current": current},
                                     ensure_ascii=False, indent=1), encoding="utf-8")
    summary = f"{len(current)} điểm đang mở, {len(current.keys() - previous.keys())} mới"
    return lines, summary + (f", không đo được {len(off)} nguồn" if off else "")


if __name__ == "__main__":
    section, brief = run(datetime.now())
    print("\n".join(section) + brief)
