#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pptx_kit — bộ đồ nghề tái tạo slide từ ảnh thành PPTX editable.

Dùng bởi skill build-slide-from-image (chế độ python-pptx). Mọi hàm nhận/trả tọa độ theo PIXEL ẢNH GỐC;
SlideKit lo quy đổi sang inch khi dựng slide. Không sửa ảnh gốc in-place.
"""
import os
import subprocess

from PIL import Image, ImageDraw

# ---------------------------------------------------------------- calibrate

def grid_overlay(src_path, out_path, step=50, major=100, scale=2):
    """Phủ lưới tọa độ có nhãn lên ảnh để đọc bằng mắt. Trả về kích thước gốc."""
    im = Image.open(src_path).convert("RGB")
    W, H = im.size
    g = im.resize((W*scale, H*scale))
    d = ImageDraw.Draw(g)
    for x in range(0, W, step):
        is_major = x % major == 0
        d.line([(x*scale, 0), (x*scale, H*scale)],
               fill=(255, 0, 255) if is_major else (0, 120, 255),
               width=2 if is_major else 1)
        if is_major:
            d.text((x*scale+2, 2), str(x), fill=(0, 0, 255))
            d.text((x*scale+2, H*scale-14), str(x), fill=(0, 0, 255))
    for y in range(0, H, step):
        is_major = y % major == 0
        d.line([(0, y*scale), (W*scale, y*scale)],
               fill=(255, 0, 255) if is_major else (0, 120, 255),
               width=2 if is_major else 1)
        if is_major:
            d.text((2, y*scale+2), str(y), fill=(0, 0, 255))
            d.text((W*scale-34, y*scale+2), str(y), fill=(0, 0, 255))
    g.save(out_path)
    return (W, H)


# ---------------------------------------------------------------- extract

def pred_red(rgb):
    """Predicate mặc định: pixel thuộc icon màu đỏ (brand Viettel)."""
    r, g, b = rgb
    return r > 150 and r - g > 60 and r - b > 60


def pred_nonwhite(thr=232):
    """Predicate: pixel không-trắng (cho minh họa nhiều màu trên nền trắng)."""
    return lambda rgb: min(rgb) < thr


def autobox(im, win, pred=pred_red, margin=3):
    """Dò khung bao khít của hình trong cửa sổ win theo predicate.

    Trả về (box, clipped). clipped=True nghĩa là khung chạm mép cửa sổ —
    hình có thể lớn hơn cửa sổ, PHẢI nới cửa sổ và dò lại.
    """
    px = im.load()
    l, t, r, b = win
    minx, miny, maxx, maxy = r, b, l, t
    for y in range(t, b):
        for x in range(l, r):
            if pred(px[x, y][:3]):
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
    if maxx < minx:
        return None, False
    box = (max(minx-margin, 0), max(miny-margin, 0),
           min(maxx+1+margin, im.width), min(maxy+1+margin, im.height))
    clipped = minx <= l or miny <= t or maxx >= r-1 or maxy >= b-1
    return box, clipped


def crop_batch(src_path, wins, asset_dir, pred=pred_red, manual=None):
    """Dò + cắt hàng loạt. wins: {tên: cửa_sổ}; manual: {tên: box_đo_tay}.

    In cảnh báo CLIPPED cho khung chạm mép. Trả về {tên: box}.
    """
    os.makedirs(asset_dir, exist_ok=True)
    im = Image.open(src_path).convert("RGB")
    boxes = {}
    for name, win in wins.items():
        box, clipped = autobox(im, win, pred=pred)
        if box is None:
            print(f"MISS    {name}: khong tim thay pixel khop trong cua so")
            continue
        boxes[name] = box
        im.crop(box).save(os.path.join(asset_dir, f"{name}.png"))
        if clipped:
            print(f"CLIPPED {name}: khung {box} cham mep cua so {win} — noi cua so roi chay lai")
    for name, box in (manual or {}).items():
        boxes[name] = box
        im.crop(box).save(os.path.join(asset_dir, f"{name}.png"))
    return boxes


def make_transparent(png_path, thr=60):
    """Xóa nền của icon nằm trên nền màu: bg = MODE màu của crop (không phải
    trung bình 4 góc — trung bình cho màu pha, xóa hụt). Ghi đè file."""
    im = Image.open(png_path).convert("RGBA")
    px = im.load()
    W, H = im.size
    rgb = im.convert("RGB")
    bg = max(rgb.getcolors(W*H))[1]
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if abs(r-bg[0]) + abs(g-bg[1]) + abs(b-bg[2]) < thr:
                px[x, y] = (r, g, b, 0)
    im.save(png_path)
    return bg


def contact_sheet(asset_dir, names, out_path, cols=7, cell=(150, 120)):
    """Ghép bảng kiểm mắt các crop — LUÔN xem trước khi dựng slide."""
    cw, ch = cell
    rows = (len(names) + cols - 1)//cols
    sheet = Image.new("RGB", (cols*cw, rows*ch), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    for i, n in enumerate(names):
        cx, cy = (i % cols)*cw, (i//cols)*ch
        d.rectangle([cx, cy, cx+cw-1, cy+ch-1], outline=(170, 170, 170))
        c = Image.open(os.path.join(asset_dir, f"{n}.png"))
        c.thumbnail((cw-10, ch-26))
        sheet.paste(c, (cx+5, cy+22), c if c.mode == "RGBA" else None)
        d.text((cx+4, cy+4), n, fill=(200, 0, 0))
    sheet.save(out_path)


def mode_color(src_path, box, pred=None):
    """Màu phổ biến nhất của một VÙNG (tuple RGB). CẤM lấy màu 1 pixel —
    một pixel dễ trúng chữ/icon/anti-alias. pred lọc bớt (vd chỉ nhận đỏ)."""
    im = Image.open(src_path).convert("RGB")
    region = im.crop(box)
    colors = region.getcolors(region.width*region.height)
    if pred:
        colors = [c for c in colors if pred(c[1])] or colors
    return max(colors)[1]


# ---------------------------------------------------------------- build

class SlideKit:
    """Dựng một slide theo hệ tọa độ pixel của ảnh gốc.

    Fit theo chiều cao slide (trừ margin), canh giữa ngang. Tự thêm nền
    trắng phủ kín để che đồ họa trang trí của template deck.
    """

    def __init__(self, prs, src_size, asset_dir, margin_in=0.30):
        from pptx.util import Inches
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.dml.color import RGBColor
        self.prs = prs
        self.asset_dir = asset_dir
        sw_in = prs.slide_width/914400.0
        sh_in = prs.slide_height/914400.0
        W, H = src_size
        self.scale = (sh_in - margin_in)/H
        self.xoff = (sw_in - W*self.scale)/2.0
        self.yoff = margin_in/2.0
        layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[-1]
        self.slide = prs.slides.add_slide(layout)
        for ph in list(self.slide.placeholders):
            ph._element.getparent().remove(ph._element)
        bg = self.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                                         prs.slide_width, prs.slide_height)
        bg.fill.solid(); bg.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        bg.line.fill.background(); bg.shadow.inherit = False

    def ix(self, px):
        from pptx.util import Inches
        return Inches(self.xoff + px*self.scale)

    def iy(self, py):
        from pptx.util import Inches
        return Inches(self.yoff + py*self.scale)

    def isz(self, px):
        from pptx.util import Inches
        return Inches(px*self.scale)

    def rect(self, l, t, r, b, fill=None, line=None, lw=1.0, radius=0.12):
        from pptx.util import Pt
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.dml.color import RGBColor
        s = self.slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                        self.ix(l), self.iy(t),
                                        self.isz(r-l), self.isz(b-t))
        if fill is None: s.fill.background()
        else: s.fill.solid(); s.fill.fore_color.rgb = RGBColor(*fill)
        if line is None: s.line.fill.background()
        else: s.line.color.rgb = RGBColor(*line); s.line.width = Pt(lw)
        s.shadow.inherit = False
        try: s.adjustments[0] = radius
        except Exception: pass
        return s

    def pill(self, l, t, r, b, fill, line=None, lw=1.0):
        return self.rect(l, t, r, b, fill=fill, line=line, lw=lw, radius=0.5)

    def text(self, l, t, w, h, lines, size=10, color=(0x1A, 0x1A, 0x1A),
             bold=False, align="left", anchor="top", ls=1.0, font="Arial"):
        from pptx.util import Pt
        from pptx.dml.color import RGBColor
        from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
        tb = self.slide.shapes.add_textbox(self.ix(l), self.iy(t),
                                           self.isz(w), self.isz(h))
        tf = tb.text_frame
        tf.word_wrap = True
        # auto_size NONE: khong cho box tu phinh cao — nguon overlap ao
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.vertical_anchor = {"top": MSO_ANCHOR.TOP,
                              "mid": MSO_ANCHOR.MIDDLE}[anchor]
        for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, m, 0)
        al = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER}[align]
        for i, line in enumerate(lines if isinstance(lines, list) else [lines]):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = al; p.line_spacing = ls
            runs = line if isinstance(line, list) else [(line, color, bold, size)]
            for rr in runs:
                txt, c, bo, sz = (list(rr) + [color, bold, size])[:4] \
                    if isinstance(rr, tuple) else (rr, color, bold, size)
                run = p.add_run(); run.text = txt
                run.font.name = font; run.font.size = Pt(sz)
                run.font.bold = bo; run.font.color.rgb = RGBColor(*c)
        return tb

    def pic(self, name, box):
        """Đặt ảnh ĐÚNG tọa độ khung dò được — không tự tính tâm lại."""
        l, t, r, b = box
        return self.slide.shapes.add_picture(
            os.path.join(self.asset_dir, f"{name}.png"),
            self.ix(l), self.iy(t), self.isz(r-l), self.isz(b-t))

    def pics(self, boxes):
        for name, box in boxes.items():
            self.pic(name, box)


# ---------------------------------------------------------------- verify

def drop_last_slide(prs):
    """Gỡ slide cuối đúng cách (drop_rel) — cho rebuild idempotent."""
    xs = prs.slides._sldIdLst
    sld_id = list(xs)[-1]
    prs.part.drop_rel(sld_id.rId)
    xs.remove(sld_id)


def quicklook(pptx_path, out_dir, size=2200, move_last_first=True):
    """Render slide MỚI NHẤT của deck ra PNG bằng QuickLook (macOS).

    QuickLook chỉ chụp slide đầu, nên tạo bản preview đưa slide cuối lên
    đầu — GIỮ NGUYÊN template deck (preview bằng template trắng sẽ che mất
    lỗi đồ họa nền của template thật). Trả về đường dẫn PNG.
    """
    from pptx import Presentation
    prev_path = os.path.join(out_dir, "_preview.pptx")
    prs = Presentation(pptx_path)
    if move_last_first:
        xs = prs.slides._sldIdLst
        items = list(xs)
        xs.remove(items[-1]); xs.insert(0, items[-1])
    if os.path.exists(prev_path):
        os.remove(prev_path)
    prs.save(prev_path)
    png = prev_path + ".png"
    if os.path.exists(png):
        os.remove(png)
    subprocess.run(["qlmanage", "-t", "-s", str(size), "-o", out_dir, prev_path],
                   capture_output=True)
    return png if os.path.exists(png) else None


def text_overlaps(pptx_path, slide_index):
    """Liệt kê cặp text-frame giao nhau trên một slide (QA chồng chữ).

    Trả về list câu mô tả; rỗng = sạch. Giao dưới ~0.05 inch coi như
    chạm bounding-box vô hình, vẫn báo để tự quyết.
    """
    from pptx import Presentation
    from pptx.util import Emu
    prs = Presentation(pptx_path)
    slide = list(prs.slides)[slide_index]
    frames = []
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() and sh.shape_type == 17:
            l = Emu(sh.left).inches; t = Emu(sh.top).inches
            frames.append((l, t, l + Emu(sh.width).inches,
                           t + Emu(sh.height).inches, sh.text_frame.text[:40]))
    out = []
    for i in range(len(frames)):
        for j in range(i+1, len(frames)):
            a, b = frames[i], frames[j]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 0 and oy > 0:
                out.append(f"[{a[4]}] <-> [{b[4]}] overlap {ox:.3f}x{oy:.3f} in")
    return out


def lockfile_of(pptx_path):
    """File khóa ~$ của PowerPoint — tồn tại nghĩa là file ĐANG MỞ: ghi đè
    sẽ mất khi user bấm lưu bản đang mở. Trả về đường dẫn nếu có."""
    d, base = os.path.split(pptx_path)
    lock = os.path.join(d, "~$" + base)
    return lock if os.path.exists(lock) else None
