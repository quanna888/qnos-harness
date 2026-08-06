"""Luật "tra trước khi viết" — bóc từ CLAUDE.md, khớp với vết lượt.

Luật KHÔNG sống ở config này; luật sống trong các file CLAUDE.md của vault
(System prompt) và phần khai skill (Procedural, Đợt 2). Module này chỉ:
  1. bóc bảng luật kẹp giữa cặp dấu tra-truoc-viet trong một đoạn văn bản;
  2. khớp một lượt (ghi gì · tra gì · chạy skill nào) với bộ luật đã nạp;
  3. so với luật hiện hành trong vault để phân biệt hai nguyên nhân:
     "luật đã nạp mà vi phạm" (lỗi model) vs "luật chưa được nạp" (lỗi cấu hình).

Quy ước trong ô nguồn: `+` (mỗi token backtick là một điều kiện AND) ·
`HOẶC` tách các phương án thay thế · `skill:tên` = lượt chạy skill đó là đạt.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from llmops.config import VAULT_QN_OS

MARK_START = "<!-- tra-truoc-viet:start -->"
MARK_END = "<!-- tra-truoc-viet:end -->"

_TOKEN_RE = re.compile(r"`([^`]+)`")


def _norm(s: str) -> str:
    """So khớp không phân hoa thường, không lệ thuộc dạng Unicode (NFC/NFD)."""
    return unicodedata.normalize("NFC", s or "").casefold()


def rules_from_text(text: str) -> list[dict]:
    """Bóc mọi khối luật trong một đoạn văn bản → danh sách rule.

    Rule: {target_raw, nguon_raw, dir, glob, exclude, alts}
      - dir: tiền tố thư mục (tính từ QN OS/) — khi token đích kết thúc bằng "/"
      - glob: mẫu tên file (fnmatch trên basename) — khi token đích chứa "*"
      - exclude: các đoạn thư mục miễn (chỉ dùng cùng glob)
      - alts: [[điều kiện AND, ...], ...] — đạt khi MỘT phương án đủ hết;
        điều kiện là {"path": ...} hoặc {"skill": ...}
    """
    rules = []
    pos = 0
    while True:
        start = text.find(MARK_START, pos)
        if start == -1:
            break
        end = text.find(MARK_END, start)
        if end == -1:
            break
        block = text[start + len(MARK_START):end]
        pos = end + len(MARK_END)
        for line in block.splitlines():
            line = line.strip()
            if not line.startswith("|") or set(line) <= {"|", "-", " ", ":"}:
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 2 or cells[0].lower().startswith("ghi vào"):
                continue
            target_cell, source_cell = cells[0], cells[1]
            tokens = _TOKEN_RE.findall(target_cell)
            if not tokens:
                continue
            rule = {"target_raw": tokens[0], "source_raw": source_cell,
                    "dir": None, "glob": None, "exclude": []}
            if "*" in tokens[0]:
                rule["glob"] = _norm(tokens[0])
                rule["exclude"] = [_norm(t) for t in tokens[1:]]
            elif tokens[0].endswith("/"):
                rule["dir"] = _norm(tokens[0])
            else:
                continue
            alts = []
            for part in re.split(r"\bHOẶC\b", source_cell):
                items = []
                for tok in _TOKEN_RE.findall(part):
                    if tok.startswith("skill:"):
                        items.append({"skill": tok[6:].strip()})
                    else:
                        items.append({"path": tok})
                if items:
                    alts.append(items)
            if alts:
                rule["alts"] = alts
                rules.append(rule)
    return rules


def _rel_qn_os(abs_path: str) -> str | None:
    """Đường dẫn tuyệt đối → tương đối từ QN OS/ (None nếu ngoài QN OS)."""
    marker = "/QN OS/"
    p = _norm(abs_path)
    idx = p.find(_norm(marker))
    return p[idx + len(marker):] if idx != -1 else None


def _matches(rule: dict, rel: str) -> bool:
    import fnmatch
    if rule["dir"]:
        return rel.startswith(rule["dir"])
    if rule["glob"]:
        if any(seg.rstrip("/") + "/" in rel for seg in rule["exclude"]):
            return False
        return fnmatch.fnmatch(rel.rsplit("/", 1)[-1], rule["glob"])
    return False


def _missing_alt(alt: list[dict], reads_norm: str, skills_norm: set[str]) -> list[str]:
    """Các điều kiện còn thiếu của một phương án (rỗng = phương án đạt)."""
    missing = []
    for item in alt:
        if "skill" in item:
            if _norm(item["skill"]) not in skills_norm:
                missing.append("skill:" + item["skill"])
        elif _norm(item["path"]) not in reads_norm:
            missing.append(item["path"])
    return missing


def score_gate(writes: list[tuple[str, str]], skills: list[str],
              rules_ctx: list[dict], rules_sot: list[dict]) -> list[dict]:
    """Chấm cổng tra-trước-viết cho một lượt.

    writes = [(đường dẫn file ghi, chuỗi đã-tra TÍNH ĐẾN TRƯỚC lần ghi đó)] —
    tra sau khi viết không tính, đúng chữ "trước" trong luật.

    Trả về một mục cho mỗi (file ghi × rule khớp), verdict:
      "pass"      — luật nạp trong lượt và đã tra đủ (theo một phương án)
      "violations"  — luật nạp trong lượt mà tra thiếu (kèm danh sách thiếu)
      "not_loaded" — luật KHÔNG có trong ngữ cảnh lượt nhưng đang hiện hành
                    trong vault → lỗi vùng System prompt, không phải lỗi model
    """
    skills_norm = {_norm(s) for s in skills}
    out = []
    seen: set[tuple[str, str]] = set()
    for w, reads_before in writes:
        reads_norm = _norm(reads_before)
        rel = _rel_qn_os(w)
        if rel is None:
            continue
        hit_ctx = [r for r in rules_ctx if _matches(r, rel)]
        # phán theo LẦN GHI ĐẦU vào mỗi (file × luật); các lần ghi sau bỏ qua
        for r in hit_ctx:
            key = (w, r["target_raw"])
            if key in seen:
                continue
            seen.add(key)
            missing_alts = [_missing_alt(a, reads_norm, skills_norm) for a in r["alts"]]
            best = min(missing_alts, key=len)
            out.append({"file": w, "target": r["target_raw"],
                        "verdict": "pass" if not best else "violations",
                        "missing": best})
        if not hit_ctx:
            for r in rules_sot:
                key = (w, r["target_raw"])
                if _matches(r, rel) and key not in seen:
                    seen.add(key)
                    out.append({"file": w, "target": r["target_raw"],
                                "verdict": "not_loaded", "missing": []})
    return out


_SOT_CACHE: list[dict] | None = None


def current_rules() -> list[dict]:
    """Luật đang hiện hành trong vault: CLAUDE.md dưới QN OS (sâu tối đa 2 cấp) + bộ luật .claude/rules/."""
    global _SOT_CACHE
    if _SOT_CACHE is None:
        texts = []
        for p in [VAULT_QN_OS / "CLAUDE.md", *VAULT_QN_OS.glob("*/CLAUDE.md"),
                  *VAULT_QN_OS.glob("*/*/CLAUDE.md"),
                  *sorted((VAULT_QN_OS / ".claude" / "rules").glob("*.md"))]:
            try:
                texts.append(p.read_text(encoding="utf-8"))
            except OSError:
                continue
        _SOT_CACHE = rules_from_text("\n".join(texts))
    return _SOT_CACHE
