"""Sinh cẩm nang harness: một trang HTML cho người vận hành xem hiện trạng của kho.

Mọi thứ trên trang đọc từ mã và tài liệu thiết kế trong kho (docs/architecture.md, skills/,
agents/, manifests/hooks.json, rules/, Makefile); không có danh sách chép tay. Trang không dùng
để phát triển harness: tài liệu cho việc đó là docs/architecture.md và README của từng khối.

Chạy: python3 tools/gen_handbook.py [--out dashboard/handbook.html]
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from llmops.step_foundations import parse_steps  # noqa: E402

TEMPLATE = Path(__file__).with_name("handbook_template.html")
DATA_SLOT = "/*__DATA__*/null"
TRIGGER_START = re.compile(r"(?:Dùng khi|Trigger khi|Use khi|Use when|khi user nói)")
TRIGGER_STOP = re.compile(r"(?:KHÔNG dùng|Không dùng|Do NOT|NOT for)")
# Nút chờ Giám đốc: mô tả có câu mở bằng "Điểm dừng", "Điểm chờ" hoặc "Hỏi một câu", hoặc tên nút
# là approve-* hay director-review. Chữ thường giữa câu ("ghi vết ở điểm dừng") không tính.
STOP_TEXT = re.compile(r"(?:^|[.!?]\s+)(?:Điểm (?:dừng|chờ)|Hỏi (?:Giám đốc )?một câu)")
STOP_NAME = re.compile(r"^(?:approve-.+|director-review)$")
FLOW_BLOCKS = re.compile(r"\s+((?:[a-z]+/,?\s*)+)$")


def frontmatter(text: str) -> dict[str, str]:
    """Đọc khối đầu file; dòng thụt vào được nối vào khóa đứng trước nó."""
    head = text.split("---", 2)[1] if text.startswith("---") else ""
    out: dict[str, str] = {}
    key = None
    for line in head.splitlines():
        if line[:1] not in (" ", "\t", "") and ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            out[key] = value[1:-1] if len(value) > 1 and value[0] == value[-1] == '"' else value
        elif key and line.strip():
            out[key] = (out[key].lstrip(">|") + " " + line.strip()).strip()
    return out


def first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]


def trigger_phrases(description: str) -> list[str]:
    start = TRIGGER_START.search(description)
    if not start:
        return []
    tail = description[start.end():]
    stop = TRIGGER_STOP.search(tail)
    return re.findall(r'"([^"]+)"', tail[:stop.start()] if stop else tail)


def make_commands(makefile: str) -> list[dict]:
    variables = dict(re.findall(r"^([A-Z_]+)\s*=\s*(.+)$", makefile, re.MULTILINE))
    rows = re.findall(r"^([a-z][\w-]*):[^#\n]*##\s*(.+)$", makefile, re.MULTILINE)
    fill = lambda text: re.sub(r"\$\(([A-Z_]+)\)", lambda m: variables.get(m.group(1), m.group(0)), text)  # noqa: E731
    return [{"name": name, "what": fill(what.strip())} for name, what in rows]


def step_kind(block: str, description: str, name: str = "") -> str:
    if STOP_TEXT.search(description) or STOP_NAME.match(name):
        return "stop"
    return "script" if re.search(r"^    script:", block, re.MULTILINE) else "judgment"


def step_description(block: str) -> str:
    folded = re.search(r"^    description:\s*[>|]?\s*\n((?:      .*\n?|\s*\n)+)", block, re.MULTILINE)
    if folded:
        return " ".join(folded.group(1).split())
    inline = re.search(r"^    description:\s*(\S.*)$", block, re.MULTILINE)
    return inline.group(1).strip().strip('"') if inline else ""


def markdown_table(md: str, first_header: str) -> list[dict]:
    lines = md.splitlines()
    for i, line in enumerate(lines):
        if not line.startswith(f"| {first_header} |"):
            continue
        headers = [c.strip() for c in line.strip().strip("|").split("|")]
        rows = []
        for row in lines[i + 2:]:
            if not row.startswith("|"):
                break
            rows.append(dict(zip(headers, (c.strip() for c in row.strip().strip("|").split("|")))))
        return rows
    return []


def flow_phases(block: str) -> list[dict]:
    phases = []
    for part in re.split(r"\n\s*\n", block.strip()):
        title, _, rest = part.partition("\n")
        steps = []
        for item in rest.split("→")[1:]:
            blocks: list[str] = []
            words = []
            for line in item.splitlines():
                m = FLOW_BLOCKS.search(line)
                if m:
                    blocks += re.findall(r"([a-z]+)/", m.group(1))
                    line = line[:m.start()]
                words.append(line.strip())
            steps.append({"text": " ".join(w for w in words if w), "blocks": blocks})
        phases.append({"title": title.strip(), "steps": steps})
    return phases


def _skill_activities(claude_md: str) -> dict[str, str]:
    out = {}
    for row in markdown_table(claude_md, "Hoạt động"):
        for name in re.findall(r"`([a-z][a-z-]+)`", row.get("Skill đang dùng", "")):
            out[name] = row["Hoạt động"].split(" (")[0]
    return out


def _skills(repo: Path) -> list[dict]:
    activities = _skill_activities((repo / "CLAUDE.md").read_text(encoding="utf-8"))
    rows = []
    for f in sorted((repo / "skills").glob("*/SKILL.md")):
        text = f.read_text(encoding="utf-8")
        desc = frontmatter(text).get("description", "")
        steps = [{"name": s.name, "depends_on": list(s.depends_on),
                  "kind": step_kind(s.text, step_description(s.text), s.name),
                  "description": step_description(s.text)} for s in parse_steps(text)]
        rows.append({"name": f.parent.name, "activity": activities.get(f.parent.name, "Công cụ hỗ trợ"),
                     "summary": first_sentence(desc), "triggers": trigger_phrases(desc), "steps": steps,
                     "design_doc": (f.parent / "source" / "README.md").exists()})
    return rows


def _docstring_line(path: Path) -> str:
    try:
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
    except SyntaxError as err:
        sys.stderr.write(f"gen_handbook: không đọc được chú thích đầu file {path.name}: {err}\n")
        return ""
    return first_sentence(" ".join(doc.split("\n\n")[0].split()))


def _hooks(repo: Path) -> list[dict]:
    hooks = json.loads((repo / "manifests" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    return [{"id": h["id"], "event": h["event"], "matcher": h.get("matcher", ""),
             "what": _docstring_line(repo / "hooks" / h["script"])} for h in hooks]


def _agents(repo: Path) -> list[dict]:
    rows = []
    for f in sorted((repo / "agents").glob("*.md")):
        fm = frontmatter(f.read_text(encoding="utf-8"))
        if "name" in fm:
            rows.append({"name": fm["name"], "summary": first_sentence(fm.get("description", "")),
                         "tools": fm.get("tools", ""),
                         "writes_to": re.findall(r'"([^"]+)"', fm.get("writes_to", ""))})
    return rows


def _rules(repo: Path) -> list[dict]:
    rows = []
    for f in sorted((repo / "rules").rglob("*.md")):
        text = f.read_text(encoding="utf-8")
        title = re.search(r"^# (.+)$", text, re.MULTILINE)
        rows.append({"file": str(f.relative_to(repo / "rules")), "group": f.relative_to(repo / "rules").parts[0],
                     "what": frontmatter(text).get("objective") or (title.group(1) if title else "")})
    return rows


def _workflows(repo: Path) -> list[dict]:
    rows = []
    for f in sorted((repo / "skills" / "run-workflow" / "workflows").glob("*.yaml")):
        text = f.read_text(encoding="utf-8")
        get = lambda key: (re.search(rf"^{key}:\s*(.+)$", text, re.MULTILINE) or [None, ""])[1]  # noqa: E731
        steps = [{"skill": s, "mode": m or ""} for s, m in
                 re.findall(r"^  - skill:\s*(\S+)(?:\n    mode:\s*(\S+))?", text, re.MULTILINE)]
        rows.append({"name": get("name"), "what": get("description"),
                     "triggers": re.findall(r'"([^"]+)"', get("triggers")), "steps": steps})
    return rows


def _blocks(repo: Path, arch: str) -> list[dict]:
    rows = []
    for row in markdown_table(arch, "Khối"):
        dirs = re.findall(r"`([a-z]+)/`", row["Khối"])
        modules = [{"name": p.name, "what": _docstring_line(p)}
                   for d in dirs for p in sorted((repo / d).glob("*.py")) if p.name != "__init__.py"]
        rows.append({"name": row["Khối"].replace("`", ""), "dirs": dirs, "what": row["Trách nhiệm"],
                     "doc": row["Tài liệu thiết kế"].replace("`", ""), "modules": modules})
    return rows


def _commit(repo: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as err:
        sys.stderr.write(f"gen_handbook: không lấy được mã commit, trang sẽ không ghi commit: {err}\n")
        return ""


def collect(repo: Path) -> dict:
    arch = (repo / "docs" / "architecture.md").read_text(encoding="utf-8")
    code_block = re.search(r"```\n(.*?)```", arch, re.DOTALL)
    return {
        "generated": date.today().isoformat(), "commit": _commit(repo),
        "purpose": (re.search(r"## Harness để làm gì\n\n(.+)", arch) or [None, ""])[1],
        "attributes": markdown_table(arch, "Thuộc tính"),
        "principles": [{"title": t, "text": x} for t, x in
                       re.findall(r"^\d+\. \*\*(.+?)\*\*\s*(.+)$", arch, re.MULTILINE)],
        "blocks": _blocks(repo, arch),
        "flow": flow_phases(code_block.group(1)) if code_block else [],
        "faces": markdown_table(arch, "Mặt"),
        "mechanisms": markdown_table(arch, "Cơ chế"),
        "common_rules": [{"title": t, "text": x} for t, x in
                         re.findall(r"^- \*\*(.+?)\*\*\s*(.+)$", arch, re.MULTILINE)],
        "skills": _skills(repo), "hooks": _hooks(repo), "agents": _agents(repo), "rules": _rules(repo),
        "workflows": _workflows(repo),
        "commands": make_commands((repo / "Makefile").read_text(encoding="utf-8")),
    }


def render(data: dict, template: str) -> str:
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return template.replace(DATA_SLOT, payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(REPO / "dashboard" / "handbook.html"))
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    data = collect(REPO)
    out.write_text(render(data, TEMPLATE.read_text(encoding="utf-8")), encoding="utf-8")
    sys.stdout.write(f"Đã sinh {out}: {len(data['skills'])} skill, {len(data['hooks'])} hook, "
                     f"{len(data['agents'])} agent, {len(data['rules'])} file luật\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
