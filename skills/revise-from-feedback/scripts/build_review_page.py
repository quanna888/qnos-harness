#!/usr/bin/env python3
"""Dựng trang duyệt bộ slide: mỗi slide một ảnh, lời nói ngay bên dưới, để người duyệt comment.

  build_review_page.py build --speech <bản nội dung.md> --images <thư mục ảnh> --out <thư mục trang> [--title <tên>]
      Đọc các khối "**Slide N: tiêu đề**" trong bản nội dung, ghép với ảnh có số N ở cuối tên
      (s-01.jpg, slide-01.png…), chép ảnh vào <out>/img và ghi <out>/index.html.
      Thiếu ảnh của một slide, hoặc có ảnh không ứng slide nào, thì dừng với mã thoát 1.
  build_review_page.py record --out <thư mục trang> --slug <slug> --version <phiên bản>
      Ghi slug và phiên bản vừa phát hành vào <out>/review.json.
  build_review_page.py live --out <thư mục trang> --version <phiên bản đang chạy>
      Mã thoát 3 khi phiên bản đang chạy khác phiên bản đã ghi: có người khác đã sửa trang.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

SLIDE_HEAD = re.compile(r"^\*\*Slide (\d+): (.+?)\*\*\s*$", re.M)
IMAGE_NUMBER = re.compile(r"(\d+)\.(?:jpg|jpeg|png)$", re.I)
STATE_FILE = "review.json"
CHANGED_ELSEWHERE = 3


def parse_speech(text: str) -> list[dict]:
    parts = SLIDE_HEAD.split(text)
    slides = []
    for k in range(1, len(parts), 3):
        body = re.split(r"^#{1,6} ", parts[k + 2], flags=re.M)[0].strip()
        paras = [p.strip() for p in body.split("\n\n") if p.strip()]
        slides.append({"n": int(parts[k]), "title": parts[k + 1].strip(), "paras": paras})
    return slides


def find_images(folder: Path) -> dict[int, Path]:
    found = {}
    for p in sorted(folder.iterdir()):
        m = IMAGE_NUMBER.search(p.name)
        if p.is_file() and m:
            found[int(m.group(1))] = p
    return found


def inline(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def render(title: str, slides: list[dict], names: dict[int, str]) -> str:
    nav = "".join(f'<a href="#s{s["n"]}">{s["n"]}</a>' for s in slides)
    blocks = "".join(
        f'<section id="s{s["n"]}"><h2><span>Slide {s["n"]}</span>{html.escape(s["title"])}</h2>'
        f'<img src="img/{names[s["n"]]}" alt="Slide {s["n"]}: {html.escape(s["title"])}" loading="lazy">'
        f'<div class="say"><h3>Lời nói</h3>{"".join(f"<p>{inline(p)}</p>" for p in s["paras"])}</div></section>'
        for s in slides)
    return f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0e1116);--ink:light-dark(#1a1a1a,#ececec);--mut:light-dark(#6b6b6b,#a0a4ab);--line:light-dark(#e6e6e6,#262b33);--accent:#e6261f}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Arial,sans-serif}}
header,nav,main{{padding:12px 16px}}header div,nav div,main{{max-width:1240px;margin:0 auto}}
h1{{font-size:clamp(26px,4vw,40px);margin:0 0 6px}}nav{{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line)}}
nav div{{display:flex;flex-wrap:wrap;gap:6px}}nav a{{min-width:44px;height:44px;display:inline-grid;place-items:center;color:var(--ink);text-decoration:none;font-weight:600;border-radius:8px}}
nav a:hover,nav a:focus-visible{{background:var(--accent);color:#fff}}section{{padding:28px 0;border-bottom:1px solid var(--line)}}
h2 span{{display:block;color:var(--accent);font-size:16px}}img{{width:100%;height:auto;border:1px solid var(--line);border-radius:6px}}
.say{{max-width:75ch;margin-top:16px}}.say h3{{font-size:16px;color:var(--mut);margin:0 0 6px}}html{{scroll-padding-top:72px}}
</style></head><body>
<header><div><h1>{html.escape(title)}</h1><p>Mỗi slide gồm ảnh và lời nói đi kèm. Bôi chọn chữ ở tên slide hoặc lời nói để comment góp ý.</p></div></header>
<nav aria-label="Chuyển nhanh tới slide"><div>{nav}</div></nav><main>{blocks}</main></body></html>
"""


def build(speech: Path, images: Path, out: Path, title: str) -> int:
    slides = parse_speech(speech.read_text(encoding="utf-8"))
    if not slides:
        print(f"Không tìm thấy khối '**Slide N: tiêu đề**' nào trong {speech}", file=sys.stderr)
        return 1
    found = find_images(images)
    numbers = {s["n"] for s in slides}
    missing, extra = sorted(numbers - found.keys()), sorted(found.keys() - numbers)
    if missing or extra:
        print(f"Ảnh không khớp slide. Thiếu ảnh: {missing}. Ảnh thừa: {extra}", file=sys.stderr)
        return 1
    img_dir = out / "img"
    if img_dir.exists():
        shutil.rmtree(img_dir)
    img_dir.mkdir(parents=True)
    names = {}
    for n in numbers:
        names[n] = f"s-{n:02d}{found[n].suffix.lower()}"
        shutil.copyfile(found[n], img_dir / names[n])
    (out / "index.html").write_text(render(title, slides, names), encoding="utf-8")
    print(f"đã ghi {out / 'index.html'}, {len(slides)} slide")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--speech", type=Path, required=True)
    b.add_argument("--images", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--title", default="Duyệt bộ slide")
    r = sub.add_parser("record")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--slug", required=True)
    r.add_argument("--version", required=True)
    lv = sub.add_parser("live")
    lv.add_argument("--out", type=Path, required=True)
    lv.add_argument("--version", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        return build(a.speech, a.images, a.out, a.title)
    state = a.out / STATE_FILE
    if a.cmd == "record":
        state.write_text(json.dumps({"slug": a.slug, "version": a.version}), encoding="utf-8")
        return 0
    if not state.exists():
        print(f"Chưa có {state}: trang chưa phát hành lần nào", file=sys.stderr)
        return 1
    recorded = json.loads(state.read_text(encoding="utf-8"))["version"]
    if recorded != a.version:
        print(f"Trang đã đổi ngoài phiên này: đã ghi {recorded}, đang chạy {a.version}", file=sys.stderr)
        return CHANGED_ELSEWHERE
    return 0


if __name__ == "__main__":
    sys.exit(main())
