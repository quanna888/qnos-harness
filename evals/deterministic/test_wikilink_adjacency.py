"""Bộ đề cho bảng lân cận wikilink (hạng mục 1 ticket Hai máy dò cấp kho) —
hàm thuần dựng bảng hai chiều, giải đích link, nhận diện thư mục có mục lục
Dataview trỏ vào, và hai máy dò file mồ côi / file cô lập hai chiều."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.wikilink_adjacency import (_is_candidate, index_names, has_objective, reverse_map,
                            gloss, filter_orphans, filter_isolated,
                            tim_dataview_folder)


# --------------------------------------------- ai được xét làm ứng viên mồ côi

def test_ung_vien_chi_gom_file_C_ngoai_vung_mien():
    assert _is_candidate("/QN OS/02 Chess Moves (Long-Term Planning)/(C) A.md") is True
    # không mang tiền tố (C)
    assert _is_candidate("/QN OS/02 Chess Moves (Long-Term Planning)/README.md") is False


def test_ung_vien_bo_bay_vung_dung_rieng_la_dung_vai():
    """Bảy vùng miễn, mỗi vùng một lý do: ghi chép theo thời gian · vùng máy ·
    khuôn chờ duplicate · log lặp · hộp thư đến · bản đã gửi · nội dung gác lại."""
    for fpath in [
        "/QN OS/00 Notes/(C) A.md",
        "/QN OS/.claude/skills/x/(C) A.md",
        "/QN OS/03 Projects/(PROJECT TEMPLATE)/(C) A.md",
        "/QN OS/03 Projects/P/06 Iteration Logs/(C) A.md",
        "/QN OS/03 Projects/P/00 Inbox/(C) A.md",
        "/QN OS/02 Chess Moves (Long-Term Planning)/Report/(C) A.md",
        "/QN OS/07 EA Artifacts/_Để sau (chi tiết triển khai)/(C) A.md",
    ]:
        assert _is_candidate(fpath) is False, fpath


# ------------------------------------------------- chỉ mục tên và giải đích

def test_chi_muc_ten_gom_theo_ten_goc():
    index = index_names(["a/Ghi chú.md", "b/Ghi chú.md", "c/Khác.md"])
    assert index["Ghi chú"] == ["a/Ghi chú.md", "b/Ghi chú.md"]
    assert index["Khác"] == ["c/Khác.md"]


def test_giai_dich_bo_duong_dan_va_duoi_md():
    index = index_names(["03 Projects/(C) Ticket — X.md"])
    assert gloss("(C) Ticket — X", index) == "03 Projects/(C) Ticket — X.md"
    assert gloss("03 Projects/(C) Ticket — X.md", index) == "03 Projects/(C) Ticket — X.md"


def test_giai_dich_khong_thay_tra_none():
    assert gloss("File không có", index_names(["a/B.md"])) is None


# --------------------------------------------------------- đảo chiều liên kết

def test_dao_chieu_sinh_lien_ket_di_vao():
    outgoing = {"a.md": ["b.md", "c.md"], "b.md": ["c.md"]}
    incoming = reverse_map(outgoing)
    assert incoming["c.md"] == ["a.md", "b.md"]
    assert incoming["b.md"] == ["a.md"]
    assert "a.md" not in incoming


def test_dao_chieu_khong_dem_tu_tro_chinh_minh():
    assert reverse_map({"a.md": ["a.md"]}) == {}


# ------------------------------------------------ mục lục Dataview trỏ thư mục

def test_tim_dataview_folder_bat_menh_de_from():
    text = ('văn thường\n```dataview\nTABLE file.link\n'
            'FROM "QN OS/03 Projects/Harness vận hành vault"\n'
            'WHERE status = "open"\n```\n')
    assert tim_dataview_folder(text) == ["QN OS/03 Projects/Harness vận hành vault"]


def test_tim_dataview_folder_bo_qua_from_ngoai_khoi_dataview():
    assert tim_dataview_folder('nói về FROM "abc" trong văn xuôi\n') == []


# --------------------------------------------------------------- hai máy dò

def test_loc_mo_coi_bo_file_co_lien_ket_di_vao():
    candidates = ["x/(C) A.md", "x/(C) B.md"]
    incoming = {"x/(C) A.md": ["y/nguon.md"]}
    assert filter_orphans(candidates, incoming, []) == ["x/(C) B.md"]


def test_loc_mo_coi_mien_file_nam_truc_tiep_trong_thu_muc_co_muc_luc():
    candidates = ["QN OS/03 Projects/P/(C) Ticket — A.md"]
    assert filter_orphans(candidates, {}, ["QN OS/03 Projects/P"]) == []


def test_loc_mo_coi_khong_mien_file_o_thu_muc_con():
    """Mục lục Dataview của thư mục cha KHÔNG che file nằm sâu hơn một tầng.

    Truy vấn Dataview thường có mệnh đề WHERE lọc hẹp (ví dụ Projects Index chỉ
    chọn file README), nên coi cả cây là «đã được liệt kê» sẽ che mất mồ côi thật.
    """
    candidates = ["QN OS/03 Projects/P/06 Iteration Logs/(C) log.md"]
    assert filter_orphans(candidates, {}, ["QN OS/03 Projects"]) == candidates


def test_loc_co_lap_can_ca_hai_chieu_rong():
    candidates = ["a.md", "b.md", "c.md"]
    outgoing = {"b.md": ["z.md"]}
    incoming = {"c.md": ["z.md"]}
    has_objective = {"a.md", "b.md", "c.md"}
    assert filter_isolated(candidates, outgoing, incoming, has_objective) == ["a.md"]


def test_loc_co_lap_bo_qua_file_khong_khai_muc_tieu():
    assert filter_isolated(["a.md"], {}, {}, set()) == []


def test_co_objective_doc_frontmatter():
    assert has_objective('---\nobjective: "làm gì"\nstatus: nháp\n---\nthân') is True
    assert has_objective('---\nstatus: nháp\n---\nthân') is False
    assert has_objective("không frontmatter") is False
