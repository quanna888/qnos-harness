"""Bộ đề cho bảng lân cận wikilink (hạng mục 1 ticket Hai máy dò cấp kho) —
hàm thuần dựng bảng hai chiều, giải đích link, nhận diện thư mục có mục lục
Dataview trỏ vào, và hai máy dò file mồ côi / file cô lập hai chiều."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.wikilink_adjacency import (_is_candidate, index_names, has_objective, reverse_map,
                            gloss, filter_orphans, filter_isolated,
                            tim_dataview_folder, parse_dataview_blocks,
                            dataview_covered)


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


# ------------------------------- mục lục Dataview liệt kê cả cây thư mục con

KHOI_CA_CAY = """```dataview
TABLE WITHOUT ID file.link AS "File"
FROM "QN OS/03 Projects/P"
WHERE file.name != "README" AND file.name != "CLAUDE" AND !contains(file.name, "Index")
SORT file.mtime DESC
LIMIT 2
```"""


def test_doc_khoi_dataview_chi_loai_theo_ten():
    [b] = parse_dataview_blocks(KHOI_CA_CAY)
    assert b["folder"] == "QN OS/03 Projects/P"
    assert b["name_only"] is True
    assert b["limit"] == 2 and b["sort_mtime_desc"] is True
    assert b["excluded_names"] == ["README", "CLAUDE"] and b["excluded_contains"] == ["Index"]


def test_doc_khoi_dataview_loc_hep_khong_phai_chi_loai_theo_ten():
    khoi = '```dataview\nLIST\nFROM "QN OS/03 Projects"\nWHERE file.name = "README"\n```'
    [b] = parse_dataview_blocks(khoi)
    assert b["name_only"] is False


def test_phu_ca_cay_theo_limit_va_thu_tu_sua_moi_nhat():
    mtimes = {
        "QN OS/03 Projects/P/README.md": 99,
        "QN OS/03 Projects/P/(C) 00 — P Index.md": 98,
        "QN OS/03 Projects/P/con/(C) moi.md": 30,
        "QN OS/03 Projects/P/con/(C) giua.md": 20,
        "QN OS/03 Projects/P/con/(C) cu.md": 10,
        "QN OS/03 Projects/Q/(C) khac.md": 50,
    }
    covered = dataview_covered(parse_dataview_blocks(KHOI_CA_CAY), mtimes)
    assert covered == {"QN OS/03 Projects/P/con/(C) moi.md", "QN OS/03 Projects/P/con/(C) giua.md"}


def test_phu_ca_cay_khi_khong_co_limit():
    khoi = KHOI_CA_CAY.replace("LIMIT 2\n", "")
    mtimes = {"QN OS/03 Projects/P/a/(C) x.md": 1, "QN OS/03 Projects/P/b/(C) y.md": 2}
    assert dataview_covered(parse_dataview_blocks(khoi), mtimes) == set(mtimes)


def test_khong_phu_khi_limit_ma_khong_sap_theo_ngay_sua():
    khoi = KHOI_CA_CAY.replace("SORT file.mtime DESC", "SORT file.name ASC")
    mtimes = {"QN OS/03 Projects/P/a/(C) x.md": 1}
    assert dataview_covered(parse_dataview_blocks(khoi), mtimes) == set()


def test_khong_phu_khi_loc_hep():
    khoi = '```dataview\nLIST\nFROM "QN OS/03 Projects"\nWHERE file.name = "README"\n```'
    mtimes = {"QN OS/03 Projects/P/con/(C) x.md": 1}
    assert dataview_covered(parse_dataview_blocks(khoi), mtimes) == set()


def test_loc_mo_coi_va_co_lap_mien_file_da_duoc_muc_luc_liet_ke():
    d = "QN OS/03 Projects/P/con/(C) x.md"
    assert filter_orphans([d], {}, [], covered={d}) == []
    assert filter_isolated([d], {}, {}, {d}, covered={d}) == []


def test_khong_phu_khi_khoi_chi_dem_theo_nhom():
    """Khối GROUP BY chỉ đếm số file theo thư mục, không liệt kê từng file."""
    khoi = KHOI_CA_CAY.replace("SORT file.mtime DESC\nLIMIT 2\n", "GROUP BY file.folder\n")
    mtimes = {"QN OS/03 Projects/P/a/(C) x.md": 1}
    assert dataview_covered(parse_dataview_blocks(khoi), mtimes) == set()


def _khong_phu(khoi):
    mtimes = {"QN OS/03 Projects/P/a/(C) x.md": 1}
    return dataview_covered(parse_dataview_blocks(khoi), mtimes) == set()


def test_khong_phu_khi_where_thu_hai_hoac_vế_and_xuong_dong():
    assert _khong_phu('```dataview\nLIST\nFROM "QN OS/03 Projects/P"\nWHERE file.name != "A"\nWHERE contains(file.tags, "x")\n```')
    assert _khong_phu('```dataview\nLIST\nFROM "QN OS/03 Projects/P"\nWHERE file.name != "A"\n  AND contains(file.tags, "x")\n```')


def test_khong_phu_khi_from_co_them_dieu_kien():
    assert _khong_phu('```dataview\nLIST\nFROM "QN OS/03 Projects/P" AND #tag\n```')
    assert _khong_phu('```dataview\nLIST\nFROM "QN OS/03 Projects/P" AND -"QN OS/03 Projects/P/a"\n```')


def test_khong_phu_khi_truy_van_task_hoac_flatten():
    assert _khong_phu('```dataview\nTASK\nFROM "QN OS/03 Projects/P"\n```')
    assert _khong_phu('```dataview\nLIST\nFROM "QN OS/03 Projects/P"\nFLATTEN file.lists AS l\n```')


def test_khong_phu_khi_sort_cuoi_khong_phai_ngay_sua():
    khoi = KHOI_CA_CAY.replace("SORT file.mtime DESC", "SORT file.mtime DESC\nSORT file.name ASC")
    assert _khong_phu(khoi)


def test_limit_xep_hang_tinh_ca_file_ngoai_vung_quet():
    """File ngoài vùng quét (ví dụ thư mục bị loại khỏi ứng viên) vẫn chiếm chỗ trong N dòng đầu."""
    mtimes = {"QN OS/03 Projects/P/con/(C) moi.md": 30, "QN OS/03 Projects/P/con/(C) cu.md": 10}
    rank = {**mtimes, "QN OS/03 Projects/P/.venv/x.md": 40, "QN OS/03 Projects/P/z/y.md": 35}
    assert dataview_covered(parse_dataview_blocks(KHOI_CA_CAY), mtimes, rank) == set()
