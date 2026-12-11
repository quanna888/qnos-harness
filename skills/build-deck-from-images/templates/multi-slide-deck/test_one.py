# -*- coding: utf-8 -*-
"""Build + render thu MOT slide: python3 test_one.py 07

Tao build/qa-sNN/test-sNN.pptx (1 slide), render PNG bang QuickLook,
chay QA chong chu. In duong dan PNG de xem bang mat.
"""
import importlib
import os
import sys

import common
from pptx_kit import quicklook, text_overlaps


def main() -> None:
    n = int(sys.argv[1])
    mod = importlib.import_module(f"slides.s{n:02d}")
    prs = common.new_blank_deck()
    kit = common.make_kit(prs, n)
    mod.build(kit)
    qa_dir = os.path.join(common.BUILD_DIR, f"qa-s{n:02d}")
    os.makedirs(qa_dir, exist_ok=True)
    out = os.path.join(qa_dir, f"test-s{n:02d}.pptx")
    prs.save(out)
    png = quicklook(out, qa_dir, move_last_first=False)
    print("PPTX:", out)
    print("PNG :", png)
    for line in text_overlaps(out, 0):
        print("OVERLAP:", line)


if __name__ == "__main__":
    main()
