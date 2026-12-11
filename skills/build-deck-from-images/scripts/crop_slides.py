# -*- coding: utf-8 -*-
"""Crop vung slide tu anh chup full khung nguoi xem Canva.

Cach chay:
    python3 crop_slides.py <in_dir> <out_dir> <x1> <y1> <x2> <y2>

Box do MOT LAN tren anh dau tien (grid_overlay cua pptx_kit) — vi tri slide
co dinh giua cac trang cua cung mot design. Vi du da chay tot: design 16:9
chup 3840x2160 → box (386, 146, 3454, 1872) ra anh sach 3068x1726.
"""
import os
import sys

from PIL import Image


def main() -> None:
    if len(sys.argv) != 7:
        print(__doc__)
        sys.exit(1)
    in_dir, out_dir = sys.argv[1], sys.argv[2]
    box = tuple(int(v) for v in sys.argv[3:7])
    os.makedirs(out_dir, exist_ok=True)
    names = sorted(n for n in os.listdir(in_dir) if n.lower().endswith(".png"))
    if not names:
        print(f"FATAL: khong co PNG nao trong {in_dir}")
        sys.exit(1)
    for name in names:
        im = Image.open(os.path.join(in_dir, name))
        if not (0 <= box[0] < box[2] <= im.width and 0 <= box[1] < box[3] <= im.height):
            print(f"FATAL: box {box} vuot khoi anh {im.size} ({name})")
            sys.exit(1)
        im.crop(box).save(os.path.join(out_dir, name))
    w, h = box[2] - box[0], box[3] - box[1]
    print(f"cropped {len(names)} anh → {out_dir} (moi anh {w}x{h})")


if __name__ == "__main__":
    main()
