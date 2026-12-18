# -*- coding: utf-8 -*-
"""Khung dung chung cho harness dung deck NHIEU slide tu anh (skill build-slide-from-image, che do python-pptx).

Cach dung: CHEP ca thu muc templates/multi-slide-deck/ ra thu muc lam viec (WORK) roi sua
khoi CAU HINH duoi day cho tung deck. Moi slide la mot module slides/sNN.py
voi dung mot ham public build(kit). He toa do: PIXEL cua anh nguon SRC_SIZE.
"""
import os
import sys

WORK = os.path.dirname(os.path.abspath(__file__))

# ==== CAU HINH — SUA CHO TUNG DECK ==========================================
# Thu muc chua pptx_kit.py (skill build-slide-from-image da vat hoa)
KIT_DIR = os.path.expanduser(
    "~/Projects/AI Brain/QN OS/.claude/skills/build-slide-from-image/scripts")
SRC_SIZE = (3068, 1726)   # kich thuoc pixel anh nguon (sau crop_slides.py)
N_SLIDES = 38             # tong so slide cua deck
FONT = "Arial"

# Bang mau brand do tu anh (mode_color cac vung LON — cam lay mau 1 pixel)
RED = (0xE1, 0x0A, 0x1D)
DARK = (0x1A, 0x1A, 0x1A)
GRAY = (0x58, 0x58, 0x58)
LIGHT = (0xF2, 0xF2, 0xF2)
WHITE = (0xFF, 0xFF, 0xFF)
# ============================================================================

sys.path.insert(0, KIT_DIR)
sys.path.insert(0, WORK)

SRC_DIR = os.path.join(WORK, "src")        # anh nguon slide-NN.png
ASSET_ROOT = os.path.join(WORK, "assets")  # icon/hinh cat roi theo slide
BUILD_DIR = os.path.join(WORK, "build")


def src_png(n: int) -> str:
    return os.path.join(SRC_DIR, f"slide-{n:02d}.png")


def asset_dir(n: int) -> str:
    d = os.path.join(ASSET_ROOT, f"s{n:02d}")
    os.makedirs(d, exist_ok=True)
    return d


def new_blank_deck():
    from pptx import Presentation
    from pptx.util import Inches
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def make_kit(prs, n: int, margin_in: float = 0.0):
    from pptx_kit import SlideKit
    return SlideKit(prs, SRC_SIZE, asset_dir(n), margin_in=margin_in)
