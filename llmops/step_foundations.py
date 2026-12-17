"""Nạp phép thử căn cứ đúng bước của skill dạng đồ thị AIP.

Skill gọi tên khóa căn cứ ngay trong mô tả bước (luật gọi tên tại nút, kiểm ở
evals/deterministic/test_skill_techniques.py). Tên khóa thôi chưa đủ: phép thử nằm
trong kho `06 Ontology/foundations.md`, và model phải tự đi tra. Module này đọc đồ
thị bước từ SKILL.md, tìm các bước kế tiếp sau bước vừa ghi vết, rồi dựng bản tin
gồm phép thử của mọi khóa được gọi tên ở các bước đó. Hook load_step_foundations.py
đưa bản tin vào ngữ cảnh ngay sau lệnh skill_run_log.py, tức là đúng lúc và đúng chỗ
model sắp làm bước có quyết định.

Hàm thuần, đọc chuỗi; không cần thư viện YAML vì các khối steps viết theo một khuôn
cố định (`  - name:` và `    depends_on: [..]`).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

STEP_HEAD = re.compile(r"^  - name:\s*(\S+)\s*$", re.MULTILINE)
DEPENDS = re.compile(r"^    depends_on:\s*\[(.*?)\]\s*$", re.MULTILINE)
TECHNIQUES = re.compile(r"^techniques:\s*\[(.*?)\]\s*$", re.MULTILINE)
KHO_ROW = re.compile(r"^\|\s*`([a-z0-9-]+)`\s*\|")
LOG_CMD = re.compile(r"skill_run_log\.py\"?\s+(start|step)\b(.*)")
ARG = {"--skill": re.compile(r"--skill\s+(\S+)"), "--run": re.compile(r"--run\s+(\S+)"),
       "--node": re.compile(r"--node\s+(\S+)")}


@dataclass(frozen=True)
class Step:
    name: str
    depends_on: tuple[str, ...]
    text: str


def _steps_section(text: str) -> str:
    body = text.split("```yaml", 1)[1] if "```yaml" in text else ""
    steps = body.split("\nsteps:", 1)[1] if "\nsteps:" in body else ""
    return re.split(r"\n(?:modes|search_shortcuts|integrations|scenarios|anti_patterns):", steps)[0]


def parse_steps(text: str) -> list[Step]:
    section = _steps_section(text)
    heads = list(STEP_HEAD.finditer(section))
    out = []
    for i, h in enumerate(heads):
        block = section[h.start(): heads[i + 1].start() if i + 1 < len(heads) else len(section)]
        m = DEPENDS.search(block)
        deps = tuple(d.strip() for d in m.group(1).split(",") if d.strip()) if m else ()
        out.append(Step(h.group(1), deps, block))
    return out


def skill_keys(text: str) -> list[str]:
    fm = text.split("---", 2)[1] if text.startswith("---") else ""
    m = TECHNIQUES.search(fm)
    return [k.strip() for k in m.group(1).split(",") if k.strip()] if m else []


def keys_named(step: Step, keys: list[str]) -> list[str]:
    return [k for k in keys if re.search(rf"(?<![\w-]){re.escape(k)}(?![\w-])", step.text)]


def first_step(steps: list[Step]) -> str | None:
    return steps[0].name if steps else None


def next_steps(steps: list[Step], done: str) -> list[Step]:
    return [s for s in steps if done in s.depends_on]


def kho_tests(kho_text: str) -> dict[str, tuple[str, str, str]]:
    """{khóa: (tên, phép thử, trạng thái)} từ bảng kho căn cứ."""
    out = {}
    for ln in kho_text.splitlines():
        m = KHO_ROW.match(ln)
        if not m:
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) >= 6:
            # đếm từ phải: ô Nguồn có thể chứa dấu | làm tách dư ô ở giữa
            out[m.group(1)] = (cells[1], cells[-3].strip('"“” '), cells[-1].strip("` ").lower())
    return out


def render_for_done(skill: str, skill_text: str, done: str,
                    kho: dict[str, tuple[str, str, str]]) -> tuple[str, list[tuple[str, str]]]:
    """Bản tin phép thử cho các bước kế tiếp sau `done`; rỗng nếu không có khóa nào."""
    steps = parse_steps(skill_text)
    keys = skill_keys(skill_text)
    lines, delivered = [], []
    for s in next_steps(steps, done):
        for k in keys_named(s, keys):
            if k not in kho:
                continue
            name, test, status = kho[k]
            tag = " (nháp)" if "nháp" in status else ""
            lines.append(f"- Bước `{s.name}`, căn cứ `{k}` {name}{tag}: {test}")
            delivered.append((s.name, k))
    if not lines:
        return "", []
    msg = (f"[qnos-harness] Phép thử căn cứ cho bước kế tiếp của skill {skill}. "
           "Áp từng phép thử vào đúng bước đó, rồi ghi một dòng chứng vào mục Căn cứ "
           "của sản phẩm: phép thử đã đổi gì, ở mục nào.\n" + "\n".join(lines))
    return msg, delivered


def parse_log_command(cmd: str) -> tuple[str, str, str | None] | None:
    """("start", skill, None) hoặc ("step", run_id, node); lệnh khác → None."""
    m = LOG_CMD.search(cmd or "")
    if not m:
        return None
    kind, rest = m.group(1), m.group(2)
    if kind == "start":
        sk = ARG["--skill"].search(rest)
        return ("start", sk.group(1), None) if sk else None
    run, node = ARG["--run"].search(rest), ARG["--node"].search(rest)
    if re.search(r"--status\s+fail\b", rest):
        return None  # bước hỏng thì chưa sang bước kế
    return ("step", run.group(1), node.group(1)) if run and node else None


def skill_of_run(run_id: str, runs_file: Path) -> str | None:
    try:
        lines = runs_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for ln in reversed(lines):
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if r.get("event") == "start" and r.get("run_id") == run_id:
            return r.get("skill")
    return None
