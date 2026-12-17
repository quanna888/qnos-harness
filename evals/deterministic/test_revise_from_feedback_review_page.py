"""Kiểm script dựng trang duyệt ở chế độ artifact-review của skill revise-from-feedback."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "revise-from-feedback" / "scripts" / "build_review_page.py"
spec = importlib.util.spec_from_file_location("build_review_page", SCRIPT)
brp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(brp)

SPEECH = """# Bài mẫu

**Slide 1: Mở đầu**

Đoạn một.

Đoạn **hai**.

**Slide 2: Kết**

Lời cảm ơn.

## Phụ lục

Không thuộc slide nào.
"""


def _setup(tmp_path, numbers):
    md = tmp_path / "noi-dung.md"
    md.write_text(SPEECH, encoding="utf-8")
    img = tmp_path / "anh"
    img.mkdir()
    for n in numbers:
        (img / f"slide-{n:02d}.png").write_bytes(b"x")
    return md, img, tmp_path / "trang"


def test_tach_slide_va_bo_phan_sau_de_muc():
    slides = brp.parse_speech(SPEECH)
    assert [s["n"] for s in slides] == [1, 2]
    assert slides[0]["paras"] == ["Đoạn một.", "Đoạn **hai**."]
    assert slides[1]["paras"] == ["Lời cảm ơn."]


def test_dung_trang_khi_anh_khop_slide(tmp_path):
    md, img, out = _setup(tmp_path, [1, 2])
    assert brp.main(["build", "--speech", str(md), "--images", str(img), "--out", str(out)]) == 0
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "img/s-01.png" in page and "<b>hai</b>" in page and "Phụ lục" not in page
    assert sorted(p.name for p in (out / "img").iterdir()) == ["s-01.png", "s-02.png"]


def test_dung_khi_thieu_hoac_thua_anh(tmp_path):
    md, img, out = _setup(tmp_path, [1, 3])
    assert brp.main(["build", "--speech", str(md), "--images", str(img), "--out", str(out)]) == 1
    assert not (out / "index.html").exists()


def test_bao_trang_doi_ngoai_phien(tmp_path):
    out = tmp_path / "trang"
    out.mkdir()
    assert brp.main(["live", "--out", str(out), "--version", "v1"]) == 1
    brp.main(["record", "--out", str(out), "--slug", "abc", "--version", "v1"])
    assert brp.main(["live", "--out", str(out), "--version", "v1"]) == 0
    assert brp.main(["live", "--out", str(out), "--version", "v2"]) == brp.CHANGED_ELSEWHERE
