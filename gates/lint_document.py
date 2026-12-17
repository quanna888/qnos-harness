#!/usr/bin/env python3
"""Lint máy cho chuẩn văn bản vault QN OS — kiểm lớp CƠ HỌC của file (C).

Dùng:  python3 lint_document.py <file.md> [<file2.md> ...]
       python3 lint_document.py --quet-viet-tat <file.md>   # chỉ báo cáo, không chặn
Exit 0 = sạch lỗi máy; exit 1 = có lỗi. Đây là "Lượt 0" của quy trình soát
(xem "QN OS/(C) Chuẩn văn bản.md" mục 6) — chạy TRƯỚC lượt cấu trúc và lượt đọc lạnh.
"""
import io
import re
import sys
from pathlib import Path

STATUS_OK = re.compile(r"^(nháp|chờ duyệt|đã chốt)( v[\d.]+)?$")
# Ticket wayfinder (`wayfinder: ticket`) dùng bộ từ RIÊNG cho `status`: nó ghi trạng thái
# CÔNG VIỆC (câu hỏi đã giải chưa), không phải độ chín văn bản. Giao thức chọn ticket ở
# frontier và truy vấn Dataview trong file map đều lọc theo open/closed — ép về bộ từ chuẩn
# văn bản sẽ làm bảng frontier rỗng mà không báo lỗi. Đây là miễn trừ CÓ CHỦ ĐÍCH, không
# phải sót: đừng "sửa" ticket về nháp/chờ duyệt/đã chốt.
TICKET_STATUS_OK = {"open", "closed"}
LOAI_OK = {"danh-muc-tra-cuu", "so-song", "khung-phuong-phap", "nguyen-tac-tham-chieu", "adr",
           "bao-cao", "mo-ta-cong-viec"}
BANNED_HISTORY = [
    "Giám đốc chốt", "giám đốc chốt", "đã sửa theo", "trước là ", "nay là ",
    "re-based", "(sửa Q", "đã chốt vào", "ĐÃ chốt",
]
DATE_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
URL_RE = re.compile(r"https?://[^\s)>\]]+")
BARE_HASH = re.compile(r"(?<![\w#])#\d+\b")
# Thư mục ghi chép theo thời gian ngoài 00 Notes / 01 Journals / 04 Reviews:
# nội dung là ảnh chụp một mốc thời gian nên ĐƯỢC phép có ngày và câu lịch sử.
TIMELOG_SEGMENTS = ("/06 Iteration Logs/", "/11 Iteration Logs/")
# Độ dài phần sau dấu # của mã màu hex hợp lệ (#RGB · #RGBA · #RRGGBB · #RRGGBBAA)
HEX_COLOR_LENS = (3, 4, 6, 8)
WIKILINK = re.compile(r"\[\[([^\]|]+)\|([^\]]+)\]\]")
# --- Ba phép kiểm chưng từ hồ sơ soát (loại lỗi tái diễn ≥ 2 lần trên artifact D).
# Bộ từ đóng khai trong chính file: dòng bảng có ô đầu là code span dạng `— (giá trị)`.
BO_TU_DONG_KHAI = re.compile(r"`— \(([^)]+)\)`")
BO_TU_DONG_DUNG = re.compile(r"^— \(([^)]+)\)$")
# Chữ hoa toàn phần 2–6 ký tự = ứng viên viết tắt phải bung nghĩa ở lần đầu.
VIET_TAT = re.compile(r"(?<![\w-])([A-Z]{2,6})(?![\w-])")
# Viết tắt ĐÃ ĐĂNG KÝ, được dùng trần (tên tổ chức, phòng ban, nhãn cột đã có legend).
# Tên thực thể canonical sống ở `06 Ontology/entity-names.md` — thêm mục ở đó thì
# thêm vào đây, đừng nới bằng cách tắt phép kiểm.
VIET_TAT_CHO_PHEP = {
    "TTCN", "VDS", "VAI", "NTTT", "NTTC", "NTUD", "PTDL", "TTS", "CN",
    "EA", "IT", "AI", "ID", "GP", "ADR", "SoT", "OK", "URL", "API", "PDF", "HTML",
    "KHÔNG", "CẤM", "MỌI", "SẠCH", "TODO", "P", "L",
}
# Chữ Việt có dấu — dùng để nhận tiêu đề cột viết bằng tiếng Việt
CO_DAU = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
ASCII_WORD = re.compile(r"^[A-Za-z][A-Za-z /&]*$")
# Từ tiếng Anh ĐÃ NHẬN vào vốn từ vault, được đứng trong tiêu đề tiếng Việt.
# Nguồn: bộ giá trị nguồn cung và cặp business/IT capability khai ở luật vùng EA
# (`area-07-ea-artifacts.md` mục 3 và 5). Thêm từ mới thì đăng ký ở luật đó trước.
TU_DA_NHAN = {"build", "buy", "partner", "domain", "capability", "it", "business", "core", "gap"}
# --- Cụm nén thiếu chủ ngữ dùng làm NHÃN (luật 4, phần "không tự chế cụm danh từ nén").
# Bắt đúng một hình dạng: nhãn in đậm mở đầu bằng ĐỘNG TỪ, có giới từ ở giữa, và
# KHÔNG có giải nghĩa ngay sau trên cùng dòng. Ví dụ "**Ghi sổ qua ngân hàng**" —
# người đọc phải tự điền chủ ngữ, và điền sai (ai ghi sổ: ví hay ngân hàng?).
# Nhãn có giải nghĩa dài ngay sau thì THA: "**Chuyển giao theo mốc.** Chuyển giao vận
# hành bắt đầu từ Mốc 2…" tự nói rõ ai làm gì nên không cần máy nhắc.
NEN_DONG_TU = (
    "ghi sổ", "ghi nhận", "wrote", "hạch toán", "xử lý", "chấm điểm", "chấm", "tra cứu", "tra",
    "gọi", "gửi", "nhận", "cấp", "mở", "đóng", "chuyển giao", "chuyển", "tạo", "dựng", "chốt",
    "quét", "kiểm tra", "kiểm", "tính", "đọc", "viết", "chạy", "bán", "mua", "thu hồi", "thu",
    "trả", "giải ngân", "phân bổ", "phân loại", "phân đoạn", "tách", "gộp", "nạp", "đẩy", "kéo",
    "bàn giao", "triển khai", "vận hành", "tái dùng", "thực thi", "cấu hình", "đối soát",
    "nhắc nợ", "khảo giá",
)
NEN_GIOI_TU = ("qua", "tại", "theo", "bằng", "dưới", "sang", "cho", "về", "trong", "từ", "tới", "đến", "với")
# Nhãn là CÂU HỎI thì không phải cụm nén — người đọc hiểu ngay đó là câu hỏi
NEN_NGHI_VAN = ("gì", "nào", "ai", "đâu", "sao", "bao nhiêu", "mấy")
NHAN_DAU_DONG = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?\*\*(.+?)\*\*\s*[:.]?\s*(.*)$")
NHAN_TRONG_O = re.compile(r"\*\*(.+?)\*\*\s*[:.]?\s*([^|]*)")
# Dưới ngưỡng này coi như nhãn đứng trơ, không có giải nghĩa đi kèm
NEN_NGUONG_GIAI_NGHIA = 40
# Ô "chỉ số": được mang dấu +/− (kể cả minus unicode −) — số có dấu vẫn là số trần
# Số viết kiểu Việt Nam ngăn nghìn bằng dấu chấm (40.000.000) cũng là số trần, không phải "số có chữ"
CELL_NUM_ONLY = re.compile(r"^[+\-−±]?(\d{1,3}(\.\d{3})+|\d+)([.,]\d+)?$")
# Ô chờ người điền (⟨chờ chốt⟩ do skill viết tờ trình sinh) không mang format nào, không đem so
# Markup đậm/nghiêng bọc TRỌN ô — chỉ là trình bày, bỏ trước khi so khuôn cột
CELL_EMPH = re.compile(r"^\*{1,2}(.*?)\*{1,2}$")
# Ô trống / placeholder chưa điền — không tham gia so khuôn
CELL_EMPTY = ("", "—", "-", "_")
# Dòng đăng ký một hệ trong artifact D: "| MÃ | **Tên hệ** — mô tả | …"
SYS_CODE_ROW = re.compile(r"^\|\s*([A-Z]{2,4}-\d{2})\s*\|\s*\*\*([^*|]+?)\*\*")
DMAP_REL = ("07 EA Artifacts", "(C) D — Applications Map.md")
_SO_MA_CACHE = {}
# --- Kho căn cứ (luật vault-foundations): loại khung-phuong-phap · bao-cao phải có
# mục "Căn cứ" trỏ khóa đã đăng ký trong 06 Ontology/foundations.md. Máy chỉ kiểm
# khóa TỒN TẠI; độ thật của việc áp phép thử là việc của giám khảo LLMops.
KHO_CAN_CU_REL = ("06 Ontology", "foundations.md")
CAN_CU_LOAI = {"khung-phuong-phap", "bao-cao"}
# Khóa kho = kebab-case tối thiểu 2 đoạn, để không bắt nhầm code span thường (`code`)
KHOA_CAN_CU = re.compile(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)+)`")
KHO_KEY_ROW = re.compile(r"^\|\s*`([a-z0-9-]+)`\s*\|")
# Khuôn bảng của mục Căn cứ (chuẩn văn bản mục 4): ba cột, đúng thứ tự
CAN_CU_HEADER = re.compile(r"^\|\s*Khóa\s*\|\s*Tên\s*\|\s*Áp vào đâu")
_KHO_CAN_CU_CACHE = {}
_KHO_STATUS_CACHE = {}


def load_foundation_keys(path):
    """Tìm kho căn cứ ngược lên các thư mục cha của file đang lint. Trả (đường dẫn
    kho, {khóa đã đăng ký}); không thấy kho → ("", set()) và phép kiểm tự tắt
    (fail open, không cản việc — cùng khuôn count_system_codes)."""
    for parent in Path(path).resolve().parents:
        kho = parent.joinpath(*KHO_CAN_CU_REL)
        if kho.exists():
            key = str(kho)
            if key not in _KHO_CAN_CU_CACHE:
                _KHO_CAN_CU_CACHE[key] = {
                    m.group(1)
                    for ln in io.open(kho, encoding="utf-8").read().splitlines()
                    if (m := KHO_KEY_ROW.match(ln))
                }
            return key, _KHO_CAN_CU_CACHE[key]
    return "", set()


def load_foundation_status(path):
    """Trả {khóa: trạng thái} của kho căn cứ (cột cuối mỗi dòng đăng ký), để kiểm
    luật khóa còn `nháp` thì chỗ trích phải khai nháp. Không thấy kho → {}."""
    for parent in Path(path).resolve().parents:
        kho = parent.joinpath(*KHO_CAN_CU_REL)
        if kho.exists():
            key = str(kho)
            if key not in _KHO_STATUS_CACHE:
                st = {}
                for ln in io.open(kho, encoding="utf-8").read().splitlines():
                    if m := KHO_KEY_ROW.match(ln):
                        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
                        st[m.group(1)] = cells[-1].strip("` ").lower() if cells else ""
                _KHO_STATUS_CACHE[key] = st
            return _KHO_STATUS_CACHE[key]
    return {}


def cell_can_cu(line):
    """Tách các ô của một dòng bảng Căn cứ; trả [] nếu dòng không phải dòng bảng."""
    if not line.lstrip().startswith("|"):
        return []
    return [c.strip() for c in line.strip().strip("|").split("|")]


def count_system_codes(path):
    """Đọc sổ mã hệ (artifact D — Applications Map) bằng cách tìm ngược lên các thư
    mục cha của file đang lint. Trả (đường dẫn sổ, {mã: tên hệ}); không thấy sổ →
    ("", {}) và phép kiểm dãy mã tự tắt (fail open, không cản việc)."""
    for parent in Path(path).resolve().parents:
        dmap = parent.joinpath(*DMAP_REL)
        if dmap.exists():
            key = str(dmap)
            if key not in _SO_MA_CACHE:
                _SO_MA_CACHE[key] = {
                    m.group(1): m.group(2).strip()
                    for ln in io.open(dmap, encoding="utf-8").read().splitlines()
                    if (m := SYS_CODE_ROW.match(ln))
                }
            return key, _SO_MA_CACHE[key]
    return "", {}


def day_ma_tran(codes):
    """Regex bắt DÃY từ hai mã đã đăng ký trở lên đứng liền nhau, chỉ ngăn bởi dấu
    phân tách — không mã nào kèm tên hệ, người đọc phải mở file khác mới hiểu.

    Chỉ bắt dãy, KHÔNG bắt mã đứng lẻ: tên hệ có nhiều biến thể viết hợp lệ (tên
    canonical · tên rút gọn đã đăng ký · gọi tên nghiệp vụ) nên máy so tên sẽ báo
    động giả hàng loạt. Mã lẻ thiếu tên là việc của lượt đọc lạnh (trục phần tử)."""
    if not codes:
        return None
    c = "(?:" + "|".join(sorted(codes)) + ")"
    return re.compile(rf"\b{c}(?:\s*[,·;/]\s*{c})+")


def nhan_nen_thieu_chu_ngu(nhan, con_lai):
    """True khi `nhan` là cụm nén thiếu chủ ngữ và `con_lai` (phần còn lại trên cùng
    dòng) quá ngắn để coi là giải nghĩa. Ba điều kiện phải đủ cả ba, cố ý hẹp để
    máy không báo động giả lên nhãn hành động hợp lệ."""
    t = nhan.strip().strip(":.").lower()
    tu = t.split()
    if not (2 <= len(tu) <= 6):
        return False
    if not any(t.startswith(d) for d in NEN_DONG_TU):
        return False
    if not any(g in tu for g in NEN_GIOI_TU):
        return False
    if any(w in tu for w in NEN_NGHI_VAN):
        return False
    return len(con_lai.strip()) < NEN_NGUONG_GIAI_NGHIA


# --- Miễn trừ cho cổng lint. Khai theo TÊN MỤC chứ không theo tên file: miễn theo
# file thì một dòng khai là thoát hết mọi phép kiểm, còn miễn theo mục thì chỗ được
# chừa vẫn hẹp đúng bằng chỗ có lý do. Khóa là số phép kiểm.
MIEN_TRU_THEO_MUC = {
    15: ("Ghi chú xuất xứ",),
    16: ("Ghi chú xuất xứ",),
}

# --- Phép kiểm 15: mã ĐỊA CHỈ (tự nó không mang nghĩa) phải kèm tên ngay sau.
# `Mốc n` cố ý đứng ngoài: bốn mốc là thực thể do chính tài liệu định nghĩa, nên
# dạng ngắn là tên gọi hợp lệ chứ không phải địa chỉ.
MA_DIA_CHI = re.compile(
    r"(?<![\w-])(ADR-\d+|[Tt]icket \d+|[Mm]ục \d(?:\.\d)?(?:\.\d)?|Phụ lục [A-E])(?![\w-])")
# Bốn dạng đã đủ cho người đọc đi tiếp mà không phải mở file khác. Dạng thứ tư là
# tên đứng ngay sau mã mà không có dấu gạch ("mục 1.3 Collections & Recoveries"):
# thiếu dấu nối là lỗi trình bày, không phải mã trần.
DIA_CHI_CO_TEN = re.compile(r"^\s*(—|–|:|\(|\*\*\s*—|chốt|ghi rõ|quy định)")
DIA_CHI_CO_MUC_CON = re.compile(r"^\s*,?\s*(mục |dòng |phần |cột |của kho|của bộ)")
DIA_CHI_TEN_KHONG_GACH = re.compile(r"^\s+[A-ZĐÀ-Ỹ]")

# --- Phép kiểm 16: xuất xứ QUÁ TRÌNH NỘI BỘ nằm lẫn trong thân bài.
# NGOAC_XUAT_XU bắt cả dẫn chứng ngoài; DAU_VET_QUA_TRINH là bộ lọc thu hẹp lại
# đúng nhóm phải tách. Dẫn chứng ngoài (điều khoản luật, thông tư, số liệu ngành,
# hồ sơ nghiên cứu) TUYỆT ĐỐI không được báo: luật vault-take-vs-fact đòi nguồn dẫn
# nằm ngay tại câu phát biểu, nên đẩy nó xuống cuối file là vi phạm chính luật đó.
NGOAC_XUAT_XU = re.compile(
    r"\(([^()]{0,400}?(fact —|take —|ticket \d|ADR-\d|kho wayfinder|mục Resolution)[^()]{0,400}?)\)")
DAU_VET_QUA_TRINH = re.compile(
    r"(ticket \d|kho wayfinder|mục Resolution|quyết định đã chốt tại)")


def muc_theo_dong(lines):
    """Trả list cùng độ dài lines: tên mục đề mục đang mở tại mỗi dòng."""
    out, cur = [], ""
    for ln in lines:
        m = re.match(r"^#{2,4}\s+(.*?)\s*$", ln)
        if m:
            cur = m.group(1)
        out.append(cur)
    return out


def duoc_mien(muc, so_phep_kiem):
    return any(k in muc for k in MIEN_TRU_THEO_MUC.get(so_phep_kiem, ()))


def trong_khoi_ma(lines):
    """Trả list cờ: dòng có nằm trong khối mã ``` không."""
    out, mo = [], False
    for ln in lines:
        if ln.lstrip().startswith("```"):
            mo = not mo
            out.append(True)
            continue
        out.append(mo)
    return out


def parse_frontmatter(lines):
    if not lines or lines[0].strip() != "---":
        return {}, 0
    fm, end = {}, 0
    for i, ln in enumerate(lines[1:], start=1):
        if ln.strip() == "---":
            end = i
            break
        m = re.match(r"^(\w[\w-]*):\s*[\"']?(.*?)[\"']?\s*$", ln)
        if m:
            fm[m.group(1)] = m.group(2)
    return fm, end


def in_callout(lines, idx):
    return lines[idx].lstrip().startswith(">")


QUOTED = re.compile(r"`[^`]*`|\"[^\"]*\"|«[^»]*»")


def strip_mentions(ln):
    """Bỏ phần TRÍCH DẪN (code span, ngoặc kép) — nhắc đến một pattern lỗi không phải là mắc lỗi."""
    return QUOTED.sub("", ln)


def tables(lines):
    """Trả về list (start, end) các bảng markdown."""
    out, i = [], 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            j = i
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def split_row(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def lint(path, quet_viet_tat=False, quet_tham_chieu=False):
    errs = []
    text = io.open(path, encoding="utf-8").read()
    lines = text.splitlines()
    fm, fm_end = parse_frontmatter(lines)

    # 0. File MÁY SINH (dashboard từ script) — miễn lint toàn phần: nguồn sự thật
    # là DB + script sinh, sửa tay sẽ bị lần chạy sau ghi đè; chuẩn văn bản áp cho
    # tài liệu người viết. Nhận diện bằng frontmatter do script tự khai.
    if "generated_from" in fm or fm.get("do_not_edit") in ("true", "True"):
        return None

    # 1. frontmatter
    for field in ("objective", "status", "loai"):
        if field not in fm:
            errs.append((1, f"frontmatter thiếu trường `{field}`"))
    is_ticket = fm.get("wayfinder") == "ticket"
    if "status" in fm:
        if is_ticket:
            if fm["status"] not in TICKET_STATUS_OK:
                errs.append((1, f"status «{fm['status'][:60]}» ngoài bộ từ đóng của ticket wayfinder (open | closed)"))
        elif not STATUS_OK.match(fm["status"]):
            errs.append((1, f"status «{fm['status'][:60]}» ngoài bộ từ đóng (nháp | chờ duyệt | đã chốt [vX])"))
    if "loai" in fm and fm["loai"] not in LOAI_OK:
        errs.append((1, f"loai «{fm['loai']}» không hợp lệ ({' | '.join(sorted(LOAI_OK))})"))
    if "objective" in fm and ("[[" in fm["objective"] or "**" in fm["objective"]):
        errs.append((1, "objective chứa wikilink/markdown — phải là câu văn sạch"))
    is_adr = fm.get("loai") == "adr"
    # Văn bản đăng ra ngoài (tin tuyển dụng): người ngoài tổ chức đọc, nên miễn lớp cho
    # người đọc trong nhà (ba câu mở đầu) và miễn callout luật vận hành cho Claude.
    is_outbound = fm.get("loai") == "mo-ta-cong-viec"
    is_timelog = any(seg in path for seg in TIMELOG_SEGMENTS)
    # Sổ mã (artifact D) được miễn phép kiểm dãy mã: bảng bộ giải pháp ở cuối file
    # liệt kê mã thành viên, mà tên từng mã nằm ngay bảng phía trên trong CÙNG file
    # — người đọc tra được tại chỗ, không phải mở file khác.
    dmap_path, ma_he = count_system_codes(path)
    day_ma = None if str(Path(path).resolve()) == dmap_path else day_ma_tran(ma_he)

    # 2. mở đầu 3 câu + callout
    body = "\n".join(lines[fm_end + 1:])
    if not is_outbound:
        for marker in ("**File này là gì:**", "**Dùng khi nào:**", "**Đứng đâu:**"):
            if marker not in body:
                errs.append((fm_end + 1, f"thiếu câu mở đầu {marker}"))
    if not is_adr and not is_outbound and "[!note]- Luật vận hành" not in body:
        errs.append((fm_end + 1, "thiếu callout gập `> [!note]- Luật vận hành (cho Claude)`"))

    for idx in range(fm_end + 1, len(lines)):
        raw = lines[idx]
        ln = strip_mentions(raw)
        no = idx + 1
        # 3. inline dataview
        if "= this." in ln:
            errs.append((no, "dòng `= this.*` (inline Dataview) — chuẩn đã khai tử"))
        # 4. alias wikilink (cho phép alias == tên file để bỏ tiền tố thư mục)
        for m in WIKILINK.finditer(ln):
            target, alias = m.group(1).rstrip("\\"), m.group(2).rstrip("\\")
            basename = target.split("/")[-1]
            if alias.strip() != basename.strip():
                errs.append((no, f"alias wikilink «{alias[:40]}» ≠ tên file «{basename[:40]}» — cấm alias"))
        # 5. lịch sử trong thân bài (miễn: ADR, thư mục ghi chép theo thời gian, dòng callout)
        if not is_adr and not is_timelog and not in_callout(lines, idx):
            # URL không phải thân bài: ngày trong đường dẫn (blog/2026-02-24-...) và chữ
            # ghép kiểu software-based không phải cụm lịch sử.
            ln_no_url = URL_RE.sub("", ln)
            for phrase in BANNED_HISTORY:
                if re.search(r"(?<![A-Za-z])" + re.escape(phrase), ln_no_url):
                    errs.append((no, f"cụm lịch sử/quyết định trong thân bài: «{phrase}»"))
                    break
            if DATE_RE.search(ln_no_url):
                errs.append((no, "ngày tháng trong thân bài (chỉ ADR và thư mục ghi chép theo thời gian được phép)"))
        # 6. mã # trần (bỏ qua mã màu hex #RGB / #RGBA / #RRGGBB / #RRGGBBAA)
        if not in_callout(lines, idx):
            for m in BARE_HASH.finditer(ln):
                if len(m.group(0)) - 1 in HEX_COLOR_LENS:
                    continue  # là mã màu hex, không phải mã tham chiếu trần
                errs.append((no, f"mã trần dạng #N: «{m.group(0)}» — ghi số + tên"))
                break
        # 6b. dãy mã hệ trần: từ hai mã liền nhau trở lên, không mã nào kèm tên hệ
        if day_ma is not None and not in_callout(lines, idx):
            m = day_ma.search(ln)
            if m:
                errs.append((no, f"dãy mã hệ trần: «{m.group(0)[:60]}» — mỗi mã phải "
                                 f"kèm tên hệ (tra artifact D — Applications Map)"))
        # 6c. nhãn in đậm là cụm nén thiếu chủ ngữ, không có giải nghĩa ngay sau
        if not in_callout(lines, idx):
            # đo phần giải nghĩa trên dòng GỐC: gloss nằm trong ngoặc kép vẫn là gloss
            if raw.lstrip().startswith("|"):
                cell_labels = [(m.group(1), m.group(2)) for m in NHAN_TRONG_O.finditer(raw)]
            else:
                m = NHAN_DAU_DONG.match(raw)
                cell_labels = [(m.group(1), m.group(2))] if m else []
            for nhan, con_lai in cell_labels:
                if nhan_nen_thieu_chu_ngu(nhan, con_lai):
                    errs.append((no, f"nhãn «{nhan.strip()[:45]}» là cụm nén thiếu chủ ngữ "
                                     f"— viết thành câu nói rõ ai làm gì với cái gì, "
                                     f"hoặc giải nghĩa ngay sau nhãn"))
                    break

    # 7. nhất quán cột: ô chỉ-số lẫn ô số+chữ trong cùng cột.
    # So khuôn SAU khi bỏ markup đậm/nghiêng bọc ô (trình bày ≠ nội dung);
    # ô placeholder ("_" · "—" · "-") không so; dòng tổng/footer (ô đầu in đậm
    # trọn ô, vd "**Tổng**") là dòng khác vai — không đem so với dòng dữ liệu.
    def cell_norm(c):
        m = CELL_EMPH.match(c)
        return m.group(1).strip() if m else c

    for start, end in tables(lines):
        rows = [split_row(r) for r in lines[start:end]]
        if len(rows) < 3:
            continue
        ncol = len(rows[0])
        body_rows = [r for r in rows[2:] if len(r) == ncol and not CELL_EMPH.match(r[0])]
        for col in range(ncol):
            cells = [cell_norm(r[col]) for r in body_rows]
            cells = [c for c in cells if c not in CELL_EMPTY and not c.startswith("⟨")]
            if len(cells) < 2:
                continue
            num_only = [c for c in cells if CELL_NUM_ONLY.match(c)]
            if num_only and len(num_only) < len(cells):
                errs.append((start + 1, f"cột «{rows[0][col][:25]}»: {len(num_only)} ô chỉ có số trần ({num_only[0]}…) lẫn ô số+tên — cùng cột phải cùng format"))

    # 8. kiểm chéo: ô cột "Năng lực IT (C)" phải khớp nguyên văn tên L0 của bản đồ C
    import os
    cmap_path = os.path.join(os.path.dirname(os.path.abspath(path)), "(C) C — IT Capability Map.md")
    if "Năng lực IT (C)" in text and os.path.exists(cmap_path):
        l0 = {}
        for row in io.open(cmap_path, encoding="utf-8").read().splitlines():
            m = re.match(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|", row)
            if m and m.group(1).isdigit():
                l0[m.group(1)] = m.group(2).strip().strip("*").strip()
        if l0:
            for start, end in tables(lines):
                header = split_row(lines[start])
                if "Năng lực IT (C)" not in header:
                    continue
                col = header.index("Năng lực IT (C)")
                for k, row in enumerate(lines[start + 2:end], start=start + 2):
                    cells = split_row(row)
                    if len(cells) != len(header) or cells[col] in ("", "—", "-"):
                        continue
                    for part in cells[col].split("·"):
                        m = re.match(r"^(\d+)\.?\s+(.+)$", part.strip())
                        if not m:
                            errs.append((k + 1, f"ô Năng lực IT (C) «{part.strip()[:40]}» không theo dạng 'số + tên'"))
                        elif m.group(1) not in l0 or m.group(2).strip() != l0[m.group(1)]:
                            expect = l0.get(m.group(1), "?")
                            errs.append((k + 1, f"tên L0 «{m.group(2).strip()[:45]}» lệch bản đồ C (đúng: «{expect[:45]}»)"))

    # 9. màu trạng thái dùng trong thân mà legend chỉ nằm trong callout cho máy.
    # Legend nhận diện theo HÌNH DẠNG (không phụ thuộc ngôn ngữ): một dòng thân
    # KHÔNG phải callout (kể cả DÒNG BẢNG — legend thường nằm trong ô "Cách đọc")
    # có ≥2 màu KHÁC nhau, mỗi màu kèm ngay sau là chữ giải nghĩa. Ô dữ liệu (màu
    # đứng cuối ô, theo sau là "|" hay ")") hoặc dòng dùng-gộp "🟥/🟨" không có chữ
    # theo sau nên không bị nhận nhầm là legend.
    COLOR = ("🟢", "🟩", "🟨", "🟥")
    # Bộ màu vận hành (On Track / At Risk / Blocked) — được ĐẾM khi nhận diện dòng
    # legend, nhưng không kích hoạt yêu cầu legend (chỉ COLOR mới kích hoạt).
    LEGEND_EXTRA = ("🟡", "🔴")

    def legend_colors(ln):
        return sum(1 for c in COLOR + LEGEND_EXTRA if re.search(re.escape(c) + r"\s*[=:—-]?\s*\w", ln))

    visible = [lines[i] for i in range(fm_end + 1, len(lines)) if not in_callout(lines, i)]
    used = {c for c in COLOR for ln in visible if c in ln}
    color_used = bool(used)
    # File chỉ dùng 1 màu → một dòng legend 1 màu là đủ; từ 2 màu trở lên → đòi ≥2
    need = min(2, len(used))
    has_legend = any(legend_colors(ln) >= need for ln in visible) if used else True
    if color_used and not has_legend:
        errs.append((fm_end + 1, "dùng màu trạng thái (🟢/🟩/🟨/🟥) trong thân nhưng thân KHÔNG có dòng legend giải nghĩa (legend chỉ nằm trong callout cho máy) — đưa legend vào mục Cách đọc / thân bài"))

    # 10. loai danh-muc-tra-cuu phải có mục tiêu đề "Quy tắc cấp mã / cập nhật"
    if fm.get("loai") == "danh-muc-tra-cuu":
        has_rule = any(
            ln.lstrip().startswith("#") and "Quy tắc" in ln and ("cập nhật" in ln or "cấp mã" in ln)
            for ln in lines[fm_end + 1:]
        )
        if not has_rule:
            errs.append((fm_end + 1, "loai danh-muc-tra-cuu thiếu mục tiêu đề 'Quy tắc cấp mã / cập nhật' (khung mục bắt buộc của loại)"))

    # 11. khối Căn cứ (luật vault-foundations): loại khung-phuong-phap · bao-cao
    # phải có mục "Căn cứ" và mọi khóa trong mục phải tồn tại trong kho.
    if fm.get("loai") in CAN_CU_LOAI:
        kho_path, kho_keys = load_foundation_keys(path)
        if kho_path:
            heads = [i for i in range(fm_end + 1, len(lines))
                     if lines[i].lstrip().startswith("#") and "Căn cứ" in lines[i]]
            if not heads:
                errs.append((fm_end + 1, f"loai {fm['loai']} thiếu mục 'Căn cứ' — sản phẩm phải "
                                         f"trỏ khóa trong kho căn cứ (luật vault-foundations)"))
            else:
                start = heads[0] + 1
                end = next((j for j in range(start, len(lines)) if lines[j].lstrip().startswith("#")),
                           len(lines))
                keys = [k for j in range(start, end) for k in KHOA_CAN_CU.findall(lines[j])]
                if not keys:
                    errs.append((heads[0] + 1, "mục Căn cứ không trỏ khóa nào về kho — liệt kê "
                                               "khóa dạng `ten-khoa` kèm câu áp phép thử"))
                for k in keys:
                    if k not in kho_keys:
                        errs.append((heads[0] + 1, f"khóa «{k}» không có trong kho căn cứ "
                                                   f"(06 Ontology/foundations.md) — đăng ký trước khi dùng"))
                # Khuôn mục Căn cứ theo chuẩn văn bản mục 4: bảng ba cột, mỗi khóa
                # một dòng, ô "Áp vào đâu" không rỗng, khóa còn nháp phải khai nháp.
                if keys and not any(CAN_CU_HEADER.match(lines[j].lstrip())
                                    for j in range(start, end)):
                    errs.append((heads[0] + 1, "mục Căn cứ thiếu dòng tiêu đề bảng ba cột "
                                               "«| Khóa | Tên | Áp vào đâu trong file này |» "
                                               "(khuôn ở (C) Chuẩn văn bản.md mục 4)"))
                else:
                    kho_status = load_foundation_status(path)
                    for k in dict.fromkeys(k for k in keys if k in kho_keys):
                        row = next((lines[j] for j in range(start, end)
                                    if cell_can_cu(lines[j])[:1] == [f"`{k}`"]), None)
                        if row is None:
                            errs.append((heads[0] + 1, f"khóa «{k}» không có dòng riêng trong bảng "
                                                       f"Căn cứ — mỗi căn cứ một dòng ba ô"))
                            continue
                        cells = cell_can_cu(row)
                        if len(cells) < 3 or not cells[2]:
                            errs.append((heads[0] + 1, f"ô «Áp vào đâu trong file này» của khóa «{k}» "
                                                       f"rỗng — phải nêu chỗ phép thử được áp thật"))
                        if "nháp" in kho_status.get(k, "") and "nháp" not in row.lower():
                            errs.append((heads[0] + 1, f"khóa «{k}» còn trạng thái nháp trong kho — "
                                                       f"dòng trích phải khai nhãn nháp"))

    # 12. ô dùng giá trị ngoài BỘ TỪ ĐÓNG mà chính file đã khai.
    # File nào khai bộ từ đóng bằng code span `— (giá trị)` thì mọi ô dạng "— (…)"
    # phải nằm trong bộ đó. Chữ XXX trong giá trị khai là chỗ trống cho mã 2–4 chữ hoa.
    khai = set(BO_TU_DONG_KHAI.findall(text))
    if khai:
        mau = [re.compile("^" + re.escape(k).replace("XXX", "[A-Z]{2,4}") + "$") for k in khai]
        for start, end in tables(lines):
            for j in range(start + 2, end):
                for o in split_row(lines[j]):
                    m = BO_TU_DONG_DUNG.match(o)
                    if m and not any(p.match(m.group(1)) for p in mau):
                        errs.append((j + 1, f"ô «{o}» dùng giá trị ngoài bộ từ đóng file đã khai "
                                            f"({' · '.join(sorted(khai))}) — sửa bộ từ đóng trước rồi mới sửa ô"))

    # 13. hàng tiêu đề bảng lẫn tiêu đề tiếng Anh giữa các tiêu đề tiếng Việt.
    for start, end in tables(lines):
        heads_row = [CELL_EMPH.sub(r"\1", c) if CELL_EMPH.match(c) else c
                     for c in split_row(lines[start])]
        viet = [c for c in heads_row if CO_DAU.search(c)]
        if len(viet) < 3:
            continue
        for c in heads_row:
            if all(w.lower() in TU_DA_NHAN for w in re.findall(r"[A-Za-z]+", c) or [""]):
                continue
            if c and c not in VIET_TAT_CHO_PHEP and not CO_DAU.search(c) and ASCII_WORD.match(c):
                errs.append((start + 1, f"tiêu đề cột «{c}» viết tiếng Anh giữa {len(viet)} tiêu đề "
                                        f"tiếng Việt — cùng hàng tiêu đề phải cùng một ngôn ngữ"))

    # 15 và 16. Tham chiếu và xuất xứ — CHẾ ĐỘ ĐẾM, không chặn cổng. Bật bằng
    # `--quet-tham-chieu`. Hai loại lỗi này từng đi lọt đủ ba lớp nghiệm thu của bộ
    # mười bốn file quy hoạch và cuối cùng do người đọc bắt, nên chúng vào cổng ở
    # chế độ đếm trước; bật chặn là quyết định riêng sau khi có vết một tuần.
    if quet_tham_chieu:
        mucs = muc_theo_dong(lines)
        khoi_ma = trong_khoi_ma(lines)
        for i, ln in enumerate(lines):
            if i <= fm_end or khoi_ma[i] or ln.lstrip().startswith("#"):
                continue
            trong_bang = ln.lstrip().startswith("|")

            # 15. mã địa chỉ đứng trần
            if not duoc_mien(mucs[i], 15):
                for m in MA_DIA_CHI.finditer(strip_mentions(ln)):
                    sau = strip_mentions(ln)[m.end():m.end() + 60]
                    if (DIA_CHI_CO_TEN.match(sau) or DIA_CHI_CO_MUC_CON.match(sau)
                            or DIA_CHI_TEN_KHONG_GACH.match(sau)):
                        continue
                    # ô bảng chỉ chứa mã: khuôn cột đã khai nghĩa, không phải lỗi
                    if trong_bang and re.match(r"^\s*(\||$)", sau):
                        continue
                    errs.append((i + 1, f"mã địa chỉ «{m.group(1)}» đứng trần — kèm tên "
                                        f"ngay sau, hoặc nói luôn nó chốt cái gì"))

            # 16. xuất xứ quá trình nội bộ nằm ngoài mục Ghi chú xuất xứ
            if not duoc_mien(mucs[i], 16):
                for m in NGOAC_XUAT_XU.finditer(ln):
                    if not DAU_VET_QUA_TRINH.search(m.group(0)):
                        continue  # dẫn chứng ngoài — phải đứng tại chỗ, không đụng
                    errs.append((i + 1, f"xuất xứ quá trình nội bộ nằm trong thân bài "
                                        f"«{m.group(1)[:70]}…» — chuyển sang mục Ghi chú xuất xứ, "
                                        f"để lại dấu trỏ"))

    # 14. viết tắt chưa bung nghĩa ở lần xuất hiện ĐẦU — CHẾ ĐỘ QUÉT, không chặn cổng.
    # Lớp lỗi này chưa kiểm được sạch bằng máy: chữ hoa nhấn mạnh (LỚP CORE), danh sách
    # tiền tố khai tử (APP · EXT), cụm gạch chéo (CI/CD) và tên riêng đều lọt lưới. Ship
    # làm cổng chặn thì 133 lỗi tồn đọng khoá mọi việc sửa EA, và cổng hay báo nhầm thì
    # người ta thôi tin cổng. Chạy có chủ đích: `--quet-viet-tat`.
    if not quet_viet_tat:
        return errs

    # Bung nghĩa = có ngoặc chứa chữ thường ngay sau viết tắt, hoặc viết tắt nằm
    # trong ngoặc ngay sau cụm chữ thường. Mã hệ (PAY-02) đã bị regex loại nhờ (?<![\w-]).
    da_gap = set()
    for i, ln in enumerate(lines):
        if i <= fm_end or in_callout(lines, i) or ln.lstrip().startswith("#"):
            continue
        # Tên riêng in đậm (**AML & Product Risk**) là TÊN, không phải viết tắt cần bung
        sach = strip_mentions(re.sub(r"\[\[[^\]]*\]\]|\*\*[^*]+\*\*", "", ln))
        for m in VIET_TAT.finditer(sach):
            tu = m.group(1)
            if tu in VIET_TAT_CHO_PHEP or tu in da_gap:
                continue
            sau = sach[m.end():m.end() + 90]
            # Đi liền một từ viết hoa ("SMS Banking") = cụm tên riêng, không phải viết tắt trần
            if re.match(r"\s+[A-Z][a-z]", sau):
                continue
            da_gap.add(tu)
            truoc = sach[max(0, m.start() - 90):m.start()]
            # Ba dạng bung nghĩa hợp lệ: "ABC (nghĩa)" · "ABC — nghĩa" · "ABC = nghĩa"
            # và dạng đảo "nghĩa đầy đủ (ABC)".
            bung = (re.match(r"\s*[—\-–=(]\s*[A-Za-zà-ỹ]", sau) and re.search(r"[a-zà-ỹ]{3}", sau)) \
                or re.search(r"[a-zà-ỹ]{3}[^()]*\($", truoc)
            if not bung:
                errs.append((i + 1, f"viết tắt «{tu}» dùng trần ở lần xuất hiện đầu — bung nghĩa "
                                    f"tại đây, hoặc đăng ký vào entity-names.md rồi thêm vào danh sách cho phép"))
    return errs


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quet = "--quet-viet-tat" in sys.argv[1:]
    quet_tc = "--quet-tham-chieu" in sys.argv[1:]
    total = 0
    for path in args:
        errs = lint(path, quet_viet_tat=quet, quet_tham_chieu=quet_tc)
        name = path.split("/")[-1]
        if errs is None:
            print(f"◌ {name} — file máy sinh (do_not_edit/generated_from), miễn lint")
            continue
        if errs:
            print(f"\n✗ {name} — {len(errs)} lỗi máy:")
            for no, msg in errs:
                print(f"  dòng {no}: {msg}")
            total += len(errs)
        else:
            print(f"✓ {name} — sạch lỗi máy")
    # Chế độ quét viết tắt chỉ BÁO CÁO, không chặn — xem ghi chú ở phép kiểm 14.
    # Chế độ đếm của phép kiểm 15 và 16 cũng chỉ BÁO CÁO, không chặn.
    sys.exit(1 if total and not (quet or quet_tc) else 0)


if __name__ == "__main__":
    main()
