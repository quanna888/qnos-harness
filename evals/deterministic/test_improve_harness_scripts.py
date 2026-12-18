"""Script của skill improve-harness: lập bảng thành phần cùng việc, soát bảng đã xử lý hết."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skills" / "improve-harness" / "scripts"))

import map_same_job as m  # noqa: E402


def _skill(root: Path, name: str, desc: str, source: str = "") -> None:
    d = root / "skills" / name
    (d / "scripts").mkdir(parents=True)
    extra = f"source: {source}\n" if source else ""
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n{extra}---\nthân\n", encoding="utf-8")


def test_liet_ke_skill_kem_hoat_dong_doi_tuong_va_nguon(tmp_path):
    _skill(tmp_path, "build-deck", "Dựng bộ slide. Câu sau.")
    _skill(tmp_path, "build-slide-from-image", "Dựng slide giống ảnh.")
    _skill(tmp_path, "html-anything", "Đổi md sang html.", source="github.com/x/y")
    rows = {r["component"]: r for r in m.list_skills(tmp_path)}
    assert rows["skills/build-deck"]["activity"] == "Tạo mới"
    assert rows["skills/build-slide-from-image"]["object"] == "slide"
    assert rows["skills/build-slide-from-image"]["input"] == "image"
    assert rows["skills/build-deck"]["summary"] == "Dựng bộ slide."
    assert rows["skills/html-anything"]["origin"] == "nhap-tu-ngoai"


def test_nhom_theo_hoat_dong_chi_giu_nhom_tu_hai_thanh_phan(tmp_path):
    _skill(tmp_path, "build-deck", "a.")
    _skill(tmp_path, "build-slide-from-image", "b.")
    _skill(tmp_path, "review-c-file", "c.")
    groups = m.group_by_activity(m.list_skills(tmp_path))
    assert list(groups) == ["Tạo mới"]


def test_script_trung_ten_giua_cac_skill(tmp_path):
    for s in ("write-document", "track-signals"):
        _skill(tmp_path, s, "x.")
        (tmp_path / "skills" / s / "scripts" / "skill_run_log.py").write_text(s, encoding="utf-8")
    dup = m.duplicate_scripts(tmp_path)
    assert dup == [{"script": "skill_run_log.py", "copies": 2, "variants": 2,
                    "skills": ["track-signals", "write-document"]}]


def test_bang_phai_co_hanh_dong_va_ly_do(tmp_path):
    rows = [{"component": "skills/a", "action": "giữ", "reason": "việc khác: soát file"},
            {"component": "skills/b", "action": "xóa", "reason": ""},
            {"component": "skills/c", "action": "nhập vào", "reason": "trùng", "into": ""}]
    errs = m.check_table(rows, tmp_path)
    assert len(errs) == 2 and "skills/b" in errs[0] and "skills/c" in errs[1]


def test_dong_go_ma_thanh_phan_con_thi_chua_xong(tmp_path):
    _skill(tmp_path, "build-x", "a.")
    rows = [{"component": "skills/build-x", "action": "gỡ", "reason": "trùng build-deck"}]
    assert m.check_table(rows, tmp_path, applied=True)
    assert not m.check_table(rows, tmp_path, applied=False)


def test_lenh_check_doc_file_bang(tmp_path, capsys):
    f = tmp_path / "bang.json"
    f.write_text(json.dumps([{"component": "skills/a", "action": "giữ", "reason": "việc khác"}]), encoding="utf-8")
    assert m.main(["check", "--table", str(f), "--repo", str(tmp_path)]) == 0


# ---------------------------------------------------------------- một bản sổ chạy skill

def test_so_chay_skill_chi_mot_ban_va_moi_cho_import_tro_dung():
    """Sổ chạy skill dùng chung một bản ở write-document; script import nó phải thêm đúng thư mục đó."""
    skills = REPO / "skills"
    assert [p.parts[-3] for p in skills.glob("*/scripts/skill_run_log.py")] == ["write-document"]
    sai = []
    for p in skills.glob("*/scripts/*.py"):
        if p.parts[-3] == "write-document":
            continue
        t = p.read_text(encoding="utf-8")
        if "from skill_run_log" in t or "import skill_run_log" in t:
            if '"write-document" / "scripts"' not in t:
                sai.append(str(p.relative_to(REPO)))
    assert not sai, sai


def test_dong_nhap_vao_ma_ban_cu_con_hoac_dich_chua_co_thi_chua_xong(tmp_path):
    """Đã áp mà bản cũ còn (kể cả dạng glob) hoặc thành phần nhận chưa có thì chưa xong."""
    _skill(tmp_path, "build-a", "x")
    for s in ("one", "two"):
        (tmp_path / "skills" / s / "scripts").mkdir(parents=True)
        (tmp_path / "skills" / s / "scripts" / "log.py").write_text("x", encoding="utf-8")
    rows = [
        {"component": "skills/build-a", "action": "nhập vào", "into": "skills/build-b", "reason": "r"},
        {"component": "skills/*/scripts/log.py", "action": "nhập vào", "into": "skills/one/scripts/log.py", "reason": "r"},
    ]
    errs = m.check_table(rows, tmp_path, applied=True)
    assert len(errs) == 3, errs  # build-a còn, build-b chưa có, skills/two còn bản chép
    (tmp_path / "skills" / "build-b").mkdir()
    import shutil
    shutil.rmtree(tmp_path / "skills" / "build-a")
    (tmp_path / "skills" / "two" / "scripts" / "log.py").unlink()
    assert m.check_table(rows, tmp_path, applied=True) == []
