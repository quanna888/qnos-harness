#!/usr/bin/env python3
"""Quản thư mục hồ sơ của một văn bản trong pipeline write-document.

Thư mục hồ sơ chứa mọi file của một văn bản qua sáu chặng và là nguồn sự thật
cho đồ thị ngữ cảnh. Ba lệnh:
  start  --root <thư mục cha> --title <tên> --type <loại> --reader <người đọc> --run <run_id>
         -> tạo thư mục, document.json, goal.md, evidence.json; in đường thư mục;
            ghi đường thư mục vào file vết của lần chạy
  freeze --dossier <thư mục hồ sơ> --draft <bản nội dung>
         -> chép thành agent-draft.md và khóa chỉ đọc
  set    --dossier <thư mục hồ sơ> key=value ...
         -> ghi các trường đã khai vào document.json
Tên văn bản là tên thư mục, nên không được chứa dấu gạch chéo; viết "Quý 3 năm 2026"
thay cho "Q3/2026".
"""
from __future__ import annotations

import argparse
import json
import shutil
import stat
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill_run_log  # noqa: E402

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
SETTABLE = ("storyline_key", "frameworks", "period", "sent_at", "outcome", "edited_sentence_ratio")
FROZEN_NAME = "agent-draft.md"


class DossierError(Exception):
    """Lỗi thao tác trên thư mục hồ sơ; thông điệp đọc được cho người."""


def _read(dossier: Path) -> dict:
    path = dossier / "document.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise DossierError(f"Không đọc được document.json trong {dossier}: {exc.strerror}") from exc
    except ValueError as exc:
        raise DossierError(f"document.json trong {dossier} không phải JSON hợp lệ: {exc}") from exc


def _write(dossier: Path, doc: dict) -> None:
    (dossier / "document.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _check_title(title: str) -> str:
    clean = (title or "").strip()
    if not clean or clean.startswith(".") or "/" in clean or "\\" in clean or ".." in clean:
        raise DossierError(
            f"Tên văn bản '{title}' không dùng làm tên thư mục được: không để trống, "
            "không chứa dấu gạch chéo hay '..', không bắt đầu bằng dấu chấm.")
    return clean


def start(root: Path, title: str, type_key: str, reader: str, run_id: str,
          period: str | None = None) -> Path:
    dossier = Path(root) / _check_title(title)
    if (dossier / "document.json").exists():
        raise DossierError(f"Hồ sơ đã tồn tại, không ghi đè: {dossier}")
    dossier.mkdir(parents=True, exist_ok=True)
    doc = json.loads((TEMPLATES / "document.json").read_text(encoding="utf-8"))
    doc.update({"title": title.strip(), "type": type_key, "reader": reader, "period": period,
                "run_id": run_id, "created_at": datetime.now().astimezone().isoformat(timespec="seconds")})
    _write(dossier, doc)
    for name in ("goal.md", "evidence.json"):
        if not (dossier / name).exists():
            shutil.copyfile(TEMPLATES / name, dossier / name)
    return dossier


def freeze(dossier: Path, draft: Path) -> Path:
    dossier = Path(dossier)
    if not dossier.is_dir():
        raise DossierError(f"Không thấy thư mục hồ sơ: {dossier}")
    target = dossier / FROZEN_NAME
    if target.exists():
        raise DossierError(f"Bản agent viết đã khóa, không ghi đè: {target}")
    if not Path(draft).is_file():
        raise DossierError(f"Không thấy bản nội dung: {draft}")
    shutil.copyfile(draft, target)
    target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return target


def parse_pairs(pairs: list[str]) -> dict:
    """Đọc các cặp key=value của dòng lệnh và ép kiểu theo khuôn document.json."""
    fields: dict = {}
    for pair in pairs:
        key, sep, raw = pair.partition("=")
        if not sep:
            raise DossierError(f"'{pair}' thiếu dấu =; viết dạng key=value")
        if key == "frameworks":
            fields[key] = [item.strip() for item in raw.split(",") if item.strip()]
        elif key == "edited_sentence_ratio":
            try:
                ratio = float(raw.replace(",", "."))
            except ValueError as exc:
                raise DossierError(f"edited_sentence_ratio phải là số từ 0 đến 1, đang là '{raw}'") from exc
            if not 0 <= ratio <= 1:
                raise DossierError(f"edited_sentence_ratio phải nằm từ 0 đến 1, đang là {ratio}")
            fields[key] = ratio
        else:
            fields[key] = raw
    return fields


def set_fields(dossier: Path, fields: dict) -> dict:
    unknown = [k for k in fields if k not in SETTABLE]
    if unknown:
        raise DossierError(f"Trường không được khai: {unknown}; trường hợp lệ: {list(SETTABLE)}")
    doc = _read(Path(dossier))
    doc.update(fields)
    _write(Path(dossier), doc)
    return doc


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    for flag in ("--root", "--title", "--type", "--reader", "--run"):
        s.add_argument(flag, required=True)
    s.add_argument("--period")
    f = sub.add_parser("freeze")
    f.add_argument("--dossier", required=True)
    f.add_argument("--draft", required=True)
    t = sub.add_parser("set")
    t.add_argument("--dossier", required=True)
    t.add_argument("pairs", nargs="+", help="key=value")
    args = p.parse_args(argv)
    try:
        if args.cmd == "start":
            dossier = start(Path(args.root), args.title, args.type, args.reader, args.run, args.period)
            skill_run_log.append({"ts": datetime.now().astimezone().isoformat(timespec="seconds"),
                                  "event": "step", "run_id": args.run, "node": "load-type-package",
                                  "status": "ok", "branch": None, "note": f"dossier={dossier}"})
            print(dossier)
        elif args.cmd == "freeze":
            print(freeze(Path(args.dossier), Path(args.draft)))
        else:
            print(json.dumps(set_fields(Path(args.dossier), parse_pairs(args.pairs)), ensure_ascii=False))
    except DossierError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
