"""Bộ đề cho phép kiểm «khối Căn cứ» của lint máy (luật vault-foundations).

Ca gốc: file loại khung-phuong-phap / bao-cao viện khung tự chế hoặc không nêu
căn cứ nào — luật kho căn cứ đòi sản phẩm trỏ về khóa đã đăng ký trong
`06 Ontology/foundations.md`. Đây là phần máy kiểm được của luật đó; độ thật
của việc ÁP phép thử là việc của giám khảo LLMops, máy không kiểm.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gates import lint_document as L

KHO = (
    "| Khóa | Tên | Nguồn | Phép thử | Dùng khi nào | Trạng thái |\n|---|---|---|---|---|---|\n"
    "| `conclusion-first` | Kết luận trước | Minto 1987 | \"?\" | mọi văn bản | đã chốt |\n"
    "| `five-whys` | Truy nguyên nhân gốc | Ohno 1988 | \"?\" | chẩn lỗi | nháp |\n"
)

BANG = "| Khóa | Tên | Áp vào đâu trong file này |\n|---|---|---|\n"

FM = ('---\nobjective: "một câu"\nstatus: "nháp"\nloai: "khung-phuong-phap"\n---\n'
      "**File này là gì:** thử.\n\n**Dùng khi nào:** thử.\n\n**Đứng đâu:** thử.\n\n"
      "> [!note]- Luật vận hành (cho Claude)\n> thử.\n\n")


def errors(tmp_path, than, co_kho=True):
    """Ghi file thử vào một vault giả (có/không có kho căn cứ), trả các thông báo lỗi."""
    if co_kho:
        kho = tmp_path / "06 Ontology" / "foundations.md"
        kho.parent.mkdir(parents=True, exist_ok=True)
        kho.write_text(KHO, encoding="utf-8")
    L._KHO_CAN_CU_CACHE.clear()
    f = tmp_path / "(C) Thử.md"
    f.write_text(FM + than, encoding="utf-8")
    return [m for _, m in (L.lint(str(f)) or [])]


def test_doc_duoc_khoa_tu_kho(tmp_path):
    errors(tmp_path, "thân.\n\n## Căn cứ\n\n" + BANG
           + "| `five-whys` | Truy nguyên nhân gốc | Mục chẩn lỗi, nháp |\n")
    _, keys = L.load_foundation_keys(str(tmp_path / "(C) Thử.md"))
    assert keys == {"conclusion-first", "five-whys"}


def test_thieu_muc_can_cu_thi_do(tmp_path):
    errs = errors(tmp_path, "thân bài không có mục căn cứ.")
    assert any("thiếu mục 'Căn cứ'" in e for e in errs)


def test_muc_can_cu_khong_tro_khoa_nao_thi_do(tmp_path):
    errs = errors(tmp_path, "thân.\n\n## Căn cứ\n\nViết chay không trỏ khóa.\n")
    assert any("không trỏ khóa nào" in e for e in errs)


def test_khoa_da_dang_ky_thi_sach(tmp_path):
    errs = errors(tmp_path, "thân.\n\n## Căn cứ\n\n" + BANG
                  + "| `conclusion-first` | Kết luận trước | Câu chốt đã lên đầu mục Tóm tắt |\n"
                  + "| `five-whys` | Truy nguyên nhân gốc | Mục Nguyên nhân gốc, nháp |\n")
    assert not any("Căn cứ" in e or "căn cứ" in e for e in errs)


def test_thieu_dong_tieu_de_bang_thi_do(tmp_path):
    errs = errors(tmp_path, "thân.\n\n## Căn cứ\n\n- `conclusion-first`: câu chốt đã lên đầu.\n")
    assert any("thiếu dòng tiêu đề bảng ba cột" in e for e in errs)


def test_o_ap_vao_dau_rong_thi_do(tmp_path):
    errs = errors(tmp_path, "thân.\n\n## Căn cứ\n\n" + BANG
                  + "| `conclusion-first` | Kết luận trước |  |\n")
    assert any("rỗng" in e and "conclusion-first" in e for e in errs)


def test_khoa_nhap_khong_khai_nhan_thi_do(tmp_path):
    errs = errors(tmp_path, "thân.\n\n## Căn cứ\n\n" + BANG
                  + "| `five-whys` | Truy nguyên nhân gốc | Mục Nguyên nhân gốc của file |\n")
    assert any("còn trạng thái nháp" in e and "five-whys" in e for e in errs)


def test_khoa_khong_co_dong_rieng_thi_do(tmp_path):
    errs = errors(tmp_path, "thân.\n\n## Căn cứ\n\n" + BANG
                  + "| `conclusion-first` | Kết luận trước | Câu chốt lên đầu |\n"
                  + "\nCăn cứ `five-whys` nhắc trong văn xuôi chứ không có dòng riêng.\n")
    assert any("không có dòng riêng" in e and "five-whys" in e for e in errs)


def test_khoa_ngoai_kho_thi_do(tmp_path):
    errs = errors(tmp_path, "thân.\n\n## Căn cứ\n\n- `khung-tu-che`: nghe rất kêu.\n")
    assert any("không có trong kho căn cứ" in e and "khung-tu-che" in e for e in errs)


def test_vault_khong_co_kho_thi_fail_open(tmp_path):
    errs = errors(tmp_path, "thân bài không có mục căn cứ.", co_kho=False)
    assert not any("Căn cứ" in e for e in errs)


def test_loai_khac_khong_doi_khoi_can_cu(tmp_path):
    kho = tmp_path / "06 Ontology" / "foundations.md"
    kho.parent.mkdir(parents=True, exist_ok=True)
    kho.write_text(KHO, encoding="utf-8")
    L._KHO_CAN_CU_CACHE.clear()
    f = tmp_path / "(C) Thử.md"
    f.write_text(FM.replace("khung-phuong-phap", "nguyen-tac-tham-chieu") + "thân.", encoding="utf-8")
    errs = [m for _, m in (L.lint(str(f)) or [])]
    assert not any("Căn cứ" in e for e in errs)
