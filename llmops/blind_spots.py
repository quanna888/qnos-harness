"""Máy dò điểm mù — hạng mục 4 ticket Nhịp bảo trì đêm: mục «máy biết là mình
không biết», in khi chạy `make tables`, hiện thực nhánh «chưa đủ fact» của luật take
vs fact (QN OS/.claude/rules/vault-take-vs-fact.md) bằng ba máy dò tất định:

  1. SỔ SỐNG CŨ    — file loai: so-song (nội dung phải lớn dần qua các phiên)
                     quá NGUONG_SO_SONG_NGAY không ai đụng → vùng tri thức nguội.
  2. NHÃN TREO     — TODO/FIXME nằm trong file trạng thái (ngoài vùng miễn và
                     ngoài Backlog — nhà hợp lệ của việc chờ) → mệnh đề dang dở.
  3. WIKILINK GÃY  — liên kết trỏ file không tồn tại → nguồn được viện dẫn
                     mà vault không có, hai nơi vênh nhau về sự tồn tại.

Ba máy dò cấp kho (ticket Hai máy dò cấp kho) làm việc trên quan hệ giữa nhiều
file thay vì một file, nên chúng lấy dữ liệu từ hai module riêng:

  4. FILE MỒ CÔI      — file (C) không có liên kết đi vào (llmops/wikilink_adjacency.py).
  5. CÔ LẬP HAI CHIỀU — file khai objective mà rỗng cả hai chiều liên kết.
  6. LỆCH DẤU CHUẨN   — file chấm sạch dưới bộ chuẩn nay đã đổi (llmops/standard_ledger.py).

Máy dò thứ bảy hiện thực hạng mục 5 (phiếu nguồn) của cùng ticket, mượn cơ chế
canh lệch của Qoder Repo Wiki (căn cứ `qoder-repo-wiki`) rút về mức file:

  7. NGUỒN ĐỔI        — file (C) khai phiếu nguồn trong frontmatter (sources:
                     danh sách nguồn · sources_checked: mốc tra nguồn web ·
                     intent_notes: ghi chú định hướng để sinh lại). Nguồn local
                     có commit mới hơn lần sửa cuối của file đích, nguồn web có
                     mốc tra già quá URL_SOURCE_STALE_DAYS, hoặc nguồn khai mà
                     không tồn tại → một dòng điểm mù. Máy chỉ BÁO — việc sinh
                     lại chạy trong phiên có người ra lệnh, đọc phiếu làm đầu bài.

Máy dò thứ tám hiện thực nhịp BẢO TRÌ của luật kho căn cứ (vault-foundations):

  8. KHO CĂN CỨ       — ba phép đếm trên `06 Ontology/foundations.md`:
                     (a) căn cứ tự chế: khối Căn cứ trong tài liệu nêu khóa
                     không có trong kho (lọt lint lúc viết, hoặc mục kho bị xóa
                     sau khi tài liệu đã trỏ); (b) căn cứ mồ côi: mục kho không
                     có tham chiếu nào sau FOUNDATION_QUARANTINE_DAYS ngày kể
                     từ commit đầu đưa khóa vào kho → đề xuất xóa (luật tinh
                     gọn); (c) nháp hết hạn: mục nháp chỉ một tài liệu trỏ sau
                     cùng thời hạn → đề xuất xóa. Máy chỉ BÁO — quyền xóa/giữ
                     là của Giám đốc.

Hai luật cứng của mục điểm mù:

  - «cấm dòng mơ hồ» — mọi dòng đi qua blind_spot_rows(); không có tên file/nguồn
    cụ thể là ValueError, không bao giờ ra báo cáo.
  - «mỗi dòng một sự kiện» — một sự kiện chỉ được chiếm một dòng dù nó chạm bao
    nhiêu file. Bộ chuẩn đổi dấu là ca mẫu: nó là MỘT sự kiện nhưng làm lệch cả
    trăm file, nên stamp_drift_rows() gộp lại thành một dòng kèm số file và cách
    lấy danh sách đầy đủ, thay vì để một sự kiện đẩy các loại điểm mù khác xuống
    dưới đáy báo cáo.

Mỗi máy dò có trần dòng; không LLM, chạy trong ca đêm tất định.
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmops.config import EXEMPT_SEGMENTS, VAULT_ROOT, VAULT_QN_OS

LIVING_DOC_STALE_DAYS = 30
URL_SOURCE_STALE_DAYS = 90    # khớp cửa sổ nguồn 3 tháng của luật tra nguồn AI
FOUNDATION_QUARANTINE_DAYS = 90   # «một quý» của nhịp BẢO TRÌ luật kho căn cứ
CAP_PER_DETECTOR = 8
INLINE_NAMES_CAP = 3   # tới ngần này file thì gọi tên từng file, đông hơn thì gộp và trỏ danh sách

_DETECTOR_LABELS = {"so-song-cu": "sổ sống nguội", "nhan-treo": "nhãn treo",
         "wikilink-gay": "liên kết gãy", "mo-coi": "file mồ côi",
         "co-lap": "cô lập hai chiều", "lech-dau": "lệch dấu chuẩn",
         "nguon-doi": "nguồn đổi", "can-cu-tu-che": "căn cứ tự chế",
         "can-cu-mo-coi": "căn cứ mồ côi", "can-cu-nhap-het-han": "căn cứ nháp quá hạn"}


# ---------------------------------------------------------------- hàm thuần

def is_living_doc(text: str) -> bool:
    """Sổ sống còn mở: loai so-song và chưa đóng (ticket closed thì không còn phải lớn dần)."""
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not (m and re.search(r'^loai:\s*"?so-song"?\s*$', m.group(1), re.MULTILINE)):
        return False
    return not re.search(r'^status:\s*"?closed"?\s*$', m.group(1), re.MULTILINE)


def find_dangling_labels(text: str) -> list[tuple[int, str]]:
    """Dòng chứa TODO/FIXME đứng như từ riêng (không bắt chuỗi giữa tên hàm)."""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if re.search(r"\b(TODO|FIXME)\b", line):
            out.append((lineno, line.strip()[:100]))
    return out


def find_wikilinks(text: str) -> list[str]:
    """Mọi đích wikilink trong văn bản — bỏ phần #heading và |alias."""
    out = []
    for m in re.finditer(r"\[\[([^\[\]]+?)\]\]", text):
        # trong bảng markdown, pipe của alias bị escape thành \| — trả về pipe thường trước khi tách
        target = m.group(1).replace("\\|", "|").split("|")[0].split("#")[0].strip()
        if target:
            out.append(target)
    return out


def broken_wikilinks(links: list[str], stems: set[str]) -> list[str]:
    """So đích link với kho tên: bỏ đường dẫn, bỏ đuôi .md (Obsidian resolve
    theo tên gốc); giữ nguyên đuôi khác (.pptx, .excalidraw…) để so tên đầy đủ."""
    out = []
    for l in links:
        item_name = l.rsplit("/", 1)[-1]
        if item_name.endswith(".md"):
            item_name = item_name[:-3]
        if item_name not in stems:
            out.append(l)
    return out


def parse_source_ticket(text: str) -> dict | None:
    """Bóc phiếu nguồn từ frontmatter: sources (danh sách) · sources_checked (mốc
    tra nguồn web) · intent_notes (ghi chú định hướng). Không khai sources → None.
    Hàm thuần trên chuỗi — bộ đề máy kiểm được."""
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return None
    fm = m.group(1)
    block = re.search(r"^sources:\s*\n((?:[ \t]+-[^\n]*\n?)+)", fm, re.MULTILINE)
    if not block:
        return None
    sources = []
    for line in block.group(1).splitlines():
        entry = line.strip().lstrip("-").strip().strip("\"'")
        if entry:
            sources.append(entry)
    checked = re.search(r"^sources_checked:\s*[\"']?(\d{4}-\d{2}-\d{2})[\"']?\s*$", fm, re.MULTILINE)
    notes = re.search(r"^intent_notes:\s*(.+)$", fm, re.MULTILINE)
    return {"sources": sources,
            "sources_checked": checked.group(1) if checked else None,
            "intent_notes": notes.group(1).strip().strip("\"'") if notes else None}


def is_url_source(entry: str) -> bool:
    return entry.startswith(("http://", "https://"))


def source_newer(source_ts: float, target_ts: float) -> bool:
    """Nguồn đổi sau lần sửa cuối của file đích thì file đích có thể lỗi thời."""
    return source_ts > target_ts


def url_source_stale(checked: str, now: datetime, cap_days: int) -> int | None:
    """Tuổi mốc tra của nguồn web nếu vượt trần, không thì None; mốc hỏng → None
    (dòng lỗi định dạng do parse phía trên lo, không báo oan ở đây)."""
    try:
        age = (now - datetime.strptime(checked, "%Y-%m-%d")).days
    except (ValueError, TypeError):
        return None
    return age if age > cap_days else None


BACKTICK_TOKEN = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)*)`")
# Vùng không tính là "đang dùng" khi đếm chỗ nhắc khóa căn cứ: ảnh chụp lịch sử,
# thùng rác mềm, khuôn gốc, rác công cụ.
MENTION_EXCLUDES = ("/01 Journals/", "/98 Ignore/", "/99 Templates/", "/.obsidian/",
                    "/node_modules/", "/.venv/", "/.git/")


def mentioned_keys(text: str, kho_keys: set[str]) -> set[str]:
    """Khóa căn cứ được nhắc trong dấu nháy ngược ở bất kỳ đâu trong tài liệu.
    Ghi chú nghiên cứu, ticket, backlog dùng khóa mà không có mục Căn cứ vẫn là đang dùng."""
    return {k for k in BACKTICK_TOKEN.findall(text) if k in kho_keys}


def _mention_files(harness_root: Path):
    """Tài liệu sống của vault (cả 00 Notes, tasks), agent và bản gốc luật của harness
    (bản gốc đổi trước, bản vật hóa trong vault chỉ đổi theo ở lần make release)."""
    for f in sorted(VAULT_QN_OS.rglob("*.md")):
        if not any(seg in str(f) for seg in MENTION_EXCLUDES):
            yield f
    yield from sorted((harness_root / "agents").glob("*.md"))
    yield from sorted((harness_root / "rules").rglob("*.md"))


def can_cu_keys(text: str) -> list[str]:
    """Khóa căn cứ nêu trong các mục tiêu đề chứa «Căn cứ» của một tài liệu —
    dùng chung regex khóa với lint máy (một sự thật một nơi).

    Ô đầu của dòng bảng Căn cứ luôn là khóa, kể cả khóa một từ (`okr`, `kaizen`)
    hay bắt đầu bằng số (`4dx-execution`) mà KHOA_CAN_CU cố ý không bắt trong văn
    xuôi; đọc ô đó bằng KHO_KEY_ROW để không báo oan căn cứ mồ côi."""
    from gates.lint_document import CAN_CU_HEADER, KHO_KEY_ROW, KHOA_CAN_CU
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("#") and "Căn cứ" in lines[i]:
            j = i + 1
            in_table = False  # chỉ đọc ô đầu trong bảng có khuôn Khóa · Tên · Áp vào đâu
            while j < len(lines) and not lines[j].lstrip().startswith("#"):
                line = lines[j].strip()
                if CAN_CU_HEADER.match(line):
                    in_table = True
                elif not line.startswith("|"):
                    in_table = False
                row = KHO_KEY_ROW.match(line) if in_table else None
                if row:
                    out.append(row.group(1))
                out += [k for k in KHOA_CAN_CU.findall(lines[j]) if not row or k != row.group(1)]
                j += 1
            i = j
        else:
            i += 1
    return out


def foundation_key_rows(kho_keys: set[str], ref_counts: dict[str, int],
                        key_ages_days: dict[str, int | None],
                        quarantine: int = FOUNDATION_QUARANTINE_DAYS) -> list[str]:
    """Dòng điểm mù cho mục kho MỒ CÔI: không tham chiếu nào và đã qua thời gian
    cách ly kể từ commit đầu đưa khóa vào kho. Khóa chưa commit (age None) hoặc
    còn mới → tha, cho căn cứ vừa đăng ký có thời gian được dùng."""
    rows: list[str] = []
    for key in sorted(kho_keys):
        age = key_ages_days.get(key)
        if ref_counts.get(key, 0) == 0 and age is not None and age > quarantine:
            rows.append(blind_spot_rows(
                "can-cu-mo-coi", f"`{key}`",
                f"{age} ngày trong kho mà không tài liệu nào trỏ tới — đề xuất xóa "
                f"(luật tinh gọn); quyền xóa/giữ của Giám đốc"))
    return rows


def foundation_draft_expiry_rows(kho_status: dict[str, str], ref_counts: dict[str, int],
                                 key_ages_days: dict[str, int | None],
                                 quarantine: int = FOUNDATION_QUARANTINE_DAYS) -> list[str]:
    """Mục NHÁP chỉ có đúng một tài liệu trỏ sau thời gian cách ly: đăng ký để dùng
    một lần, chưa ai dùng lại → đề xuất xóa. Mục không ai trỏ đã có máy mồ côi lo."""
    rows: list[str] = []
    for key in sorted(kho_status):
        age = key_ages_days.get(key)
        if ("nháp" in kho_status[key] and ref_counts.get(key, 0) == 1
                and age is not None and age > quarantine):
            rows.append(blind_spot_rows(
                "can-cu-nhap-het-han", f"`{key}`",
                f"{age} ngày còn nháp mà chỉ một tài liệu trỏ tới — đề xuất xóa, "
                f"hoặc Giám đốc duyệt nếu muốn giữ"))
    return rows


def skill_technique_keys(repo_root: Path) -> dict[str, list[str]]:
    """Khóa căn cứ khai theo luật hai đường: frontmatter `techniques:` của skill
    nhà + overlay manifests/skill-foundations.json của skill ngoại. Hai đường này
    tính là THAM CHIẾU khi đếm mục mồ côi, và bị soi khóa tự chế như tài liệu."""
    import json
    out: dict[str, list[str]] = {}
    line_re = re.compile(r"^techniques:\s*\[([^\]]*)\]\s*$", re.MULTILINE)
    for f in sorted((repo_root / "skills").glob("*/SKILL.md")):
        try:
            m = re.match(r"^---\n(.*?)\n---", f.read_text(encoding="utf-8"), re.DOTALL)
        except OSError:
            continue
        if m and (t := line_re.search(m.group(1))):
            out[f.parent.name] = [k.strip() for k in t.group(1).split(",") if k.strip()]
    overlay = repo_root / "manifests" / "skill-foundations.json"
    if overlay.exists():
        try:
            d = json.loads(overlay.read_text(encoding="utf-8"))
            for skill_name, entry in (d.get("skills") or {}).items():
                out[f"overlay:{skill_name}"] = list(entry.get("techniques") or [])
        except (json.JSONDecodeError, OSError):
            pass
    return out


def unknown_key_rows(item_name: str, doc_keys: list[str], kho_keys: set[str]) -> list[str]:
    """Dòng điểm mù cho khóa TỰ CHẾ: tài liệu trỏ khóa không có trong kho."""
    return [blind_spot_rows(
                "can-cu-tu-che", item_name,
                f"khối Căn cứ trỏ «{k}» không có trong kho — đăng ký vào "
                f"06 Ontology/foundations.md hoặc sửa khóa")
            for k in dict.fromkeys(doc_keys) if k not in kho_keys]


def stamp_drift_rows(files: list[str], stamp: str, ledger_hint: str,
                     inline_cap: int = INLINE_NAMES_CAP) -> list[str]:
    """Luật «mỗi dòng một sự kiện» cho máy dò lệch dấu chuẩn.

    Đổi bộ chuẩn là MỘT sự kiện. Đếm theo file thì một lần siết luật đẻ ra cả
    trăm dòng giống hệt nhau, chiếm hết chỗ của các loại điểm mù khác trong báo
    cáo. Ít file thì gọi tên từng file vì tên là thứ dùng được ngay; đông file
    thì một dòng mang số lượng cùng cách lấy danh sách đầy đủ."""
    if not files:
        return []
    tail = f"chấm sạch dưới bộ chuẩn khác dấu hiện hành ({stamp}) — cần đọc lại theo chuẩn mới"
    if len(files) <= inline_cap:
        return [blind_spot_rows("lech-dau", f, tail) for f in files]
    return [blind_spot_rows(
        "lech-dau", ledger_hint,
        f"bộ chuẩn đổi sang dấu {stamp} — {len(files)} file chấm dưới chuẩn cũ cần "
        f"đọc lại; danh sách đầy đủ: python3 -m llmops.standard_ledger")]


def blind_spot_rows(kind: str, source: str, detail: str) -> str:
    """Một dòng điểm mù chuẩn — nguồn rỗng là bug, chặn tại đây."""
    if not source.strip():
        raise ValueError("dòng điểm mù phải mang tên file/nguồn cụ thể")
    return f"[{_DETECTOR_LABELS.get(kind, kind)}] {source} — {detail}"


# ------------------------------------------------------------- máy quét vault

def _last_commit_ts(p: Path) -> float | None:
    """Thời điểm commit cuối chạm file/thư mục p, hỏi repo git chứa nó; ngoài git
    hoặc chưa commit lần nào → mtime (nguồn sửa tay chưa commit vẫn tính là đổi)."""
    run_dir = p if p.is_dir() else p.parent
    try:
        out = subprocess.run(["git", "-C", str(run_dir), "log", "-1", "--format=%ct",
                              "--", str(p)], capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return float(out.stdout.strip())
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    try:
        return p.stat().st_mtime
    except OSError:
        return None


def _resolve_source(entry: str) -> Path:
    """Nguồn khai dạng đường dẫn: `~` nở ra nhà, đường dẫn tương đối neo vào
    gốc AI Brain (VAULT_ROOT) — cùng quy ước với bảng lô khai phiếu đầu."""
    p = Path(entry).expanduser()
    return p if p.is_absolute() else VAULT_ROOT / entry


def source_drift_rows(target: Path, ticket: dict, now: datetime) -> list[str]:
    """Các dòng điểm mù của MỘT file đã khai phiếu nguồn. Ba loại: nguồn khai
    không tồn tại · nguồn local có commit mới hơn lần sửa cuối file đích ·
    nguồn web có mốc tra già quá trần."""
    rows: list[str] = []
    try:
        target_ts = target.stat().st_mtime
    except OSError:
        return rows
    urls = [s for s in ticket["sources"] if is_url_source(s)]
    for entry in ticket["sources"]:
        if is_url_source(entry):
            continue
        p = _resolve_source(entry)
        if not p.exists():
            rows.append(blind_spot_rows("nguon-doi", target.name,
                f"nguồn khai không tồn tại: {entry} — phiếu hỏng thì canh lệch bỏ sót trong im lặng"))
            continue
        ts = _last_commit_ts(p)
        if ts and source_newer(ts, target_ts):
            rows.append(blind_spot_rows("nguon-doi", target.name,
                f"nguồn {p.name} đổi sau lần sửa cuối ({datetime.fromtimestamp(ts):%d/%m/%Y}) — file có thể đang mô tả bản cũ; sinh lại theo phiếu trong frontmatter"))
    if urls:
        if ticket["sources_checked"] is None:
            rows.append(blind_spot_rows("nguon-doi", target.name,
                f"khai {len(urls)} nguồn web mà thiếu sources_checked — không có mốc tra thì không đo được tuổi nguồn"))
        else:
            age = url_source_stale(ticket["sources_checked"], now, URL_SOURCE_STALE_DAYS)
            if age is not None:
                rows.append(blind_spot_rows("nguon-doi", target.name,
                    f"mốc tra nguồn web đã {age} ngày (trần {URL_SOURCE_STALE_DAYS}) — tra lại {urls[0]} trước khi viện dẫn"))
    return rows


def _key_added_ts(kho: Path, key: str) -> float | None:
    """Thời điểm commit ĐẦU TIÊN đưa khóa vào kho căn cứ; chưa commit → None."""
    try:
        out = subprocess.run(["git", "-C", str(kho.parent), "log", "--reverse",
                              "--format=%ct", "-S", f"`{key}`", "--", str(kho)],
                             capture_output=True, text=True, timeout=30)
        first = out.stdout.strip().splitlines()
        return float(first[0]) if out.returncode == 0 and first else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None


def _content_files():
    for f in sorted(VAULT_QN_OS.rglob("*.md")):
        fpath = str(f)
        if any(seg in fpath for seg in EXEMPT_SEGMENTS) or "/.claude/" in fpath \
                or "/tasks/" in fpath:
            continue
        yield f


def scan(now: datetime | None = None) -> list[str]:
    now = now or datetime.now()
    stale_living_docs: list[str] = []
    dangling: list[str] = []
    source_tickets: list[tuple[Path, dict]] = []   # (file đích, phiếu nguồn đã bóc)
    doc_texts: list[tuple[str, str]] = []      # (tên file, toàn văn) — cho máy dò kho căn cứ
    links: list[tuple[str, str]] = []          # (tên file nguồn, đích link)
    stems: set[str] = set()
    for f in VAULT_QN_OS.rglob("*"):
        if f.is_file():
            stems.add(f.stem if f.suffix == ".md" else f.name)

    for f in _content_files():
        try:
            text = f.read_text(encoding="utf-8")
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
        except OSError:
            continue
        if is_living_doc(text):
            age_days = (now - mtime).days
            if age_days > LIVING_DOC_STALE_DAYS:
                stale_living_docs.append(blind_spot_rows(
                    "so-song-cu", f.name,
                    f"{age_days} ngày không cập nhật — sổ sống là file phải lớn dần qua các phiên"))
        if f.name.startswith("(C)") and "Backlog" not in f.name:
            for lineno, line in find_dangling_labels(text)[:3]:
                dangling.append(blind_spot_rows(
                    "nhan-treo", f.name,
                    f"dòng {lineno}: «{line}» — việc chờ phải về Backlog/ticket, mệnh đề dang dở phải có chủ"))
        if f.name.startswith("(C)"):
            for target in find_wikilinks(text):
                links.append((f.name, target))
        ticket = parse_source_ticket(text)
        if ticket and ticket["sources"]:
            source_tickets.append((f, ticket))
        doc_texts.append((f.name, text))

    broken: list[str] = []
    reported: set[tuple[str, str]] = set()
    for item_name, target in links:
        if broken_wikilinks([target], stems) and (item_name, target) not in reported:
            reported.add((item_name, target))
            broken.append(blind_spot_rows(
                "wikilink-gay", item_name,
                f"trỏ [[{target}]] — file này không tồn tại trong vault"))

    # Ba máy dò cấp kho — quét trên quan hệ giữa các file. Bọc riêng vì chúng đọc
    # lại toàn vault: một module cấp kho hỏng không được làm mất ba máy dò trên.
    orphans: list[str] = []
    isolated: list[str] = []
    stamp_drift: list[str] = []
    try:
        from llmops.wikilink_adjacency import summary, filter_isolated, filter_orphans
        b = summary()
        for d in filter_orphans(b["candidates"], b["incoming"], b["dirs_with_index"],
                                 b["dataview_covered"]):
            orphans.append(blind_spot_rows(
                "mo-coi", d,
                "không file nào trỏ tới — tài liệu viết xong mà không mạch nào dùng"))
        for d in filter_isolated(b["candidates"], b["outgoing"], b["incoming"],
                                  set(b["has_objective"]), b["dataview_covered"]):
            isolated.append(blind_spot_rows(
                "co-lap", d,
                "khai objective nhưng không có liên kết vào lẫn ra — tự nhận có vai mà không nối vào đâu"))
    except Exception as e:
        orphans.append(blind_spot_rows("mo-coi", "llmops/wikilink_adjacency.py",
                                   f"máy dò lân cận không chạy được: {e}"))

    try:
        from llmops.standard_ledger import LEDGER_FILE, current_stamp, scan_drift
        ledger_hint = str(LEDGER_FILE.relative_to(LEDGER_FILE.parents[1]))
        stamp_drift += stamp_drift_rows(scan_drift(), current_stamp(), ledger_hint)
    except Exception as e:
        stamp_drift.append(blind_spot_rows("lech-dau", "llmops/standard_ledger.py",
                                     f"máy dò dấu chuẩn không chạy được: {e}"))

    # Máy dò 7 — nguồn đổi: gọi git nên bọc riêng như hai module cấp kho.
    src_drift: list[str] = []
    try:
        for target, ticket in source_tickets:
            src_drift += source_drift_rows(target, ticket, now)
    except Exception as e:
        src_drift.append(blind_spot_rows("nguon-doi", "llmops/blind_spots.py",
                                     f"máy dò nguồn đổi không chạy được: {e}"))

    # Máy dò 8 — kho căn cứ: hai phép đếm trên foundations.md. Không có kho thì
    # tự tắt (fail open); gọi git nên bọc riêng như các module cấp kho.
    can_cu_tu_che: list[str] = []
    can_cu_mo_coi: list[str] = []
    try:
        kho_file = VAULT_QN_OS / "06 Ontology" / "foundations.md"
        if kho_file.exists():
            from gates.lint_document import KHO_KEY_ROW
            kho_status = {m.group(1): ln.strip().strip("|").split("|")[-1].strip("` ").lower()
                          for ln in kho_file.read_text(encoding="utf-8").splitlines()
                          if (m := KHO_KEY_ROW.match(ln))}
            kho_keys = set(kho_status)
            ref_counts: dict[str, int] = {k: 0 for k in kho_keys}
            for item_name, text in doc_texts:
                if item_name == kho_file.name:
                    continue
                doc_keys = can_cu_keys(text)
                can_cu_tu_che += unknown_key_rows(item_name, doc_keys, kho_keys)
                for k in set(doc_keys):
                    if k in ref_counts:
                        ref_counts[k] += 1
            # chỗ nhắc khóa trong tài liệu sống ngoài mục Căn cứ (ghi chú, ticket, agent)
            harness_root = Path(__file__).resolve().parents[1]
            doc_names = {name for name, _ in doc_texts}  # file đã đếm qua mục Căn cứ ở trên
            for f in _mention_files(harness_root):
                if f.resolve() == kho_file.resolve():  # so đường dẫn: luật gốc cũng tên foundations.md
                    continue
                try:
                    text = f.read_text(encoding="utf-8")
                except OSError:
                    continue
                already = set(can_cu_keys(text)) if f.name in doc_names else set()
                for k in mentioned_keys(text, kho_keys) - already:
                    ref_counts[k] += 1
            # hai đường khai của skill (luật hai đường) cũng là tham chiếu
            for skill_name, keys in skill_technique_keys(Path(__file__).resolve().parents[1]).items():
                can_cu_tu_che += unknown_key_rows(skill_name, keys, kho_keys)
                for k in set(keys):
                    if k in ref_counts:
                        ref_counts[k] += 1
            key_ages: dict[str, int | None] = {}
            for k in kho_keys:
                ts = _key_added_ts(kho_file, k)
                key_ages[k] = int((now.timestamp() - ts) / 86400) if ts else None
            can_cu_mo_coi = foundation_key_rows(kho_keys, ref_counts, key_ages)
            can_cu_mo_coi += foundation_draft_expiry_rows(kho_status, ref_counts, key_ages)
    except Exception as e:
        can_cu_tu_che.append(blind_spot_rows("can-cu-tu-che", "llmops/blind_spots.py",
                                     f"máy dò kho căn cứ không chạy được: {e}"))

    out = []
    for group in (stale_living_docs, dangling, broken, orphans, isolated, stamp_drift, src_drift,
                  can_cu_tu_che, can_cu_mo_coi):
        out += group[:CAP_PER_DETECTOR]
        if len(group) > CAP_PER_DETECTOR:
            out.append(blind_spot_rows("tràn", group[0].split("] ", 1)[1].split(" — ")[0],
                                   f"… cùng nhóm còn {len(group) - CAP_PER_DETECTOR} mục nữa"))
    return out


if __name__ == "__main__":
    for line in scan():
        print(line)
