"""review_scope — hồ sơ soát: thu hẹp phạm vi theo diff, đối chiếu phán xử cũ.

Vấn đề nó giải: lớp 2 của quy trình soát (đọc lạnh bằng agent) cố tình không có
trí nhớ, nên hai lần soát cùng một file cho hai tập finding khác nhau và mọi phán
xử của Giám đốc mất sau mỗi phiên. Module này đặt trí nhớ ở TẦNG TRÊN agent: agent
vẫn mù ngữ cảnh, phiên chính mới là nơi so với lần trước.

Hai việc:
  1. Thu hẹp phạm vi — so mã commit đã chứng nhận với hiện tại, trả về tên các mục
     đã đổi (kèm các mục khai khuôn chi phối chúng). Đổi quá nửa số mục, hoặc chưa
     chứng nhận lần nào, thì soát toàn văn.
  2. Đối chiếu phán xử — mỗi finding quy về khoá gồm số luật và đoạn mô tả vị trí
     đã chuẩn hoá. Khoá bám vào CON CHỮ, nên viết lại đoạn đó là phán xử cũ tự hết
     hiệu lực, không cần hạn dùng.

Giới hạn đã biết: chỉ trục 1 đến 3 (phần tử, ngang hàng, dọc) soát được trên một
mảnh file. Trục 4 (toàn cục: một khái niệm một tên, thuật ngữ giải nghĩa một lần)
đòi cả file — nên lượt delta KHÔNG chứng nhận cả file, chỉ chứng nhận các mục đã soát.

Hồ sơ sống ở `QN OS/tasks/review-state.json` (trong vault, không trong repo này):
khoá của nó là mã commit của chính vault, và đoạn trích nó lưu là nguyên văn nội
dung nội bộ — repo harness có remote công khai nên không được giữ.

Hàm thuần cho bộ đề kiểm; phần CLI mỏng cho skill review-document gọi.

Chạy: python3 -m llmops.review_scope "<file.md>" --scope
      python3 -m llmops.review_scope "<file.md>" --split < findings.txt
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llmops.config import VAULT_QN_OS

STATE_FILE = VAULT_QN_OS / "tasks" / "review-state.json"
HEAD_SECTION = "(đầu file)"
FULL_REVIEW_RATIO = 0.5      # đổi từ nửa số mục trở lên thì soát toàn văn
MATCH_RATIO = 0.85           # ngưỡng giống nhau để coi là cùng một finding

_HEADING_RE = re.compile(r"^## +(.+?)\s*$")
_HUNK_RE = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")
_FINDING_RE = re.compile(r"^\s*\[([^\]]*?)/([^\]]*?)\]\s*\|")


# ------------------------------------------------------------------ mục & diff

def sections_of(text: str) -> list[tuple[int, str]]:
    """[(dòng 1-based của tiêu đề, tên mục)] cho mọi tiêu đề cấp hai."""
    ra = []
    for i, ln in enumerate(text.splitlines(), start=1):
        m = _HEADING_RE.match(ln)
        if m:
            ra.append((i, m.group(1)))
    return ra


def changed_line_numbers(diff: str) -> set[int]:
    """Số dòng theo bản MỚI bị đụng, đọc từ đầu hunk của `git diff -U0`.

    Hunk xoá sạch (`+20,0`) không sinh dòng mới nào; vẫn ghi nhận dòng 20 để phần
    bị xoá được quy về mục chứa nó, nếu không thì xoá cả một bảng sẽ không ai soát.
    """
    ra: set[int] = set()
    for ln in diff.splitlines():
        m = _HUNK_RE.match(ln)
        if not m:
            continue
        dau = int(m.group(1))
        so = 1 if m.group(2) is None else int(m.group(2))
        ra.update(range(dau, dau + so) if so else [dau])
    return ra


def sections_touched(text: str, changed: set[int]) -> list[str]:
    """Tên các mục chứa ít nhất một dòng đã đổi, giữ thứ tự xuất hiện trong file."""
    muc = sections_of(text)
    ra: list[str] = []
    for dong in sorted(changed):
        ten = HEAD_SECTION
        for bat_dau, t in muc:
            if bat_dau <= dong:
                ten = t
            else:
                break
        if ten not in ra:
            ra.append(ten)
    thu_tu = {t: i for i, (_, t) in enumerate(muc)}
    return sorted(ra, key=lambda t: thu_tu.get(t, -1))


def scope_for(text: str, entry: dict, changed: set[int]) -> dict:
    """Quyết lượt này soát toàn văn hay chỉ các mục đã đổi."""
    muc = [t for _, t in sections_of(text)]
    if not entry.get("certified_commit") or not muc:
        return {"kind": "toan_van", "sections": muc}
    cham = sections_touched(text, changed)
    if not cham:
        return {"kind": "delta", "sections": []}
    if len(cham) / len(muc) >= FULL_REVIEW_RATIO:
        return {"kind": "toan_van", "sections": muc}
    khung = [t for t in entry.get("frame_sections", []) if t in muc and t not in cham]
    thu_tu = {t: i for i, t in enumerate(muc)}
    return {"kind": "delta",
            "sections": sorted(khung + cham, key=lambda t: thu_tu.get(t, -1))}


# ------------------------------------------------------------------ finding

def normalize_quote(s: str) -> str:
    """Bỏ định dạng và hoa-thường để hai lượt soát nhận ra cùng một chỗ."""
    s = re.sub(r"[*_`~]", "", s)
    s = re.sub(r"[\"'“”‘’«»]", "", s)
    return " ".join(s.lower().split())


def _rule_key(s: str) -> str:
    """Phần luật của finding rút về khoá ổn định.

    Agent viết nhiều dạng: «luật 4», «luật 2 + 6», «luật 4 + khuôn-trước-dữ-liệu»,
    và có finding không mang số nào («loai ↔ khung mục»). Số luật là phần mang
    nghĩa nên lấy dãy số làm khoá; không có số thì lấy chính chữ đã chuẩn hoá,
    bỏ chữ «luật» cho hai lượt viết khác nhau vẫn gặp nhau.
    """
    so = re.findall(r"\d+", s)
    if so:
        return ",".join(so)
    con = re.sub(r"\bluật\b", "", s, flags=re.IGNORECASE)
    return " ".join(re.sub(r"[^\w\s]", " ", con).split()).lower()


def finding_key(line: str) -> dict | None:
    """Tách một dòng finding thành khoá đối chiếu; None nếu không theo khuôn.

    Khuôn (khai trong skill review-document):
    `[luật N / trục M] | file | vị trí + trích ngắn | vì sao | đề xuất sửa`

    Nhận cả dạng agent thật sự viết: trục gọi bằng tên thay vì số, nhiều luật
    gộp trong một finding, và finding không mang số luật. Trục KHÔNG vào khoá:
    cùng một chỗ sai có thể bị hai lượt xếp vào hai trục khác nhau, đưa trục vào
    khoá là phán xử cũ trượt oan.
    """
    m = _FINDING_RE.match(line)
    if not m:
        return None
    o = [x.strip() for x in line.split("|")]
    if len(o) < 3 or not o[2]:
        return None
    return {"rule": _rule_key(m.group(1)), "axis": " ".join(m.group(2).split()),
            "where": normalize_quote(o[2]), "line": line.strip()}


def match_ruling(key: dict | None, rulings: list[dict]) -> dict | None:
    """Phán xử cũ ứng với finding này, hoặc None nếu đây là chỗ chưa từng xử."""
    if not key:
        return None
    for r in rulings:
        if r.get("rule") != key["rule"]:
            continue
        if difflib.SequenceMatcher(None, r.get("where", ""), key["where"]).ratio() >= MATCH_RATIO:
            return r
    return None


def split_findings(lines: list[str], rulings: list[dict]) -> dict:
    """Chia findings thô làm ba nhóm để phiên chính biết trình gì cho Giám đốc.

    - `new` — chưa từng xử, đây là phần Giám đốc cần đọc.
    - `adjudicated` — đã có phán xử, hạ xuống phụ lục, KHÔNG giấu.
    - `regression` — trùng một phán xử «đã sửa»; sửa rồi thì con chữ phải khác,
      khớp lại nghĩa là đoạn cũ quay về (revert hoặc dán lại bản cũ).
    """
    ra = {"new": [], "adjudicated": [], "regression": [], "unparsed": []}
    for ln in lines:
        if not ln.strip():
            continue
        key = finding_key(ln)
        if key is None:
            ra["unparsed"].append(ln.strip())
            continue
        cu = match_ruling(key, rulings)
        if cu is None:
            ra["new"].append(key)
        elif cu.get("verdict") == "da_sua":
            ra["regression"].append({**key, "ruling": cu})
        else:
            ra["adjudicated"].append({**key, "ruling": cu})
    return ra


# ------------------------------------------------------------------ hồ sơ & CLI

def read_state(path: Path = STATE_FILE) -> dict:
    if not path.exists():
        return {"artifacts": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def write_state(state: dict, path: Path = STATE_FILE) -> None:
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def entry_for(state: dict, rel: str) -> dict:
    return state.get("artifacts", {}).get(rel, {"certified_commit": None,
                                                "frame_sections": [], "rulings": []})


def _rel_to_vault(p: Path) -> str:
    return str(p.resolve().relative_to(VAULT_QN_OS.parent))


def _git_diff(rel: str, base: str) -> str:
    return subprocess.run(["git", "diff", "-U0", base, "--", rel],
                          cwd=VAULT_QN_OS.parent, capture_output=True, text=True).stdout


def main() -> None:
    ap = argparse.ArgumentParser(description="Hồ sơ soát — phạm vi và đối chiếu phán xử")
    ap.add_argument("file", type=Path)
    ap.add_argument("--scope", action="store_true", help="in phạm vi lượt này (JSON)")
    ap.add_argument("--split", action="store_true", help="chia findings đọc từ stdin (JSON)")
    ap.add_argument("--certify", choices=("toan_van", "delta"),
                    help="đóng mốc chứng nhận bằng commit ĐANG là HEAD — chạy SAU khi đã commit file")
    a = ap.parse_args()

    rel = _rel_to_vault(a.file)
    state = read_state()
    entry = entry_for(state, rel)
    text = a.file.read_text(encoding="utf-8")

    if a.certify:
        ban = subprocess.run(["git", "status", "--porcelain", "--", rel],
                             cwd=VAULT_QN_OS.parent, capture_output=True, text=True).stdout.strip()
        if ban:
            sys.exit(f"file còn thay đổi chưa commit — commit trước rồi mới đóng mốc:\n{ban}")
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=VAULT_QN_OS.parent,
                              capture_output=True, text=True).stdout.strip()
        entry["certified_commit"] = head
        entry["certified_kind"] = a.certify
        state.setdefault("artifacts", {})[rel] = entry
        write_state(state)
        print(f"đã đóng mốc {head} ({a.certify}) cho {rel}")
        return

    if a.split:
        print(json.dumps(split_findings(sys.stdin.read().splitlines(),
                                        entry.get("rulings", [])), ensure_ascii=False, indent=2))
        return

    base = entry.get("certified_commit")
    changed = changed_line_numbers(_git_diff(rel, base)) if base else set()
    print(json.dumps({"file": rel, "certified_commit": base,
                      **scope_for(text, entry, changed)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
