"""Soát ngăn ca hồi quy evals/dataset/ — mỗi ca đủ frontmatter và phép kiểm
được trỏ tới phải ĐANG TỒN TẠI (ca hồi quy chết là bộ đề đỏ)."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

REPO = Path(__file__).resolve().parents[2]
DATASET = REPO / "evals" / "dataset"


def _cases():
    return [f for f in DATASET.glob("*.md") if f.name != "README.md"]


def test_moi_ca_du_frontmatter_va_checks_ton_tai():
    for f in _cases():
        text = f.read_text(encoding="utf-8")
        fm = {}
        m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
        assert m, f"{f.name}: thiếu frontmatter"
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip().strip("'\"")
        for truong in ("id", "trace_source", "checks"):
            assert fm.get(truong), f"{f.name}: thiếu trường {truong}"
        paths, _, ham = fm["checks"].partition("::")
        test_file = REPO / paths
        assert test_file.exists(), f"{f.name}: {paths} không tồn tại"
        assert f"def {ham}(" in test_file.read_text(encoding="utf-8"), \
            f"{f.name}: hàm {ham} không còn trong {paths}"
