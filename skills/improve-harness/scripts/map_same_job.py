"""Lập bảng các thành phần cùng việc trong harness, và soát bảng đã xử lý hết chưa.

Luật nền: CLAUDE.md của qnos-harness, điều 9 "Một việc, một cách làm".

  list  --repo <qnos-harness>            in JSON: skill theo hoạt động, script trùng tên giữa các skill
  check --table <bang.json> --repo ...   soát mỗi dòng có hành động và lý do;
        [--applied]                      thêm cờ này sau khi sửa: dòng "gỡ" mà thành phần còn, dòng "nhập vào" mà bản cũ còn
                                         hoặc thành phần nhận chưa có, thì lỗi

Mỗi dòng của bảng: {"component", "action": "gỡ" | "nhập vào" | "giữ", "reason", "into" (khi nhập vào)}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_REPO = Path.home() / "Projects" / "qnos-harness"
ACTIONS = ("gỡ", "nhập vào", "giữ")
_VERB_ROW = re.compile(r"^\| ([^|`]+?) \| ([^|]*`[^|]+) \|", re.M)


def verb_activity(repo: Path) -> dict[str, str]:
    """Bảng động từ → hoạt động, đọc từ bảng hoạt động trong CLAUDE.md của harness."""
    md = repo / "CLAUDE.md"
    if not md.exists():
        md = DEFAULT_REPO / "CLAUDE.md"
    text = md.read_text(encoding="utf-8").split("| Hoạt động | Động từ |", 1)[-1].split("\n\n", 1)[0]
    return {v: act.strip() for act, verbs in _VERB_ROW.findall(text) for v in re.findall(r"`([a-z]+)`", verbs)}


def _frontmatter(text: str) -> dict[str, str]:
    head = text.split("---", 2)[1] if text.startswith("---") else ""
    return {k.strip(): v.strip() for k, _, v in (l.partition(":") for l in head.splitlines()) if v}


def list_skills(repo: Path) -> list[dict]:
    acts = verb_activity(repo)
    rows = []
    for f in sorted((repo / "skills").glob("*/SKILL.md")):
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        name = f.parent.name
        verb, _, rest = name.partition("-")
        obj, _, src = rest.partition("from-")
        rows.append({
            "component": f"skills/{name}",
            "origin": "nhap-tu-ngoai" if fm.get("source") or fm.get("upstream") else "tu-viet",
            "activity": acts.get(verb, ""), "verb": verb, "object": obj.rstrip("-"), "input": src,
            "summary": fm.get("description", "").split(". ", 1)[0].rstrip(".") + ".",
        })
    return rows


def group_by_activity(rows: list[dict]) -> dict[str, list[dict]]:
    """Nhóm skill tự viết theo hoạt động; chỉ giữ hoạt động có từ hai skill."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r["origin"] == "tu-viet" and r["activity"]:
            groups[r["activity"]].append(r)
    return {k: v for k, v in groups.items() if len(v) > 1}


def duplicate_scripts(repo: Path) -> list[dict]:
    """Script cùng tên nằm ở nhiều skill: ứng viên gộp về một bản."""
    by_name: dict[str, list[Path]] = defaultdict(list)
    for p in sorted((repo / "skills").glob("*/scripts/*")):
        if p.is_file() and p.suffix in (".py", ".js", ".sh"):
            by_name[p.name].append(p)
    return [{"script": n, "copies": len(ps),
             "variants": len({hashlib.md5(p.read_bytes()).hexdigest() for p in ps}),
             "skills": sorted(p.parts[-3] for p in ps)}
            for n, ps in sorted(by_name.items()) if len(ps) > 1]


def check_table(rows: list[dict], repo: Path, applied: bool = False) -> list[str]:
    errs = []
    for r in rows:
        comp = r.get("component", "?")
        if r.get("action") not in ACTIONS:
            errs.append(f"{comp}: hành động phải là một trong {ACTIONS}")
        elif not (r.get("reason") or "").strip():
            errs.append(f"{comp}: thiếu lý do")
        elif r["action"] == "nhập vào" and not (r.get("into") or "").strip():
            errs.append(f"{comp}: dòng nhập vào phải ghi nhập vào thành phần nào")
        elif applied and r["action"] == "gỡ" and _con_lai(repo, comp, None):
            errs.append(f"{comp}: bảng ghi gỡ mà thành phần vẫn còn")
        elif applied and r["action"] == "nhập vào":
            errs += _chua_nhap_xong(repo, comp, r["into"])
    return errs


def _con_lai(repo: Path, comp: str, into: str | None) -> list[Path]:
    """Các đường còn tồn tại của thành phần; component được viết dạng glob, trừ chính chỗ nhận."""
    keep = repo / into if into else None
    if any(c in comp for c in "*?["):
        return [p for p in repo.glob(comp) if p != keep]
    path = repo / comp
    return [path] if path.exists() and path != keep else []


def _chua_nhap_xong(repo: Path, comp: str, into: str) -> list[str]:
    errs = [f"{comp}: bảng ghi nhập vào mà bản cũ vẫn còn ở {p.relative_to(repo)}"
            for p in _con_lai(repo, comp, into)]
    if not (repo / into).exists():
        errs.append(f"{comp}: thành phần nhận {into} chưa có")
    return errs


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("list", "check"))
    p.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    p.add_argument("--table", type=Path)
    p.add_argument("--applied", action="store_true")
    args = p.parse_args(argv)
    if args.cmd == "list":
        rows = list_skills(args.repo)
        print(json.dumps({"skills": rows, "same_activity": group_by_activity(rows),
                          "duplicate_scripts": duplicate_scripts(args.repo)}, ensure_ascii=False, indent=1))
        return 0
    if not args.table:
        p.error("lệnh check cần --table")
    try:
        rows = json.loads(args.table.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"LỖI: không đọc được bảng {args.table}: {exc}", file=sys.stderr)
        return 1
    errs = check_table(rows, args.repo, args.applied)
    for e in errs:
        print(e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
