"""Bộ đề cho hợp đồng căn cứ của skill (luật vault-foundations, giải pháp hai đường):

  - Skill NHÀ khai `techniques:` trong frontmatter SKILL.md.
  - Skill NGOẠI (clone có source / plugin) khai trong manifests/skill-foundations.json.

Gate: mọi khóa khai ở CẢ HAI đường phải tồn tại trong kho căn cứ của vault
(QN OS/06 Ontology/foundations.md). Máy không có vault (repo public chạy CI nơi
khác) → các ca đối chiếu kho tự bỏ qua, các ca khuôn khai báo vẫn chạy.

Luật hai đường: skill có khai `source:`/`upstream:` (file của tác giả gốc) thì
KHÔNG được khai techniques trong frontmatter — hợp đồng của nó phải nằm ở overlay.
"""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

REPO = Path(__file__).resolve().parents[2]
OVERLAY = REPO / "manifests" / "skill-foundations.json"
KHO_KEY_ROW = re.compile(r"^\|\s*`([a-z0-9-]+)`\s*\|")
TECHNIQUES_LINE = re.compile(r"^techniques:\s*\[([^\]]*)\]\s*$", re.MULTILINE)
EXTERNAL_MARK = re.compile(r"^(source|upstream):", re.MULTILINE)


def _frontmatter(text: str) -> str:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    return m.group(1) if m else ""


def _skill_techniques() -> dict[str, list[str]]:
    out = {}
    for f in sorted((REPO / "skills").glob("*/SKILL.md")):
        m = TECHNIQUES_LINE.search(_frontmatter(f.read_text(encoding="utf-8")))
        if m:
            out[f.parent.name] = [k.strip() for k in m.group(1).split(",") if k.strip()]
    return out


def _kho_keys():
    from llmops.config import VAULT_QN_OS
    kho = VAULT_QN_OS / "06 Ontology" / "foundations.md"
    if not kho.exists():
        return None
    return {m.group(1) for ln in kho.read_text(encoding="utf-8").splitlines()
            if (m := KHO_KEY_ROW.match(ln))}


def test_skill_ngoai_khong_khai_techniques_trong_frontmatter():
    """Đường khai theo quyền sở hữu file: file có source/upstream → overlay, không frontmatter."""
    for f in sorted((REPO / "skills").glob("*/SKILL.md")):
        fm = _frontmatter(f.read_text(encoding="utf-8"))
        if EXTERNAL_MARK.search(fm):
            assert not TECHNIQUES_LINE.search(fm), \
                f"{f.parent.name}: skill ngoại phải khai techniques ở manifests/skill-foundations.json"


def test_overlay_dung_khuon_va_chi_khai_skill_ngoai():
    d = json.loads(OVERLAY.read_text(encoding="utf-8"))
    assert isinstance(d.get("skills"), dict) and d["skills"], "overlay rỗng"
    for skill_name, entry in d["skills"].items():
        assert entry.get("origin"), f"{skill_name}: thiếu origin"
        # techniques phải KHAI (danh sách rỗng hợp lệ — skill thuần công cụ không viện khung)
        assert "techniques" in entry, f"{skill_name}: thiếu trường techniques"
        local = REPO / "skills" / skill_name / "SKILL.md"
        if local.exists():
            assert EXTERNAL_MARK.search(_frontmatter(local.read_text(encoding="utf-8"))), \
                f"{skill_name}: skill nhà thì khai frontmatter, không vào overlay"


def test_ban_do_quy_trinh_sinh_du_moi_skill(tmp_path, monkeypatch):
    """Test khói máy sinh bản đồ 5 ô: chạy được và phủ đủ tên mọi skill trong repo
    lẫn skill khai ở overlay (không ghi vào repo — trỏ output ra tmp)."""
    from tools import gen_process_map as G
    monkeypatch.setattr(G, "OUT", tmp_path / "process-map.md")
    G.main()
    body = (tmp_path / "process-map.md").read_text(encoding="utf-8")
    for f in (REPO / "skills").glob("*/SKILL.md"):
        assert f"### {f.parent.name}" in body, f"bản đồ thiếu skill {f.parent.name}"
    d = json.loads(OVERLAY.read_text(encoding="utf-8"))
    for skill_name in d["skills"]:
        assert skill_name in body, f"bản đồ thiếu skill overlay {skill_name}"


def test_moi_khoa_khai_deu_ton_tai_trong_kho():
    kho = _kho_keys()
    if kho is None:
        pytest.skip("máy này không có vault QN OS — gate đối chiếu kho chạy trên máy chủ vault")
    declared = _skill_techniques()
    d = json.loads(OVERLAY.read_text(encoding="utf-8"))
    for skill_name, entry in d["skills"].items():
        declared[f"overlay:{skill_name}"] = entry["techniques"]
    missing = {s: [k for k in keys if k not in kho] for s, keys in declared.items()}
    missing = {s: ks for s, ks in missing.items() if ks}
    assert not missing, f"khóa chưa đăng ký trong kho căn cứ: {missing}"
