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
    assert _kinds(text) == []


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
