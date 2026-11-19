#!/usr/bin/env python3
"""Soát một tờ trình theo khuôn của loại nó và đối chiếu số với đầu ra compute_budget.py.

Kiểm: đủ khối bắt buộc và đúng thứ tự thô · đánh số mục La Mã và Ả Rập liền mạch ·
ngày dd/mm/yyyy có thật · số tiền bằng chữ khớp một số tiền đã tính · tổng kinh phí
có mặt · số tiền lạ không có trong computed.json · văn bản pháp luật đã bị thay ·
ô <...> chưa điền (lỗi) và ô ⟨chờ chốt⟩ còn lại (cảnh báo) · dòng Tổng kinh phí
ghi sai số (lỗi) · số viết gọn "4,57 tỷ" và số ngoại tệ không khớp (cảnh báo) · dòng Căn cứ ·
nhánh nguồn vốn truyền vào khác computed.json (lỗi). Mục Kết luận trước được soát số và ngày.

Dùng:  python3 check_memo.py <tờ-trình.md> [--budget computed.json]
                              [--type investment-procurement] [--funding operating|capital]
Nhận cả file (C) của vault lẫn văn bản trơn: phần đầu file cho vault, mục
"Kết luận trước", "Bảng thuật ngữ", "Căn cứ" được bỏ trước khi soát.
Đầu ra: stdout một dòng tóm tắt; stderr JSON Lines từng lỗi và cảnh báo.
Exit 0 khi không có lỗi, 1 khi có lỗi.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
TYPES_FILE = SKILL / "references" / "memo-types.json"
LEGAL_FILE = SKILL / "references" / "legal-basis.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compute_budget import vnd_words  # noqa: E402

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
         "XI": 11, "XII": 12}
MEMO_START = re.compile(r"CỘNG H[OÒ]A XÃ HỘI|^\W*TỜ TRÌNH\W*$")
VAULT_SECTIONS = re.compile(r"^#{1,3}\s+(Kết luận trước|Bảng thuật ngữ|Căn cứ|Phụ lục [A-ZĐ]\s*—\s*Căn cứ)\s*$")
ROMAN_HEAD = re.compile(r"^(?:#{1,6}\s*)?\**\s*([IVX]{1,4})\.\s+\**\s*\S")
ARABIC_HEAD = re.compile(r"^(?:#{1,6}\s*)?\**\s*\**(\d{1,2})\.\s+\**\s*\S")
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
WORDS = re.compile(r"[Bb]ằng chữ\s*:\s*([^)\n]+)")
NUMBER = re.compile(r"(?<![\d/.,])\d{1,3}(?:[.,]\d{3})+(?![\d/])|(?<![\d/.,])\d{7,}(?![\d/])")
SLOT = re.compile(r"<[^<>\n]{2,120}>")
VAULT_LEADS = ("**File này là gì:**", "**Dùng khi nào:**", "**Đứng đâu:**")
HTML_TAG = re.compile(r"^</?[A-Za-z][A-Za-z0-9]*(\s[^<>]*)?/?>$")
HEADING_MAX = 120
PENDING = re.compile(r"⟨chờ chốt[^⟩]*⟩")
TOTAL_LINE = re.compile(r"Tổng (kinh phí|mức đầu tư)[^:\d]{0,40}:\s*([\d.,]+)", re.IGNORECASE)
SHORT_MONEY = re.compile(r"(?<![\d.,])(\d+(?:,\d+)?)\s*(tỷ|triệu)\b(?!\s*(?:USD|SGD|RMB|CNY|EUR|JPY)\b)")
FOREIGN = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+)(,\d+)?\s*(USD|RMB|CNY|EUR|JPY|SGD)\b")
SCALE = {"tỷ": 10**9, "triệu": 10**6}


def plain(line: str) -> str:
    s = re.sub(r"[*_`>|]", " ", line)
    return re.sub(r"\s+", " ", s).strip()


def memo_lines(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Trả về (thân tờ trình, mục Kết luận trước), mỗi phần là danh sách (số dòng gốc, dòng).
    Bỏ frontmatter, ba câu mở đầu, callout, Bảng thuật ngữ, Căn cứ. Mục của vault kết thúc ở
    tiêu đề cùng cấp hoặc cao hơn, ở đường kẻ ngang, hoặc ở dòng mở tờ trình; tiêu đề con
    bên trong mục không kết thúc mục."""
    lines = unicodedata.normalize("NFC", text).splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                start = i + 1
                break
    body: list[tuple[int, str]] = []
    summary: list[tuple[int, str]] = []
    section, level, in_callout = None, 0, False
    for i in range(start, len(lines)):
        raw = lines[i]
        m = VAULT_SECTIONS.match(raw.strip())
        if m:
            section, level = m.group(1), len(raw.strip()) - len(raw.strip().lstrip("#"))
            continue
        if section:
            h = re.match(r"^(#{1,6})\s", raw)
            if (h and len(h.group(1)) <= level) or raw.strip() == "---" or MEMO_START.search(raw):
                section = None
                if raw.strip() == "---":
                    continue
        if section == "Kết luận trước":
            summary.append((i + 1, raw))
            continue
        if section or raw.startswith(VAULT_LEADS):
            continue
        if raw.startswith("> [!note]"):
            in_callout = True
            continue
        if in_callout and raw.startswith(">"):
            continue
        in_callout = False
        body.append((i + 1, raw))
    return body, summary


def paragraphs(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Nối các dòng bị ngắt (bản chuyển từ PDF/DOC) thành đoạn; giữ số dòng đầu đoạn."""
    paras: list[tuple[int, str]] = []
    cur_n, cur = None, []
    for n, raw in lines:
        st = plain(raw)
        breaker = (not st or raw.lstrip().startswith(("#", "|", "- ", "* ", "+ "))
                   or ROMAN_HEAD.match(raw.strip()) or re.match(r"^\W*\d+(\.\d+)*\.\s", st))
        if breaker and cur:
            paras.append((cur_n, " ".join(cur)))
            cur_n, cur = None, []
        if st:
            if cur_n is None:
                cur_n = n
            cur.append(st)
            if raw.lstrip().startswith(("#", "|")):
                paras.append((cur_n, " ".join(cur)))
                cur_n, cur = None, []
    if cur:
        paras.append((cur_n, " ".join(cur)))
    return paras


def norm_words(s: str) -> str:
    s = unicodedata.normalize("NFC", s.lower())
    s = re.sub(r"[.,;:()\-]", " ", s)
    s = re.sub(r"\b(đồng|vnđ|vnd|chẵn)\b", " ", s)
    s = s.replace("ngàn", "nghìn").replace(" lẻ ", " linh ")
    s = re.sub(r"\bmươi bốn\b", "mươi tư", s)
    s = re.sub(r"\bmươi một\b", "mươi mốt", s)
    s = re.sub(r"\b(mươi|mười) năm\b", r"\1 lăm", s)
    return re.sub(r"\s+", " ", s).strip()


class Report:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, level: str, check: str, message: str, line: int | None = None) -> None:
        self.items.append({"level": level, "check": check, "message": message, "line": line})

    def count(self, level: str) -> int:
        return sum(1 for i in self.items if i["level"] == level)


def check_blocks(lines, spec: dict, funding: str | None, rep: Report) -> None:
    # so khớp trên cả từng dòng lẫn đoạn đã nối: bản DOC mỗi dòng là một đoạn,
    # bản PDF thì một câu bị ngắt thành nhiều dòng
    table = {n for n, s in lines if s.lstrip().startswith("|")}
    paras = [(n, plain(s)) for n, s in lines if plain(s)] + paragraphs(lines)
    found: dict[str, int] = {}
    blocks = list(spec["blocks"]) + list(spec.get("funding_blocks", {}).get(funding or "", []))
    for b in blocks:
        rx = re.compile(b["pattern"], re.IGNORECASE)
        hits = sorted({n for n, p in paras
                       if rx.search(p) and (not b.get("heading") or (len(p) <= HEADING_MAX and n not in table))})
        if not hits:
            rep.add(b["level"], "block", f"thiếu khối '{b['label']}'")
            continue
        # khối kết và nơi nhận lấy lần xuất hiện cuối; các khối khác lấy lần đầu
        found[b["id"]] = hits[-1] if b["id"] in ("closing", "recipients") else hits[0]
    chain = [b for b in spec["blocks"] if b.get("ordered") and b["id"] in found]
    for prev, cur in zip(chain, chain[1:]):
        if found[cur["id"]] < found[prev["id"]]:
            rep.add("error", "order", f"'{cur['label']}' đứng trước '{prev['label']}'", found[cur["id"]])
    if funding is None:
        rep.add("warning", "block", "không rõ nhánh nguồn vốn, bỏ qua khối riêng của nhánh; truyền --funding hoặc --budget")


def check_numbering(lines, rep: Report) -> None:
    """So mỗi mục với mục ngay trước nó: báo chỗ trùng số hoặc nhảy số, không báo dây chuyền."""
    prev_roman, prev_arabic = 0, 0
    names = {v: k for k, v in ROMAN.items()}
    for n, s in lines:
        st = s.strip()
        if re.match(r"^#{1,6}\s*Phụ lục|^\**\s*PHỤ LỤC", st, re.IGNORECASE):
            break  # phụ lục đánh số riêng
        m = ROMAN_HEAD.match(st)
        if m and m.group(1) in ROMAN:
            val = ROMAN[m.group(1)]
            if val != prev_roman + 1:
                where = f"ngay sau mục {names[prev_roman]}" if prev_roman else "ở đầu"
                rep.add("error", "numbering", f"mục La Mã {m.group(1)} đứng {where} (trùng hoặc nhảy số)", n)
            prev_roman, prev_arabic = val, 0
            continue
        m = ARABIC_HEAD.match(st)
        if m and (st.startswith("#") or st.startswith("**")):
            val = int(m.group(1))
            if val != prev_arabic + 1:
                where = f"ngay sau mục con {prev_arabic}" if prev_arabic else "ở đầu mục La Mã"
                rep.add("error", "numbering", f"mục con {val} đứng {where} (trùng hoặc nhảy số)", n)
            prev_arabic = val


def check_dates(lines, rep: Report) -> None:
    for n, s in lines:
        for d, m, y in DATE.findall(s):
            try:
                date(int(y), int(m), int(d))
            except ValueError:
                rep.add("error", "date", f"ngày không tồn tại: {d}/{m}/{y}", n)


def check_money(body, summary, computed: dict | None, rep: Report) -> None:
    if computed is None:
        rep.add("warning", "money", "không có computed.json, bỏ qua đối chiếu số tiền")
        return
    allowed = set(computed.get("all_amounts", []))
    allowed_words = {norm_words(vnd_words(a)) for a in allowed}
    grand = computed["grand_total"]
    foreign_ok = {round(float(r[k]), 2) for r in computed.get("items", []) if r.get("currency", "VND") != "VND"
                  for k in ("unit_price", "foreign_amount") if r.get(k) is not None}
    if computed.get("fx_total"):
        foreign_ok.add(round(float(computed["fx_total"]["amount"]), 2))
    seen_grand = False
    for part, lines in (("body", body), ("summary", summary)):
        paras = paragraphs(lines)
        for n, s in paras:
            for w in WORDS.findall(s):
                if norm_words(w) not in allowed_words:
                    hint = ""
                    if norm_words(w) != norm_words(computed["grand_total_words"]):
                        hint = f"; tổng đã tính đọc là: {computed['grand_total_words']}"
                    rep.add("error", "words", f"bằng chữ '{w.strip()}' không khớp số tiền nào đã tính{hint}", n)
            for label, tok in TOTAL_LINE.findall(s):
                val = int(re.sub(r"[.,]", "", tok.rstrip(".,")) or 0)
                if val != grand:
                    rep.add("error", "money", f"dòng 'Tổng {label}' ghi {tok.rstrip('.,')} khác tổng đã tính "
                                              f"{computed['grand_total_display']}", n)
            for num, unit in SHORT_MONEY.findall(s):
                decimals = len(num.split(",")[1]) if "," in num else 0
                value = float(num.replace(",", ".")) * SCALE[unit]
                half = 0.5 * SCALE[unit] / 10 ** decimals
                if not any(abs(a - value) <= half for a in allowed):
                    rep.add("warning", "money", f"số viết gọn '{num} {unit}' không làm tròn ra số tiền nào đã tính", n)
            for whole, frac, cur in FOREIGN.findall(s):
                value = round(float(whole.replace(".", "") + (frac.replace(",", ".") if frac else "")), 2)
                if value not in foreign_ok:
                    rep.add("warning", "money", f"số ngoại tệ {whole}{frac} {cur} không có trong computed.json", n)
        for n, s in lines:
            for tok in NUMBER.findall(s):
                val = int(re.sub(r"[.,]", "", tok))
                if val == grand:
                    seen_grand = seen_grand or part == "body"
                elif val >= 1_000_000 and val not in allowed:
                    rep.add("warning", "money", f"số {tok} không có trong computed.json; số tiền phải lấy từ compute_budget.py", n)
    if not seen_grand:
        rep.add("error", "money", f"không thấy tổng kinh phí {computed['grand_total_display']} trong tờ trình")


def check_legal_basis_lines(body, rep: Report) -> None:
    """Dòng Căn cứ: từ hai đến năm dòng, dòng giữa kết bằng chấm phẩy, dòng cuối kết bằng dấu phẩy."""
    # chỉ xét phần trước câu dẫn "kính trình ... cụ thể như sau", và không xét gạch đầu dòng
    lead = next((n for n, s in body if re.search(r"kính trình.*cụ thể như sau", plain(s), re.IGNORECASE)), None)
    rows = [(n, plain(s)) for n, s in body
            if (lead is None or n < lead) and not s.lstrip().startswith(("-", "*", "+", "|"))
            and re.match(r"^\W*Căn cứ\b", plain(s))]
    if not rows:
        return
    if not 2 <= len(rows) <= 5:
        rep.add("warning", "legal-basis", f"có {len(rows)} dòng Căn cứ; khuôn đề xuất từ hai đến năm dòng", rows[0][0])
    for n, s in rows[:-1]:
        if not s.endswith(";"):
            rep.add("warning", "legal-basis", "dòng Căn cứ giữa nên kết bằng dấu chấm phẩy", n)
    if not rows[-1][1].endswith(","):
        rep.add("warning", "legal-basis", "dòng Căn cứ cuối nên kết bằng dấu phẩy", rows[-1][0])


def check_legal(lines, rep: Report) -> None:
    entries = json.loads(LEGAL_FILE.read_text(encoding="utf-8"))["entries"]
    for n, s in lines:
        for e in entries:
            if e["pattern"] in s:
                level = "error" if e["status"] == "superseded" else "warning"
                rep.add(level, "legal", f"{e['name']} ({e['pattern']}): {e['replaced_by']}", n)


def check_slots(lines, rep: Report) -> None:
    for n, s in lines:
        for m in SLOT.findall(s):
            if not HTML_TAG.match(m):
                rep.add("error", "slot", f"ô chưa điền {m}", n)
        for m in PENDING.findall(s):
            rep.add("warning", "pending", f"còn {m}, chỉ Giám đốc điền", n)


def run(memo: Path, computed: dict | None, type_key: str, funding: str | None) -> Report:
    spec = json.loads(TYPES_FILE.read_text(encoding="utf-8"))["types"][type_key]
    lines, summary = memo_lines(memo.read_text(encoding="utf-8"))
    rep = Report()
    if computed and funding and computed.get("funding") != funding:
        rep.add("error", "funding", f"nhánh nguồn vốn '{funding}' khác nhánh trong computed.json "
                                    f"'{computed.get('funding')}'")
    check_blocks(lines, spec, funding, rep)
    check_numbering(lines, rep)
    check_legal_basis_lines(lines, rep)
    check_dates(lines + summary, rep)
    check_money(lines, summary, computed, rep)
    check_legal(lines, rep)
    check_slots(lines + summary, rep)
    return rep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("memo")
    ap.add_argument("--budget", help="computed.json do compute_budget.py sinh")
    ap.add_argument("--type", default="investment-procurement")
    ap.add_argument("--funding", choices=["operating", "capital"])
    args = ap.parse_args(argv)
    types = json.loads(TYPES_FILE.read_text(encoding="utf-8"))["types"]
    if args.type not in types:
        print(f"chưa có khuôn cho loại '{args.type}'; có: {sorted(types)}", file=sys.stderr)
        return 1
    computed = json.loads(Path(args.budget).read_text(encoding="utf-8")) if args.budget else None
    funding = args.funding or (computed or {}).get("funding")
    rep = run(Path(args.memo), computed, args.type, funding)
    for item in rep.items:
        print(json.dumps(item, ensure_ascii=False), file=sys.stderr)
    errs, warns = rep.count("error"), rep.count("warning")
    pending = sum(1 for i in rep.items if i["check"] == "pending")
    print(f"{'ĐẠT' if errs == 0 else 'CHƯA ĐẠT'}: {errs} lỗi, {warns} cảnh báo, "
          f"trong đó {pending} ô ⟨chờ chốt⟩ ({args.memo})")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
