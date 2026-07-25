"""Ca hồi quy cho install._copy_one: đích là symlink gãy sót từ đợt cũ.

Bug thật (Đợt 5 để sót symlink `.claude/skills/<tên> -> ../../05 Skills/<tên>`
sau khi giải thể 05 Skills): mkdir(exist_ok=True) đè symlink gãy nổ
FileExistsError làm make release chết giữa chừng. _copy_one phải tự gỡ
symlink (gãy hay không) ở đích và cha của đích trước khi vật hóa.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from install.install import _copy_one


def _src(tmp_path):
    src = tmp_path / "goc" / "SKILL.md"
    src.parent.mkdir()
    src.write_text("noi dung goc\n", encoding="utf-8")
    return src


def test_cha_cua_dich_la_symlink_gay(tmp_path):
    src = _src(tmp_path)
    skills = tmp_path / "vault" / "skills"
    skills.mkdir(parents=True)
    (skills / "ten-skill").symlink_to(tmp_path / "05 Skills" / "ten-skill")  # đích không tồn tại
    dst = skills / "ten-skill" / "SKILL.md"
    _copy_one(src, dst, stamp=False)
    assert dst.read_text(encoding="utf-8") == "noi dung goc\n"
    assert not (skills / "ten-skill").is_symlink()


def test_dich_la_symlink_gay(tmp_path):
    src = _src(tmp_path)
    skills = tmp_path / "vault" / "skills"
    skills.mkdir(parents=True)
    dst = skills / "SKILL.md"
    dst.symlink_to(tmp_path / "khong-ton-tai.md")
    _copy_one(src, dst, stamp=False)
    assert dst.read_text(encoding="utf-8") == "noi dung goc\n"
    assert not dst.is_symlink()


def test_duong_binh_thuong_khong_anh_huong(tmp_path):
    src = _src(tmp_path)
    dst = tmp_path / "vault" / "skills" / "ten-skill" / "SKILL.md"
    _copy_one(src, dst, stamp=False)
    assert dst.read_text(encoding="utf-8") == "noi dung goc\n"
