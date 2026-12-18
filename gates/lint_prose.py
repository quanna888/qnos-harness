"""Soát văn — bốn phép kiểm tất định chạy trên CHÍNH đoạn văn trợ lý vừa viết.

Cấu phần 1 của ticket "Máy dò cho luật về chữ và cửa ra cho kho luật" (project
Harness vận hành vault). Mọi phép kiểm khác của harness đều móc vào lời gọi công
cụ hoặc vào file đã ghi, nên luật về chữ trong câu trả lời không có máy nào nhìn
thấy; đây là máy đó.

Bốn phép kiểm, mỗi phép trỏ về đúng một luật đang có:
  1. `english-term`  — từ tiếng Anh dùng lần đầu mà không giải nghĩa
                       (Tầng 3, ~/.claude/rules/common/communication-style.md)
  2. `bare-code`      — mã đứng trơ không kèm tên: mã tự chế (W2, P1, G3) và cả
                       mã có thật mà thiếu tên đi kèm (C06 không nói là Cục nào)
                       (luật nền 4, QN OS/.claude/rules/vault-c-file-standard.md)
  3. `em-dash`        — dấu gạch ngang dài nằm giữa câu
                       (Tầng 5, communication-style.md)
  4. `bare-reference` — tham chiếu trần: "mục 7", "bảng trên", không kèm tên
                       (luật nền 4, vault-c-file-standard.md)

CHẾ ĐỘ ĐẾM là mặc định: hàm này chỉ trả danh sách, không chặn ai. Nghiệm thu 1a
của ticket đòi đo tỷ lệ báo nhầm trên vết thật rồi nuôi danh sách miễn trừ trước
khi bật chặn ở bước 1b.

Phần lõi là hàm thuần trên chuỗi, kiểm bằng bộ đề evals/deterministic/test_lint_prose.py.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

# Từ tiếng Anh nhận diện bằng hình thái đuôi — giữ độ chính xác cao, chấp nhận
# bỏ sót: máy này để ĐẾM, báo nhầm nhiều thì Giám đốc tắt cả cổng.
EN_SUFFIXES = ("ing", "tion", "sion", "ment", "ness", "able", "ible", "ity",
               "ive", "ology", "ware", "less", "ship", "ance", "ence")

# Hạt giống: từ tiếng Anh hay quay lại trong phiên vault mà đuôi không bắt được.
EN_SEEDS = frozenset({
    "hook", "gate", "prompt", "agent", "skill", "framework", "pipeline",
    "dashboard", "commit", "repo", "template", "harness", "token", "context",
    "workflow", "backlog", "roadmap", "insight", "baseline", "checklist",
    "benchmark", "dataset", "feature", "release", "deploy", "stack", "cache",
    "trace", "score", "linter", "runtime", "payload", "endpoint", "scope",
})

# Miễn trừ: từ đã có nhà trong vault (đăng ký ở entity-names hoặc có bảng thuật
# ngữ riêng), và từ tiếng Việt không dấu trùng dạng tiếng Anh. Danh sách này
# được NUÔI trong tuần chạy chế độ đếm; sửa ở đây rồi phát hành lại.
EXEMPT_TERMS = frozenset({
    # tên riêng và nhãn đã đăng ký
    "claude", "python", "git", "github", "markdown", "json", "yaml", "html",
    "bash", "macos", "launchd", "opus", "sonnet", "haiku", "fable",
    # từ vựng làm việc hằng ngày của Giám đốc — đã dùng ổn định, không đòi giải
    # nghĩa lại mỗi lượt (lần đo đầu trên 478 lượt cho thấy đây là nguồn báo
    # nhầm lớn nhất của phép kiểm này)
    "commit", "repo", "branch", "merge", "push", "pull", "option", "script",
    "log", "folder", "code", "test", "build", "release", "backup",
    # tên mục cố định của khuôn ticket wayfinder (quy ước tracker của vault)
    "question", "resolution", "destination", "notes",
    # tiếng Việt không dấu / viết tắt quen
    "am", "an", "ban", "cam", "can", "cao", "con", "cha", "chi", "cho", "co",
    "do", "em", "ha", "hai", "he", "hen", "hoa", "khi", "la", "lo", "ma",
    "mai", "mo", "mot", "na", "no", "os", "pha", "phi", "qua", "ta", "tam",
    "tha", "thi", "tho", "toi", "tra", "va", "xa",
})

# Mã không bao giờ đòi tên đi kèm: nhãn kỳ thời gian quen dùng trong kinh doanh
# (T1 tới T12 là tháng, H1 và H2 là nửa năm, Q1 tới Q4 là quý) và thang bậc AaaS
# T1 tới T4. Lần đo đầu bắt nhầm cả "T8" nghĩa là tháng 8 lẫn "H2" nghĩa là nửa
# cuối năm.
EXEMPT_CODES = (frozenset(f"T{i}" for i in range(1, 13))
                | frozenset(f"Q{i}" for i in range(1, 5))
                | frozenset({"H1", "H2"}))

# Danh từ chỉ đơn vị đứng ngay trước mã thì mã đã có tên: "Cục C06".
ORG_LABELS = ("cục", "bộ", "phòng", "ban", "tổ", "đội", "trung tâm", "vụ", "chi nhánh")

_GLOSSARY_CACHE: dict = {}

WORD_RE = re.compile(r"[A-Za-z][A-Za-z-]{2,}")
CODE_RE = re.compile(r"(?<![A-Za-z0-9-])([A-Z]\d{1,2})(?![A-Za-z0-9-])")
# Mã dạng chữ, gạch, số ("TV-122", "FIN-01"): phép kiểm `dash-code` của bài học lặp về
# mã đứng trơ trong chat. Tên chuẩn kỹ thuật cùng dạng không phải mã tự đặt.
DASH_CODE_RE = re.compile(r"(?<![\w/.-])([A-Z]{1,4}-\d{1,4})(?![\w-])")
EXEMPT_DASH_PREFIXES = ("SHA-", "UTF-", "ISO-", "MD-", "COVID-", "RFC-", "GPT-")
# Tên file của dự án nhắc mà không kèm link: phép kiểm `file-no-link`.
FILE_EXT = r"(?:md|html|json|jsonl|py|js|mjs|yaml|yml|csv|xlsx|pptx|docx|pdf)"
TICKED_FILE_RE = re.compile(rf"`([^`\n]{{1,200}}\.{FILE_EXT})`")
BARE_FILE_RE = re.compile(rf"(?<![\w.-])[\w./()-]*\w\.{FILE_EXT}\b")
LINKED_RE = (re.compile(r"```.*?```", re.DOTALL), re.compile(r"\[\[[^\]]*\]\]"),
             re.compile(r"\[[^\]]*\]\((?:[^()]|\([^)]*\))*\)"), re.compile(r"https?://\S+"))
DASH_RE = re.compile(r"[—–]")
BARE_REF_RE = re.compile(
    r"\b(mục|phần|bảng|hình|chương|dòng)\s+(?:\d+|trên|dưới|vừa rồi)\b", re.IGNORECASE)
GLOSS_RE = re.compile(r"nghĩa là|tức là|gọi là|hiểu là|viết tắt", re.IGNORECASE)
# Ba lối giải nghĩa tại chỗ mà lần đo trên vết ngày 13/11/2026 cho thấy máy bỏ sót
# (16 trên 20 phát hiện rút mẫu là báo nhầm, phần lớn rơi vào ba lối này):
#   - ngoặc giải nghĩa đứng sau cả cụm tiếng Anh, có thể cách một dấu in đậm:
#     "**Trace** (đường đi…)", "Developer experience index (điểm…)"
#   - định nghĩa đứng sau dấu hai chấm: "Mutation score: đo xem kiểm thử…"
#   - tiếng Việt trước, tiếng Anh nằm trong ngoặc: "một vết (trace)"
PAREN_AFTER_RE = re.compile(r"[A-Za-z0-9 &-]{0,40}\*{0,2}\s*\(")
COLON_AFTER_RE = re.compile(r"[A-Za-z0-9 &-]{0,40}\*{0,2}:\*{0,2}[ \t]+\S")
PAREN_BEFORE_RE = re.compile(r"\([A-Za-z0-9 &-]{0,40}$")
CAP_WORD_RE = re.compile(r"[A-Z][A-Za-z0-9]*")
# Cụm tiếng Anh chỉ được coi là "tên mục kèm định nghĩa sau dấu hai chấm" khi nó mở
# đầu dòng hoặc mở đầu một mục liệt kê: phía trước chỉ có dấu đầu dòng, số thứ tự và
# chữ tiếng Anh của chính cụm đó. "Lưu ý về pipeline: …" không thuộc dạng này.
LINE_LEAD_RE = re.compile(r"[\s\-*|>#\d.)]*[A-Za-z0-9 &-]*")
# Hai vế của một dấu khoảng: số ("247–249") hoặc ký hiệu một hai chữ cái ("n–1").
RANGE_SIDE_RE = re.compile(r"\d+|[A-Za-z]{1,2}")
SENTENCE_START_RE = re.compile(r"(?:^|[.!?:;]\s*|\n[\s\-*|>#\d.)]*)$")
# Nhãn đứng ngay trước mã cho biết mã là tọa độ ô bảng tính, không phải mã tự chế.
CELL_LABEL_RE = re.compile(r"(?:^|\s)ô$", re.IGNORECASE)

# Vùng không phải văn xuôi: đoạn mã, mã trong dòng, wikilink, đường dẫn, URL.
MASK_PATTERNS = [
    re.compile(r"```.*?```", re.DOTALL),
    re.compile(r"`[^`]*`"),
    re.compile(r"\[\[[^\]]*\]\]"),
    re.compile(r"\[[^\]]*\]\([^)]*\)"),
    re.compile(r"https?://\S+"),
    # Tên mục trích trong ngoặc kép: dấu gạch ngang dài trong đó là của TÊN, không
    # phải của câu đang viết.
    re.compile(r"«[^»]*»"),
    re.compile(r"\"[^\"\n]{0,120}\""),
    re.compile(r"[~./][\w./~-]*\.\w{1,5}\b"),
    re.compile(r"\S*/\S+"),
]


def _has_vietnamese_mark(word: str) -> bool:
    """Từ có dấu tiếng Việt thì chắc chắn không phải từ tiếng Anh."""
    return any(unicodedata.combining(c) for c in unicodedata.normalize("NFD", word)) \
        or "đ" in word.lower()


def mask_non_prose(text: str) -> str:
    """Thay mọi vùng không phải văn xuôi bằng dấu cách, GIỮ NGUYÊN độ dài chuỗi
    để vị trí tìm được vẫn trỏ đúng vào bản gốc."""
    masked = text
    for pattern in MASK_PATTERNS:
        masked = pattern.sub(lambda m: " " * len(m.group(0)), masked)
    return masked


def _terms_from_table(lines: list[str], columns: tuple[int, ...],
                      only_after: str | None = None) -> set[str]:
    """Bóc từ trong các cột đã chỉ của mọi dòng bảng. `only_after` giới hạn phạm
    vi vào phần sau một tiêu đề mục, dùng cho các bảng thuật ngữ nằm cuối file."""
    names: set[str] = set()
    active = only_after is None
    for line in lines:
        if line.startswith("#"):
            active = only_after is not None and only_after in line
            continue
        if not active or not line.startswith("|"):
            continue
        cells = line.strip().strip("|").split("|")
        for idx in columns:
            if idx < len(cells):
                names.update(w.lower() for w in WORD_RE.findall(cells[idx]))
    return names


def build_glossary(vault_root: Path) -> set[str]:
    """Dựng sổ từ vựng ĐÃ CÓ NHÀ trong vault: từ nào đã được một sổ hoặc một bảng
    thuật ngữ định nghĩa thì lần dùng sau không phải giải nghĩa lại.

    Ba nguồn, đúng ba nơi vault đã giao chủ quyền: sổ tên thực thể (cột Canonical
    và cột Alias), sổ thuật ngữ nghiệp vụ, kho căn cứ, cộng mọi mục "Bảng thuật
    ngữ" trong các file `(C)`. Quét cả vault nên chạy trong ca đêm rồi ghi ra tệp
    sổ; phiên thường chỉ đọc tệp đó.
    """
    names: set[str] = set()
    ontology = vault_root / "06 Ontology"
    for rel, cols in ((("06 Ontology", "entity-names.md"), (0, 1)),
                      (("06 Ontology", "domain-glossary.md"), (0,)),
                      (("06 Ontology", "foundations.md"), (0, 1))):
        try:
            names |= _terms_from_table(
                vault_root.joinpath(*rel).read_text(encoding="utf-8").splitlines(), cols)
        except OSError:
            continue
    for path in vault_root.rglob("(C)*.md"):
        if "/98 Ignore/" in str(path) or ontology in path.parents:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        if "## Bảng thuật ngữ" not in "\n".join(lines[:400]):
            continue
        names |= _terms_from_table(lines, (0,), only_after="Bảng thuật ngữ")
    return names


def save_glossary(path: Path, names: set[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(names), ensure_ascii=False), encoding="utf-8")


def load_glossary(path: Path) -> frozenset[str]:
    """Đọc tệp sổ từ vựng do ca đêm dựng. Chưa có tệp thì trả tập rỗng và phép
    kiểm tự nới, không cản việc."""
    if path in _GLOSSARY_CACHE:
        return _GLOSSARY_CACHE[path]
    try:
        names = frozenset(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        names = frozenset()
    _GLOSSARY_CACHE[path] = names
    return names


def _is_prose_line(line: str) -> bool:
    """Dòng này có phải văn xuôi không. Bảng, tiêu đề, trích dẫn, nhãn đầu dòng
    và dòng mang tên file đều dùng dấu gạch ngang dài đúng quy ước vault."""
    stripped = line.lstrip()
    if not stripped or stripped[0] in "|#>-*0123456789":
        return False
    return "(C)" not in line and ".md" not in line


def _reference_named(line: str, end: int) -> bool:
    """Tham chiếu có kèm TÊN thì không phải tham chiếu trần. Tên ở đây phải là
    tên đặt trong ngoặc kép hoặc ngoặc kép nhọn, không tính danh từ chung kiểu
    "của tài liệu" — người đọc lạnh vẫn phải đoán đó là tài liệu nào.
    Dòng mang tên file đã bị lọc từ trước bằng _is_prose_line."""
    after = line[end:end + 30].lstrip()
    if after.startswith(("«", '"', "“")):
        return True
    return any(q in line for q in ("«", '"', "“"))


def _code_named(text: str, start: int, end: int) -> bool:
    """Mã có tên đi kèm thì không phải mã đứng trơ. Hai lối đặt tên đều tính:
    ngoặc giải nghĩa ngay sau ("C06 (Bộ Công an)"), và danh từ chỉ đơn vị đứng
    ngay trước ("Cục C06")."""
    before = text[max(0, start - 20):start].strip().lower()
    if before.endswith(ORG_LABELS) or CELL_LABEL_RE.search(before):
        return True
    if re.match(r"\.\d", text[end:end + 2]):      # số phiên bản: "V4.3"
        return True
    return _glossed(text, start, end)


def _glossed(text: str, start: int, end: int) -> bool:
    """Từ có được giải nghĩa tại chỗ không: ngoặc đơn ngay sau, hoặc một trong
    các lối dẫn nghĩa nằm trong cửa sổ 120 ký tự quanh từ."""
    after = text[end:end + 120]
    # Ngoặc hay dấu hai chấm chỉ tính là giải nghĩa khi phần đi sau có chữ tiếng
    # Việt: "active developer (GitHub)" là ngoặc ghi nguồn, từ vẫn đứng trơ.
    lead = PAREN_AFTER_RE.match(after) or COLON_AFTER_RE.match(after)
    if lead and _has_vietnamese_mark(re.split(r"[)\n]", after[lead.end() - 1:])[0][:80]):
        if lead.re is PAREN_AFTER_RE:
            return True
        line_before = text[text.rfind("\n", 0, start) + 1:start]
        if LINE_LEAD_RE.fullmatch(line_before):
            return True
    if PAREN_BEFORE_RE.search(text[max(0, start - 42):start]):
        return True
    return bool(GLOSS_RE.search(text[max(0, start - 120):end + 120]))


def _in_proper_name(text: str, start: int, end: int) -> bool:
    """Từ viết hoa đứng liền một từ viết hoa khác là một phần của TÊN RIÊNG nhiều
    từ ("DX AI Measurement Framework"), không phải thuật ngữ cần giải nghĩa."""
    if not text[start:start + 1].isupper():
        return False
    # Từ kế bên lấy theo khoảng trắng rồi mới xét, để chữ có dấu ("Mới") không bị cắt
    # thành một chữ cái ASCII viết hoa.
    nxt = re.match(r" (\S+)", text[end:end + 30])
    if nxt and CAP_WORD_RE.fullmatch(nxt.group(1).rstrip(".,;:)")):
        return True
    before = text[max(0, start - 60):start]
    prev = re.search(r"(\S+) $", before)
    if not (prev and CAP_WORD_RE.fullmatch(prev.group(1))):
        return False
    # Từ viết hoa đứng đầu câu ("Xem Dashboard") chỉ là chữ đầu câu, không phải tên riêng.
    return not SENTENCE_START_RE.search(before[:prev.start()])


def _english_terms(masked: str, canonical: frozenset[str]) -> list[dict]:
    hits, seen = [], set()
    for m in WORD_RE.finditer(masked):
        word = m.group(0)
        low = word.lower()
        if low in seen or _has_vietnamese_mark(word):
            continue
        if low in EXEMPT_TERMS or low in canonical:
            continue
        if "-" in low:      # định danh ghép: tên repo, tên skill, tên khung — là TÊN, không phải từ
            continue
        if not (low.endswith(EN_SUFFIXES) or low in EN_SEEDS):
            continue
        seen.add(low)
        if _glossed(masked, m.start(), m.end()) \
                or _in_proper_name(masked, m.start(), m.end()):
            continue
        hits.append({"kind": "english-term", "term": word,
                     "quote": masked[max(0, m.start() - 40):m.end() + 40].strip()})
    return hits


def _blank(text: str, patterns) -> str:
    for pattern in patterns:
        text = pattern.sub(lambda m: " " * len(m.group(0)), text)
    return text


def files_without_link(text: str) -> list[dict]:
    """Tên file nhắc trong văn mà không nằm trong link markdown hay wikilink. Tên bọc
    trong nháy ngược tính cả cụm, vì tên file của vault có dấu cách."""
    plain = _blank(text or "", LINKED_RE)
    hits = [{"kind": "file-no-link", "term": m.group(1),
             "quote": plain[max(0, m.start() - 40):m.end() + 20].strip()}
            for m in TICKED_FILE_RE.finditer(plain)]
    rest = _blank(plain, (re.compile(r"`[^`\n]*`"),))
    hits += [{"kind": "file-no-link", "term": m.group(0),
              "quote": rest[max(0, m.start() - 40):m.end() + 20].strip()}
             for m in BARE_FILE_RE.finditer(rest)]
    return hits


def lint(text: str, canonical: frozenset[str] = frozenset()) -> list[dict]:
    """Soát một đoạn văn trợ lý. Trả danh sách phát hiện, mỗi phát hiện một dict
    {kind, term, quote}; đoạn sạch trả danh sách rỗng."""
    masked = mask_non_prose(text or "")
    hits = _english_terms(masked, canonical)
    for m in CODE_RE.finditer(masked):
        if m.group(1) in EXEMPT_CODES or _code_named(masked, m.start(), m.end()):
            continue
        hits.append({"kind": "bare-code", "term": m.group(1),
                     "quote": masked[max(0, m.start() - 40):m.end() + 40].strip()})
    for m in DASH_CODE_RE.finditer(masked):
        if m.group(1).startswith(EXEMPT_DASH_PREFIXES) or _code_named(masked, m.start(), m.end()):
            continue
        hits.append({"kind": "dash-code", "term": m.group(1),
                     "quote": masked[max(0, m.start() - 40):m.end() + 40].strip()})
    hits += files_without_link(text)
    # Hai phép kiểm còn lại soát TỪNG DÒNG văn xuôi: bảng, tiêu đề, nhãn đầu dòng
    # và dòng mang tên file dùng dấu gạch ngang dài theo đúng quy ước đặt tên vault,
    # nên soi cả dòng đó chỉ đẻ ra báo nhầm.
    # Phép kiểm chạy trên dòng ĐÃ CHE, nhưng câu hỏi "tham chiếu có kèm tên không"
    # phải hỏi trên dòng GỐC: chính dấu ngoặc kép bọc tên đã bị che đi ở bản trên.
    for line, raw in zip(masked.splitlines(), (text or "").splitlines()):
        if not _is_prose_line(line):
            continue
        for m in DASH_RE.finditer(line):
            # Gạch nối liền hai số hoặc hai ký hiệu ("247–249", "n–1") là dấu
            # khoảng, không phải dấu ngắt câu.
            left = re.search(r"\w+$", line[:m.start()])
            right = re.match(r"\w+", line[m.end():])
            if left and right and RANGE_SIDE_RE.fullmatch(left.group(0)) \
                    and RANGE_SIDE_RE.fullmatch(right.group(0)):
                continue
            hits.append({"kind": "em-dash", "term": m.group(0),
                         "quote": line[max(0, m.start() - 40):m.end() + 40].strip()})
        for m in BARE_REF_RE.finditer(line):
            if _reference_named(raw, m.end()):
                continue
            hits.append({"kind": "bare-reference", "term": m.group(0),
                         "quote": line[max(0, m.start() - 40):m.end() + 40].strip()})
    return hits


def main() -> None:
    """Soát một file văn bản từ dòng lệnh — dùng để thử tay một đoạn."""
    if len(sys.argv) < 2:
        print("dùng: python3 -m gates.lint_prose <file>")
        raise SystemExit(2)
    from llmops.config import GLOSSARY_FILE
    found = lint(Path(sys.argv[1]).read_text(encoding="utf-8"), load_glossary(GLOSSARY_FILE))
    for hit in found:
        print(f"{hit['kind']}: {hit['term']} — {hit['quote'][:90]}")
    print(f"tổng: {len(found)} phát hiện")


if __name__ == "__main__":
    main()
