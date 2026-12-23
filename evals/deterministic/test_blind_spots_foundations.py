"""Bộ đề cho máy dò «kho căn cứ» của ca đêm (luật vault-foundations, nhịp BẢO TRÌ):

  a. CĂN CỨ TỰ CHẾ — khối Căn cứ trong tài liệu nêu khóa không có trong kho
     (lọt lưới lint lúc viết, hoặc mục kho bị xóa sau khi tài liệu đã trỏ).
  b. CĂN CỨ MỒ CÔI — mục kho không có tham chiếu nào sau thời gian cách ly
     (FOUNDATION_QUARANTINE_DAYS) → đề xuất xóa theo luật tinh gọn.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import blind_spots as B


DOC = (
    "# Tài liệu\n\nthân bài nhắc `khoa-ngoai-muc` không tính.\n\n"
    "## Căn cứ\n\n- `five-whys`: đã truy tới cơ chế.\n- `khung-tu-che`: nghe kêu.\n\n"
    "## Mục sau\n\nnhắc `khoa-sau-muc` cũng không tính.\n"
)


def test_can_cu_keys_chi_boc_trong_muc_can_cu():
    assert B.can_cu_keys(DOC) == ["five-whys", "khung-tu-che"]


def test_can_cu_keys_khong_co_muc_thi_rong():
    assert B.can_cu_keys("# Tài liệu\n\nthân nhắc `mot-khoa` ngoài mục.\n") == []


def test_foundation_key_rows_bao_khoa_mo_coi_qua_han():
    rows = B.foundation_key_rows(
        kho_keys={"five-whys", "conclusion-first"},
        ref_counts={"five-whys": 2, "conclusion-first": 0},
        key_ages_days={"five-whys": 200, "conclusion-first": 200},
    )
    assert len(rows) == 1
    assert "conclusion-first" in rows[0] and "đề xuất xóa" in rows[0]


def test_foundation_key_rows_khoa_moi_chua_du_han_thi_tha():
    rows = B.foundation_key_rows(
        kho_keys={"conclusion-first"},
        ref_counts={"conclusion-first": 0},
        key_ages_days={"conclusion-first": 5},
    )
    assert rows == []


def test_foundation_key_rows_khoa_chua_commit_thi_tha():
    rows = B.foundation_key_rows(
        kho_keys={"conclusion-first"},
        ref_counts={"conclusion-first": 0},
        key_ages_days={"conclusion-first": None},
    )
    assert rows == []


def test_unknown_key_rows_bao_khoa_tu_che_kem_ten_file():
    rows = B.unknown_key_rows("(C) Thử.md", ["five-whys", "khung-tu-che"],
                              kho_keys={"five-whys"})
    assert len(rows) == 1
    assert "khung-tu-che" in rows[0] and "(C) Thử.md" in rows[0]


def test_skill_technique_keys_doc_ca_frontmatter_va_overlay(tmp_path):
    """Hai đường khai của luật hai đường: frontmatter skill nhà + overlay skill ngoại."""
    sk = tmp_path / "skills" / "write-x"
    sk.mkdir(parents=True)
    (sk / "SKILL.md").write_text(
        "---\nname: write-x\ntechniques: [five-whys, togaf]\n---\nthân.", encoding="utf-8")
    mf = tmp_path / "manifests"
    mf.mkdir()
    (mf / "skill-foundations.json").write_text(
        '{"skills": {"humanizer": {"origin": "plugin", "techniques": ["humanizer-signs-of-ai"]}}}',
        encoding="utf-8")
    keys = B.skill_technique_keys(tmp_path)
    assert keys["write-x"] == ["five-whys", "togaf"]
    assert keys["overlay:humanizer"] == ["humanizer-signs-of-ai"]


# ---- mục nháp có hạn sống và có lô chờ duyệt
def test_draft_expiry_bao_muc_nhap_mot_tai_lieu_qua_han():
    rows = B.foundation_draft_expiry_rows(
        kho_status={"a": "nháp", "b": "nháp", "c": "đã chốt", "d": "nháp"},
        ref_counts={"a": 1, "b": 2, "c": 1, "d": 1},
        key_ages_days={"a": 120, "b": 120, "c": 120, "d": 10},
    )
    assert len(rows) == 1 and "`a`" in rows[0] and "đề xuất xóa" in rows[0]


def test_draft_expiry_khoa_chua_commit_thi_tha():
    rows = B.foundation_draft_expiry_rows({"a": "nháp"}, {"a": 1}, {"a": None})
    assert rows == []



def test_can_cu_keys_doc_khoa_mot_tu_va_khoa_bat_dau_bang_so_o_o_dau_bang():
    doc = ("# Tài liệu\n\n## Căn cứ\n\n| Khóa | Tên | Áp vào đâu trong file này |\n|---|---|---|\n"
           "| `okr` | OKR | Bước 1 |\n| `4dx-execution` | 4DX | Bước 3 |\n"
           "| `kaizen` | Kaizen | Bước 4 |\n| `five-whys` | Năm lần tại sao | Bước 2 |\n")
    assert B.can_cu_keys(doc) == ["okr", "4dx-execution", "kaizen", "five-whys"]



def test_can_cu_keys_khong_doc_o_dau_cua_bang_khac_trong_muc():
    doc = ("# Tài liệu\n\n## Căn cứ\n\n| Công cụ | Ghi chú |\n|---|---|\n| `python` | chạy script |\n")
    assert B.can_cu_keys(doc) == []


def test_mentioned_keys_bat_khoa_trong_dau_nhay_nguoc_o_bat_ky_dau():
    kho = {"wardley-mapping", "okr", "five-whys"}
    text = "Ghi chú dùng `wardley-mapping` để vẽ, và `okr` cho mục tiêu; `khong-co` thì bỏ; five-whys trần thì bỏ."
    assert B.mentioned_keys(text, kho) == {"wardley-mapping", "okr"}
