#!/usr/bin/env python3
"""Tra sổ bài học theo địa chỉ và từ khóa, soát một mục sổ có đủ nhãn, kiểm địa chỉ.

Dùng ở nút find-past-lessons và check-lesson-entry của skill revise-from-feedback.
Sổ là `QN OS/tasks/lessons.md`; mỗi mục mở bằng `## YYYY-MM-DD — Tên bài` và mang các
nhãn in đậm. Cách bóc nhãn khớp máy chưng `llmops/learning_loop.py` của harness; bản
này tự chứa vì nó còn chạy từ bản vật hóa trong vault, nơi không import được llmops.

Địa chỉ của một bài học là ba nhãn theo ba mặt tổ chức mọi việc của harness:
  **Hoạt động:** chung | <hoạt động> | <hoạt động> — <đồ thị>/<nút>   (nhiều giá trị nối bằng " · ")
  **Sản phẩm:**  <một trong năm sản phẩm> [— <loại>]
  **Lĩnh vực:**  <dự án hoặc mảng nghiệp vụ>
"chung" là bài về cách viết hay cách trả lời, không gắn với việc nào; bài đó vẫn sống ở
luật viết chung. Hoạt động chưa có đồ thị thì ghi tên hoạt động trơn; có đồ thị thì ghi
thêm đồ thị và nút, và địa chỉ đó phải trỏ tới đồ thị và nút đang tồn tại.

Mục ngắn: lần bị sửa khớp một nhóm lỗi đang mở thì ghi `**Chuyện xảy ra:**`, `**Mã phiên:**`
(tám ký tự đầu mã phiên) và `**Nhóm lỗi:**` (mã nhóm, ví dụ nhom-1), không ghi các nhãn khác.

Bốn lệnh, Python thuần, in JSON ra stdout:
  groups [--groups <sổ nhóm lỗi>]   các nhóm lỗi đang mở: mã, tên, mô tả, số ca
  find  [--ledger <sổ>] [--address <đồ thị>[/<nút>] ...] [--keywords <từ> ...] [--limit N]
        mục trúng địa chỉ xếp trước, mục chỉ trúng từ khóa sau
  check [--ledger <sổ>] [--skills-dir <thư mục>] [--title <một phần tên bài>] [--repeat]
        mặc định soát đủ nhãn và địa chỉ của mục cuối sổ; --repeat chỉ soát dòng TÁI PHẠM
  audit [--ledger <sổ>] [--skills-dir <thư mục>]
        kiểm địa chỉ của mọi mục đã có địa chỉ
`check` và `audit` exit 1 khi có lỗi; exit 2 khi không đọc được sổ.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "Projects" / "AI Brain" / "QN OS" / "tasks" / "lessons.md"

EVIDENCE_LABELS = ("Lỗi", "Chuyện xảy ra", "Bối cảnh")
CONTENT_LABELS = ("Luật rút ra", "Suy ra")
ROOT_CAUSE_LABEL = "Root cause"
CUE_LABEL = "Từ khóa kích hoạt"
WORK_GROUP_LABEL = "Nhóm công việc"
FIX_TARGET_LABEL = "Cấu phần phải sửa"
LAYER_LABEL = "Tầng phải sửa"  # một trong sáu tầng của bản thiết kế sáu tầng, mục "Tầng tự cải tiến"
# Bốn chiều harness, bản đồ ở `QN OS/tasks/vong-hoc-sau-buoc/assets/nhom-cong-viec.md`.
DIMENSIONS = ("Ngữ cảnh", "Điều khiển", "Hành động", "Quan sát")
ACTIVITY_LABEL = "Hoạt động"
PRODUCT_LABEL = "Sản phẩm"
DOMAIN_LABEL = "Lĩnh vực"
# Ba mặt tổ chức mọi việc: QN OS/tasks/to-chuc-harness-sau-tang/assets/thiet-ke-sau-tang.md,
# mục "Ba mặt tổ chức mọi việc". Đổi danh sách ở đó thì sửa hai bộ dưới đây.
ACTIVITIES = ("Tạo mới", "Sửa theo góp ý", "Soát và kiểm", "Nghiên cứu", "Theo dõi định kỳ",
              "Hỗ trợ quyết định", "Đồng bộ dữ liệu", "Cải tiến bộ công cụ")
PRODUCTS = ("Văn bản gửi người đọc", "Mô hình kiến trúc và ontology", "Dữ liệu vận hành",
            "Tin tóm tắt và câu trả lời", "Công cụ cho Claude")
GENERAL = "chung"
# Thư mục skill: cha của thư mục skill này, ở harness là skills/, ở vault là .claude/skills/.
DEFAULT_SKILLS_DIR = Path(__file__).resolve().parents[2]
_STEP_NAME = re.compile(r"^  - name:\s*(\S+)\s*$", re.MULTILINE)
_HEAD = re.compile(r"^(\d{4}-\d{2}-\d{2})\s+—\s+(.+)$")
_REPEAT = re.compile(r"\*\*TÁI PHẠM", re.IGNORECASE)
# Khuôn dòng tái phạm theo phần mở đầu sổ: in đậm, có ngày; dấu hai chấm trong hay
# ngoài phần in đậm đều đã có trong sổ thật.
LESSON_CHECK_LABEL = "Phép kiểm"
# Mã phép kiểm trong sổ đăng ký gates/reply_checks.json của harness: chữ thường, số, gạch.
_CHECK_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_REPEAT_LINE = re.compile(r"^- \*\*TÁI PHẠM \d{4}-\d{2}-\d{2}:?\*\*")
_CUE_SEPARATORS = re.compile(r"[·;,\n]")
DEFAULT_LIMIT = 5
# Mục ngắn: lần bị sửa khớp một nhóm lỗi đang mở thì chỉ ghi ca, mang mã phiên và mã nhóm.
# Máy đọc sổ của harness (llmops/signals.py) xếp mục đó thẳng vào nhóm theo hai nhãn này.
SESSION_LABEL = "Mã phiên"
ERROR_GROUP_LABEL = "Nhóm lỗi"
OPEN_STATUS = "mở"
DEFAULT_GROUPS = Path.home() / "Projects" / "qnos-harness" / "traces" / "error-groups.json"


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", " ".join(s.lower().split()))


def _field(part: str, labels: tuple[str, ...]) -> str:
    for label in labels:
        m = re.search(rf"\*\*{re.escape(label)}(?:\s*\([^)]*\))?:\*\*\s*(.+?)(?=\n- \*\*|\n## |\Z)",
                      part, re.DOTALL)
        if m:
            return " ".join(m.group(1).split())
    return ""


def _cue(raw: str) -> list[str]:
    seen: list[str] = []
    for tok in _CUE_SEPARATORS.split(raw or ""):
        t = _norm(tok).strip("`\"'«» ")
        if t and t not in seen:
            seen.append(t)
    return seen


def _activity(raw: str) -> list[dict]:
    """«Sửa theo góp ý — đồ-thị/nút · chung» → danh sách {activity, graph, node}."""
    out = []
    for tok in (raw or "").split("·"):
        tok = tok.strip().strip("`")
        if not tok:
            continue
        name, _, where = tok.partition("—")
        where = where.strip().strip("`")
        graph, _, node = where.partition("/")
        out.append({"activity": name.strip(), "graph": graph.strip(), "node": node.strip()})
    return out


def parse(text: str) -> list[dict]:
    """Hàm thuần: mỗi mục `## ` của sổ thành một bản ghi."""
    entries = []
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        head = part.splitlines()[0].strip()
        m = _HEAD.match(head)
        entries.append({
            "date": m.group(1) if m else "",
            "title": m.group(2).strip() if m else head,
            "evidence": _field(part, EVIDENCE_LABELS),
            "root_cause": _field(part, (ROOT_CAUSE_LABEL,)),
            "rule": _field(part, CONTENT_LABELS),
            "cue": _cue(_field(part, (CUE_LABEL,))),
            "work_group": _field(part, (WORK_GROUP_LABEL,)),
            "fix_target": _field(part, (FIX_TARGET_LABEL,)),
            "layer": _field(part, (LAYER_LABEL,)),
            "has_repeat_marker": bool(_REPEAT.search(part)),
            "lesson_check": _field(part, (LESSON_CHECK_LABEL,)),
            "repeat_lines": [ln for ln in part.splitlines() if "TÁI PHẠM" in ln.upper()],
            "activity": _activity(_field(part, (ACTIVITY_LABEL,))),
            "product": _field(part, (PRODUCT_LABEL,)),
            "domain": _field(part, (DOMAIN_LABEL,)),
            "session": _field(part, (SESSION_LABEL,)),
            "error_group": _field(part, (ERROR_GROUP_LABEL,)),
        })
    return entries


def _hits(entry: dict, keywords: list[str]) -> list[str]:
    """Từ khóa nào xuất hiện NGUYÊN TỪ trong tên bài, từ khóa kích hoạt hoặc lời dặn."""
    haystack = _norm(" ".join([entry["title"], " · ".join(entry["cue"]), entry["rule"]]))
    found = []
    for k in keywords:
        kn = _norm(k)
        if kn and re.search(rf"(?<!\w){re.escape(kn)}(?!\w)", haystack):
            found.append(k)
    return found


def _address_hits(entry: dict, addresses: list[str]) -> list[str]:
    """Địa chỉ nào của mục khớp địa chỉ tra; tra theo đồ thị thì khớp mọi nút của nó."""
    found = []
    for a in entry["activity"]:
        if not a["graph"]:
            continue
        for q in addresses:
            graph, _, node = q.partition("/")
            if a["graph"] == graph and (not node or a["node"] == node):
                found.append(f"{a['graph']}/{a['node']}" if a["node"] else a["graph"])
                break
    return found


def find(entries: list[dict], keywords: list[str], limit: int = DEFAULT_LIMIT,
         addresses: list[str] | None = None) -> list[dict]:
    """Mục trúng địa chỉ trước (mới trước, không cắt), rồi mục chỉ trúng từ khóa
    (xếp theo số từ trúng, cắt ở limit)."""
    addresses = addresses or []
    by_address, by_keyword = [], []
    for e in entries:
        rec = dict(e, address_hits=_address_hits(e, addresses), hits=_hits(e, keywords))
        if rec["address_hits"]:
            by_address.append(rec)
        elif rec["hits"]:
            by_keyword.append(rec)
    by_address.sort(key=lambda e: e["date"], reverse=True)
    by_keyword.sort(key=lambda e: (len(e["hits"]), e["date"]), reverse=True)
    return by_address + by_keyword[:limit]


def graph_nodes(skills_dir: Path, graph: str) -> list[str] | None:
    """Tên các bước của một đồ thị AIP; None khi không có đồ thị đó."""
    f = Path(skills_dir) / graph / "SKILL.md"
    if not f.is_file():
        return None
    text = f.read_text(encoding="utf-8")
    body = text.split("```yaml", 1)[1] if "```yaml" in text else ""
    steps = body.split("\nsteps:", 1)[1] if "\nsteps:" in body else ""
    steps = re.split(r"\n(?:modes|integrations|scenarios|anti_patterns):", steps)[0]
    return _STEP_NAME.findall(steps)


def check_address(entry: dict, skills_dir: Path = DEFAULT_SKILLS_DIR) -> list[str]:
    """Lỗi của ba nhãn địa chỉ; rỗng là đạt."""
    problems = []
    if not entry["activity"]:
        problems.append("thiếu nhãn Hoạt động")
    for a in entry["activity"]:
        if a["activity"] == GENERAL and not a["graph"]:
            continue
        if a["activity"] not in ACTIVITIES:
            problems.append(f"Hoạt động `{a['activity']}` không thuộc danh sách: " + ", ".join(ACTIVITIES))
        if not a["graph"]:
            continue
        nodes = graph_nodes(skills_dir, a["graph"])
        if nodes is None:
            problems.append(f"đồ thị `{a['graph']}` không tồn tại")
        elif not a["node"]:
            problems.append(f"địa chỉ `{a['graph']}` thiếu tên nút")
        elif a["node"] not in nodes:
            problems.append(f"nút `{a['node']}` không có trong đồ thị `{a['graph']}`")
    if not entry["product"]:
        problems.append("thiếu nhãn Sản phẩm")
    elif not entry["product"].startswith(PRODUCTS):
        problems.append("Sản phẩm phải mở bằng một trong: " + ", ".join(PRODUCTS))
    if not entry["domain"]:
        problems.append("thiếu nhãn Lĩnh vực")
    return problems


def open_groups(path: Path = DEFAULT_GROUPS) -> list[dict]:
    """Các nhóm lỗi đang mở trong sổ nhóm lỗi của harness. Sổ không đọc được thì trả rỗng."""
    try:
        ledger = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [{"id": g["id"], "name": g["name"], "description": g.get("description", ""),
             "cases": len(g.get("cases", []))}
            for g in ledger.get("groups", []) if g.get("status") == OPEN_STATUS]


def check_case(entry: dict, groups: list[dict]) -> list[str]:
    """Soát một mục ngắn: ca của một nhóm lỗi đang mở. Không đòi các nhãn của bài đầy đủ,
    vì nguyên nhân và cách chữa được làm một lần cho cả nhóm."""
    problems = []
    if not entry["date"]:
        problems.append("tiêu đề phải theo khuôn `## YYYY-MM-DD — Tên bài`")
    if not entry["evidence"]:
        problems.append("thiếu nhãn Chuyện xảy ra (hoặc Lỗi)")
    if not entry["session"]:
        problems.append("thiếu nhãn Mã phiên")
    ids = [g["id"] for g in groups]
    if entry["error_group"] not in ids:
        problems.append(f"Nhóm lỗi `{entry['error_group']}` không phải mã một nhóm đang mở: "
                        + (", ".join(ids) or "sổ nhóm lỗi không đọc được hoặc chưa có nhóm mở"))
    return problems


def check(entry: dict, skills_dir: Path = DEFAULT_SKILLS_DIR, groups: list[dict] | None = None) -> list[str]:
    """Danh sách nhãn thiếu hoặc sai khuôn; rỗng là đạt. Mục ghi nhãn Nhóm lỗi là mục ngắn."""
    if entry.get("error_group"):
        return check_case(entry, open_groups() if groups is None else groups)
    problems = []
    if not entry["date"]:
        problems.append("tiêu đề phải theo khuôn `## YYYY-MM-DD — Tên bài`")
    if not entry["evidence"]:
        problems.append("thiếu nhãn Chuyện xảy ra (hoặc Lỗi)")
    if not entry["root_cause"]:
        problems.append("thiếu nhãn Root cause")
    if not entry["rule"]:
        problems.append("thiếu nhãn Suy ra (hoặc Luật rút ra)")
    if not entry["work_group"]:
        problems.append("thiếu nhãn Nhóm công việc")
    if not entry["fix_target"]:
        problems.append("thiếu nhãn Cấu phần phải sửa")
    elif not entry["fix_target"].startswith(DIMENSIONS):
        problems.append("Cấu phần phải sửa phải mở bằng một trong bốn chiều: " + ", ".join(DIMENSIONS))
    return problems + check_lesson_check(entry) + check_address(entry, skills_dir)


def check_repeat(entry: dict) -> list[str]:
    """Soát dòng TÁI PHẠM của một mục cũ: phải có, và mọi dòng đều đúng khuôn.
    Không đòi các nhãn khác, vì mục cũ viết trước khi sổ có đủ nhãn như bây giờ."""
    if not entry["repeat_lines"]:
        return ["mục chưa có dòng TÁI PHẠM"]
    bad = [ln for ln in entry["repeat_lines"] if not _REPEAT_LINE.match(ln.strip())]
    return ([f"dòng TÁI PHẠM sai khuôn `- **TÁI PHẠM YYYY-MM-DD:** <ca>`: {ln.strip()[:60]}" for ln in bad]
            + check_lesson_check(entry))


def check_lesson_check(entry: dict) -> list[str]:
    """Bài đã tái phạm thì lời dặn không đủ: phải trỏ tới một phép kiểm chạy trên câu trả
    lời hay file (mã trong gates/reply_checks.json của harness). Ca đêm kiểm mã có thật."""
    if not entry["repeat_lines"]:
        return []
    if not entry["lesson_check"]:
        return ["mục có dòng TÁI PHẠM phải có nhãn Phép kiểm trỏ tới mã một phép kiểm"]
    if not _CHECK_ID.match(entry["lesson_check"].strip()):
        return ["nhãn Phép kiểm phải là mã phép kiểm (chữ thường, số, gạch), ví dụ ma-dung-tro"]
    return []


def _read(path: str | None) -> list[dict]:
    return parse(Path(path or DEFAULT_LEDGER).read_text(encoding="utf-8"))


def _cmd_find(args: argparse.Namespace) -> int:
    print(json.dumps(find(_read(args.ledger), args.keywords or [], args.limit, args.address or []),
                     ensure_ascii=False, indent=1))
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    skills = Path(args.skills_dir) if args.skills_dir else DEFAULT_SKILLS_DIR
    addressed = [e for e in _read(args.ledger) if e["activity"] or e["product"] or e["domain"]]
    invalid = [{"title": e["title"], "problems": p} for e in addressed
               if (p := check_address(e, skills))]
    print(json.dumps({"addressed": len(addressed), "invalid": invalid}, ensure_ascii=False, indent=1))
    return 1 if invalid else 0


def _cmd_check(args: argparse.Namespace) -> int:
    entries = _read(args.ledger)
    if args.title:
        picked = [e for e in entries if _norm(args.title) in _norm(e["title"])]
        if not picked:
            print(json.dumps({"title": args.title, "problems": ["không tìm thấy mục"]}, ensure_ascii=False))
            return 1
        entry = picked[-1]
    elif entries:
        entry = entries[-1]
    else:
        print(json.dumps({"title": "", "problems": ["sổ chưa có mục nào"]}, ensure_ascii=False))
        return 1
    skills = Path(args.skills_dir) if args.skills_dir else DEFAULT_SKILLS_DIR
    groups = open_groups(Path(args.groups)) if args.groups else None
    problems = check_repeat(entry) if args.repeat else check(entry, skills, groups)
    print(json.dumps({"title": entry["title"], "problems": problems}, ensure_ascii=False, indent=1))
    return 1 if problems else 0


def _cmd_groups(args: argparse.Namespace) -> int:
    print(json.dumps(open_groups(Path(args.groups) if args.groups else DEFAULT_GROUPS),
                     ensure_ascii=False, indent=1))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    f.add_argument("--ledger")
    f.add_argument("--keywords", nargs="*")
    f.add_argument("--address", action="append", help="đồ thị hoặc đồ thị/nút; lặp được")
    f.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    f.set_defaults(fn=_cmd_find)
    c = sub.add_parser("check")
    c.add_argument("--ledger")
    c.add_argument("--title")
    c.add_argument("--skills-dir")
    c.add_argument("--repeat", action="store_true",
                   help="chỉ soát dòng TÁI PHẠM của mục cũ, không đòi các nhãn khác")
    c.add_argument("--groups", help="sổ nhóm lỗi; mặc định là traces/error-groups.json của harness")
    c.set_defaults(fn=_cmd_check)
    g = sub.add_parser("groups")
    g.add_argument("--groups")
    g.set_defaults(fn=_cmd_groups)
    a = sub.add_parser("audit")
    a.add_argument("--ledger")
    a.add_argument("--skills-dir")
    a.set_defaults(fn=_cmd_audit)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except OSError as exc:
        print(f"lessons_ledger: không đọc được sổ: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
