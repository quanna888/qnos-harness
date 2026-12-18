"""Bộ đề cho máy soát văn (gates/lint_prose.py) — cấu phần 1 của ticket
"Máy dò cho luật về chữ và cửa ra cho kho luật".

Máy này đọc chính đoạn văn trả lời, nên hai loại ca phải khóa chặt: ca BẮT ĐÚNG
(luật bị phá thật) và ca KHÔNG ĐƯỢC BẮT (mã, đường dẫn, wikilink, từ đã giải
nghĩa). Bỏ nhóm thứ hai thì tuần chạy chế độ đếm sẽ ngập báo nhầm và cổng bị tắt.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gates import lint_prose as P


def _kinds(text, canonical=frozenset()):
    return [h["kind"] for h in P.lint(text, canonical)]


def _terms(text, canonical=frozenset()):
    return [h["term"] for h in P.lint(text, canonical)]


# ------------------------------------------------------- 1. từ tiếng Anh

def test_bat_tu_tieng_anh_khong_giai_nghia():
    assert "english-term" in _kinds("Chỗ này cần một cái hook chạy lúc kết lượt.")


def test_tha_tu_tieng_anh_co_ngoac_giai_nghia():
    assert _kinds("Chỗ này cần một cái hook (đoạn mã chạy xen vào phiên) mới đủ.") == []


def test_tha_tu_tieng_anh_co_loi_dan_nghia():
    assert _kinds("Ta dùng hook, nghĩa là đoạn mã chạy xen vào phiên, cho việc này.") == []


def test_tha_tu_nam_o_cot_canonical():
    assert _kinds("Bản VSAF này đã chốt.", frozenset({"vsaf"})) == []


def test_tha_tu_trong_ma_va_duong_dan():
    text = "Sửa `hook` trong hooks/check_session_end.py rồi chạy lại."
    # Đường dẫn trần vẫn là tên file thiếu link; ca này chỉ kiểm từ trong mã không bị bắt.
    assert _kinds(text) == ["file-no-link"]


def test_tha_tu_trong_wikilink():
    """Từ tiếng Anh nằm TRONG tên file thì tha; cùng từ đó nằm ngoài thì vẫn bắt."""
    assert _kinds("Xem [[(C) Ticket — Skill image-to-slides]] cho rõ.") == []
    assert "english-term" in _kinds("Xem [[(C) Ticket — Skill image-to-slides]], skill này mới.")


def test_moi_tu_chi_bao_mot_lan_moi_luot():
    assert _terms("Cái hook này và cái hook kia đều là hook.").count("hook") == 1


def test_tha_tu_tieng_viet_khong_dau_trung_dang():
    assert _kinds("Ban do nay chua co gi.") == []


def test_tha_tu_tieng_viet_co_dau():
    assert _kinds("Việc này đã xong, không còn gì phải bàn.") == []


# ------------------------------------------------------- 2. mã đứng trơ

def test_bat_ma_tu_che_dung_tro():
    assert "bare-code" in _kinds("Vấn đề W2 nặng hơn P1.")


def test_tha_ma_da_dang_ky():
    assert "bare-code" not in _kinds("Agent này mới đạt bậc T2 của thang.")


def test_tha_ma_he_thong_co_gach_noi():
    assert "bare-code" not in _kinds("Hệ CHN-02 Core nền tảng super app đã có thương mại.")


def test_tha_ma_that_co_ten_trong_ngoac():
    """C06 là Cục của Bộ Công an, không phải mã tự chế; có tên kèm thì tha."""
    assert "bare-code" not in _kinds("Hồ sơ kết nối C06 (Bộ Công an) phải gửi trước mai.")


def test_tha_ma_that_co_danh_tu_don_vi_dung_truoc():
    assert "bare-code" not in _kinds("Cục C06 yêu cầu hồ sơ năng lực.")


def test_bat_ma_that_dung_tro_khong_ten():
    assert "bare-code" in _kinds("Chuẩn bị hồ sơ C06 gấp trong hôm nay.")


# ------------------------------------------------------- 3. gạch ngang dài

def test_bat_gach_ngang_dai_giua_cau():
    assert "em-dash" in _kinds("Việc này khó — và tốn thời gian.")


def test_tha_gach_ngang_trong_ten_file():
    assert "em-dash" not in _kinds("Đọc [[(C) Ticket — Nhịp bảo trì đêm]] trước.")


def test_tha_gach_ngang_trong_ma():
    assert "em-dash" not in _kinds("Chạy `(C) 2026-08-13 — Ca đêm harness.md` xong thì báo.")


# ------------------------------------------------------- 4. tham chiếu trần

def test_bat_tham_chieu_tran():
    assert "bare-reference" in _kinds("Chi tiết ở mục 7 của tài liệu.")


def test_bat_bang_tren():
    assert "bare-reference" in _kinds("Số liệu lấy từ bảng trên.")


# ------------------------------------------------------- hạ tầng

def test_doan_sach_khong_bao_gi():
    assert P.lint("Ca đêm đã chạy lại được, báo cáo nằm trong thư mục tháng.") == []


def test_mask_giu_nguyen_do_dai():
    text = "Sửa `hook` rồi xem [[Ghi chú]] nhé."
    assert len(P.mask_non_prose(text)) == len(text)


def test_load_glossary_khong_thay_tep_thi_tra_rong():
    assert P.load_glossary(Path("/khong/co/file/prose-glossary.json")) == frozenset()


def test_build_glossary_boc_bang_thuat_ngu(tmp_path):
    """Từ đã được một bảng thuật ngữ định nghĩa thì không phải giải nghĩa lại."""
    f = tmp_path / "(C) Ticket — thử.md"
    f.write_text("# Thử\n\n## Bảng thuật ngữ\n\n| Thuật ngữ | Nghĩa |\n|---|---|\n"
                 "| Prompt injection | chiêu nhét lệnh giả |\n", encoding="utf-8")
    names = P.build_glossary(tmp_path)
    assert "injection" in names and "prompt" in names


def test_build_glossary_bo_qua_bang_ngoai_muc_thuat_ngu(tmp_path):
    f = tmp_path / "(C) Ticket — khác.md"
    f.write_text("# Khác\n\n## Phạm vi\n\n| Cấu phần | Nội dung |\n|---|---|\n"
                 "| Dashboard | trang |\n\n## Bảng thuật ngữ\n\n| Thuật ngữ | Nghĩa |\n"
                 "|---|---|\n| Idempotent | chạy lại an toàn |\n", encoding="utf-8")
    names = P.build_glossary(tmp_path)
    assert "idempotent" in names and "dashboard" not in names


def test_tu_trong_so_tu_vung_thi_tha():
    assert _kinds("Cái hook này chạy lúc kết lượt.", frozenset({"hook"})) == []


def test_lint_chuoi_rong():
    assert P.lint("") == []


def test_tham_chieu_kem_ten_trong_ngoac_kep_thi_tha():
    """Ca hồi quy: che ngoặc kép cho phép kiểm gạch ngang đã làm phép kiểm tham
    chiếu mất luôn dấu hiệu có tên, đẩy số báo nhầm từ 110 lên 189 trên cùng vết."""
    assert _kinds('Chi tiết ở mục 3 của "Chuẩn văn bản".') == []


def test_ma_thang_tieng_viet_khong_bi_bat():
    assert "bare-code" not in _kinds("Số liệu T8 đã khớp với sổ.")


def test_gach_ngang_trong_ten_muc_trich_dan_thi_tha():
    assert "em-dash" not in _kinds('Xem mục "Cấp repo — bộ vai ba chân" cho rõ.')


def test_dinh_danh_ghep_la_ten_khong_phai_tu():
    """Tên repo và tên skill viết ghép bằng gạch nối là TÊN, không đòi giải nghĩa."""
    assert _kinds("Sửa trong qnos-harness rồi phát hành.") == []


def test_nhan_ky_thoi_gian_khong_bi_bat():
    """H2 là nửa cuối năm, Q3 là quý ba — nhãn kỳ, không phải mã cần tên."""
    assert "bare-code" not in _kinds("Kế hoạch H2 và số liệu Q3 đã khớp.")


# ------------------------------------- báo nhầm đo được trên vết ngày 13/11/2026

def test_tha_ten_chi_so_co_dinh_nghia_sau_dau_hai_cham():
    """Mẫu báo nhầm lớn nhất của lần đo 13/11: 9 trên 13 ca nhầm là tên chỉ số
    đã kèm định nghĩa ngay sau dấu hai chấm."""
    assert _kinds("- 3.13 Mutation score: đo xem kiểm thử có bắt được lỗi cố ý.") == []
    assert _kinds("- 1.11 Trust and satisfaction: mức tin và hài lòng.") == []


def test_tha_tu_in_dam_co_ngoac_giai_nghia():
    """Dấu in đậm chen giữa từ và ngoặc giải nghĩa không làm mất lời giải nghĩa."""
    assert _kinds("- **Trace** (đường đi đầy đủ của một lời gọi) vào kho.") == []


def test_tha_tu_tieng_anh_nam_trong_ngoac_sau_tu_tieng_viet():
    """Tiếng Việt trước, tiếng Anh trong ngoặc cũng là một lối giải nghĩa."""
    assert _kinds("Mỗi lượt chạy có một vết (trace) ghi lại từng lần gọi.") == []


def test_tha_ten_rieng_nhieu_tu_viet_hoa():
    """Tên khung, tên sản phẩm viết hoa liền nhau là TÊN, không phải thuật ngữ."""
    assert _kinds("Nhóm lấy từ khung DX AI Measurement Framework đang dùng.") == []


def test_van_bat_tu_tieng_anh_dung_tro_giua_cau():
    """Bốn ca bắt đúng của lần đo 13/11 phải giữ nguyên."""
    assert "english-term" in _kinds("Điểm benchmark công khai chỉ cho biết năng lực chung.")
    assert "english-term" in _kinds("Hai con số khác hẳn nhau. Review rejection phải tách riêng.")


def test_tha_o_bang_tinh_va_so_phien_ban():
    assert "bare-code" not in _kinds("Ô A2 chưa được sửa, ô B2 ghi tên một phòng.")
    assert "bare-code" not in _kinds("Phần này lùi sang mốc V4.3 của kế hoạch.")


def test_van_bat_ma_muc_dung_tro():
    assert "bare-code" in _kinds("Theo C1 của báo cáo thì 52 phần trăm đơn bị loại.")


def test_tha_gach_ngang_noi_hai_so_hoac_hai_ky_hieu():
    assert "em-dash" not in _kinds("Ba việc ở dòng 247–249 thuộc nhiệm vụ nào.")
    assert "em-dash" not in _kinds("Quan hệ dòng việc với hệ là n–1 theo dữ liệu.")


def test_ngoac_chi_chua_ten_nguon_khong_phai_loi_giai_nghia():
    """Ngoặc sau từ chỉ tính là giải nghĩa khi trong ngoặc có chữ tiếng Việt.
    "active developer (GitHub)" là ngoặc ghi nguồn, từ vẫn đứng trơ."""
    assert "english-term" in _kinds("Hai chỉ số rõ nhất là WAU và active developer (GitHub) hiện nay.")


# ------------------------------------- lỗi do review mã nêu ngày 13/11/2026

def test_van_bat_gach_ngang_dai_viet_sat_chu():
    """Miễn trừ cho khoảng số không được nuốt dấu gạch ngang viết sát chữ."""
    assert "em-dash" in _kinds("Hệ thống chạy—tức là tự động—rất nhanh.")


def test_dau_hai_cham_giua_cau_khong_phai_loi_giai_nghia():
    """Dấu hai chấm chỉ là lời giải nghĩa khi cụm tiếng Anh đứng đầu dòng hoặc đầu mục."""
    assert "english-term" in _kinds("Lưu ý về pipeline: kết quả sai hoàn toàn.")


def test_tu_viet_hoa_canh_chu_tieng_viet_khong_phai_ten_rieng():
    assert "english-term" in _kinds("Hãy mở Dashboard Mới để xem số liệu.")
    assert "english-term" in _kinds("Xem Dashboard để biết số liệu hôm nay.")


# ------------------------------------------- phép kiểm của bài học lặp lại

def _terms_of(text, kind):
    return [h["term"] for h in P.lint(text) if h["kind"] == kind]


def test_ma_chu_gach_so_dung_tro_bi_bat_con_ma_co_ten_thi_khong():
    assert _terms_of("Bảng dưới có TV-122 là việc chậm nhất.", "dash-code") == ["TV-122"]
    assert _terms_of("Hệ FIN-01 (Ví điện tử) đã chạy.", "dash-code") == []
    assert _terms_of("Băm bằng SHA-1 cho nhanh.", "dash-code") == []
    assert _terms_of("Mẫu `TV-122` là dạng mã.", "dash-code") == []


def test_ten_file_khong_co_link_bi_bat():
    assert _terms_of("Tôi đã sửa file `map.md` hôm nay.", "file-no-link") == ["map.md"]
    assert _terms_of("Tôi đã sửa [map.md](tasks/map.md) hôm nay.", "file-no-link") == []
    assert _terms_of("Mở [(C) Bộ công cụ.md](a/(C)%20Bộ%20công%20cụ.md) ra xem.", "file-no-link") == []
    assert _terms_of("File `(C) Bộ công cụ trụ cột 01.md`, mục hai.", "file-no-link") == ["(C) Bộ công cụ trụ cột 01.md"]
