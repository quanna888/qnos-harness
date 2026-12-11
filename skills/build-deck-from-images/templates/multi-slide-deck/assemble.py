# -*- coding: utf-8 -*-
"""Rap toan bo slide co san trong slides/ thanh mot deck theo thu tu.

python3 assemble.py [out.pptx]
Bo qua slide chua co module (in danh sach thieu de ra soat truoc khi giao).
"""
import importlib
import os
import sys

import common
from pptx_kit import text_overlaps


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        common.BUILD_DIR, "deck-editable.pptx")
    os.makedirs(common.BUILD_DIR, exist_ok=True)
    prs = common.new_blank_deck()
    built, missing = [], []
    for n in range(1, common.N_SLIDES + 1):
        try:
            mod = importlib.import_module(f"slides.s{n:02d}")
        except ModuleNotFoundError:
            missing.append(n)
            continue
        kit = common.make_kit(prs, n)
        mod.build(kit)
        built.append(n)
    prs.save(out)
    print("built:", built)
    print("missing:", missing)
    print("saved:", out)
    for idx, n in enumerate(built):
        for line in text_overlaps(out, idx):
            print(f"OVERLAP s{n:02d}:", line)


if __name__ == "__main__":
    main()
