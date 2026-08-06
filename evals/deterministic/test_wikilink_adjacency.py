"""Bộ đề cho bảng lân cận wikilink (hạng mục 1 ticket Hai máy dò cấp kho) —
hàm thuần dựng bảng hai chiều, giải đích link, nhận diện thư mục có mục lục
Dataview trỏ vào, và hai máy dò file mồ côi / file cô lập hai chiều."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.wikilink_adjacency import (_la_ung_vien, chi_muc_ten, co_objective, dao_chieu,
                            giai_dich, loc_mo_coi, loc_co_lap,
                            tim_dataview_folder)


# --------------------------------------------- ai được xét làm ứng viên mồ côi

def test_ung_vien_chi_gom_file_C_ngoai_vung_mien():
    assert _la_ung_vien("/QN OS/02 Chess Moves (Long-Term Planning)/(C) A.md") is True
    # không mang tiền tố (C)
    assert _la_ung_vien("/QN OS/02 Chess Moves (Long-Term Planning)/README.md") is False


def test_ung_vien_bo_bay_vung_dung_rieng_la_dung_vai():
    """Bảy vùng miễn, mỗi vùng một lý do: ghi chép theo thời gian · vùng máy ·
    khuôn chờ duplicate · log lặp · hộp thư đến · bản đã gửi · nội dung gác lại."""
    for duong in [
        "/QN OS/00 Notes/(C) A.md",
        "/QN OS/.claude/skills/x/(C) A.md",
        "/QN OS/03 Projects/(PROJECT TEMPLATE)/(C) A.md",
        "/QN OS/03 Projects/P/06 Iteration Logs/(C) A.md",
        "/QN OS/03 Projects/P/00 Inbox/(C) A.md",
        "/QN OS/02 Chess Moves (Long-Term Planning)/Report/(C) A.md",
        "/QN OS/07 EA Artifacts/_Để sau (chi tiết triển khai)/(C) A.md",
    ]:
        assert _la_ung_vien(duong) is False, duong


# ------------------------------------------------- chỉ mục tên và giải đích

def test_chi_muc_ten_gom_theo_ten_goc():
    chi_muc = chi_muc_ten(["a/Ghi chú.md", "b/Ghi chú.md", "c/Khác.md"])
    assert chi_muc["Ghi chú"] == ["a/Ghi chú.md", "b/Ghi chú.md"]
    assert chi_muc["Khác"] == ["c/Khác.md"]


def test_giai_dich_bo_duong_dan_va_duoi_md():
    chi_muc = chi_muc_ten(["03 Projects/(C) Ticket — X.md"])
    assert giai_dich("(C) Ticket — X", chi_muc) == "03 Projects/(C) Ticket — X.md"
    assert giai_dich("03 Projects/(C) Ticket — X.md", chi_muc) == "03 Projects/(C) Ticket — X.md"


def test_giai_dich_khong_thay_tra_none():
    assert giai_dich("File không có", chi_muc_ten(["a/B.md"])) is None


# --------------------------------------------------------- đảo chiều liên kết

def test_dao_chieu_sinh_lien_ket_di_vao():
    di_ra = {"a.md": ["b.md", "c.md"], "b.md": ["c.md"]}
    di_vao = dao_chieu(di_ra)
    assert di_vao["c.md"] == ["a.md", "b.md"]
    assert di_vao["b.md"] == ["a.md"]
    assert "a.md" not in di_vao


def test_dao_chieu_khong_dem_tu_tro_chinh_minh():
    assert dao_chieu({"a.md": ["a.md"]}) == {}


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
    ung_vien = ["x/(C) A.md", "x/(C) B.md"]
    di_vao = {"x/(C) A.md": ["y/nguon.md"]}
    assert loc_mo_coi(ung_vien, di_vao, []) == ["x/(C) B.md"]


def test_loc_mo_coi_mien_file_nam_truc_tiep_trong_thu_muc_co_muc_luc():
    ung_vien = ["QN OS/03 Projects/P/(C) Ticket — A.md"]
    assert loc_mo_coi(ung_vien, {}, ["QN OS/03 Projects/P"]) == []


def test_loc_mo_coi_khong_mien_file_o_thu_muc_con():
    """Mục lục Dataview của thư mục cha KHÔNG che file nằm sâu hơn một tầng.

    Truy vấn Dataview thường có mệnh đề WHERE lọc hẹp (ví dụ Projects Index chỉ
    chọn file README), nên coi cả cây là «đã được liệt kê» sẽ che mất mồ côi thật.
    """
    ung_vien = ["QN OS/03 Projects/P/06 Iteration Logs/(C) log.md"]
    assert loc_mo_coi(ung_vien, {}, ["QN OS/03 Projects"]) == ung_vien


def test_loc_co_lap_can_ca_hai_chieu_rong():
    ung_vien = ["a.md", "b.md", "c.md"]
    di_ra = {"b.md": ["z.md"]}
    di_vao = {"c.md": ["z.md"]}
    co_muc_tieu = {"a.md", "b.md", "c.md"}
    assert loc_co_lap(ung_vien, di_ra, di_vao, co_muc_tieu) == ["a.md"]


def test_loc_co_lap_bo_qua_file_khong_khai_muc_tieu():
    assert loc_co_lap(["a.md"], {}, {}, set()) == []


def test_co_objective_doc_frontmatter():
    assert co_objective('---\nobjective: "làm gì"\nstatus: nháp\n---\nthân') is True
    assert co_objective('---\nstatus: nháp\n---\nthân') is False
    assert co_objective("không frontmatter") is False
