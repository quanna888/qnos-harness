#!/usr/bin/env python3
"""Dựng định dạng gửi đi từ bản nội dung đã duyệt (chặng 5 của write-document).

Một bản nội dung, nhiều định dạng: không ai viết nội dung riêng cho từng định dạng.
Loại văn bản có script xuất riêng trong gói khuôn thì dùng script đó; loại khai
export_format là docx mà chưa có script riêng thì dùng pandoc.

Chạy: export_format.py --type <loại> --draft <bản nội dung> --out <file đích> [--run <run_id>]
Mã thoát: 0 = đã dựng; 2 = loại chưa đăng ký hoặc chưa có đường xuất; 3 = thiếu bản nội dung,
thiếu script xuất hoặc thiếu pandoc; 5 = lệnh xuất chạy lỗi.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import load_type_package  # noqa: E402


class ExportError(Exception):
    """Không dựng được lệnh xuất; code là mã thoát đề nghị."""

    def __init__(self, message: str, code: int = 3):
        super().__init__(message)
        self.code = code


def command(pkg: dict, draft: Path, out: Path) -> list[str]:
    draft = Path(draft).resolve()
    out = Path(out).resolve()
    if not draft.is_file():
        raise ExportError(f"Không thấy bản nội dung: {draft}")
    script = pkg.get("scripts", {}).get("export")
    if script:
        if not Path(script).is_file():
            raise ExportError(f"Gói khuôn trỏ script xuất không tồn tại: {script}")
        return [sys.executable, script, str(draft), str(out), *pkg.get("export_args", [])]
    if pkg.get("export_format") == "docx":
        pandoc = shutil.which("pandoc")
        if pandoc:
            return [pandoc, str(draft), "-o", str(out)]
        raise ExportError("Loại này xuất DOCX bằng pandoc nhưng máy chưa có pandoc trong PATH.")
    raise ExportError(
        f"Loại '{pkg.get('key')}' chưa khai đường xuất (export_format hoặc scripts.export) "
        "trong references/report-types.json.", code=2)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--type", dest="type_key", required=True)
    p.add_argument("--draft", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--run")
    args = p.parse_args(argv)
    try:
        cmd = command(load_type_package.load(args.type_key), Path(args.draft), Path(args.out))
    except load_type_package.UnknownType as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    except ExportError as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return exc.code
    Path(args.out).resolve().parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(cmd, check=False)
    if done.returncode != 0:
        print(f"LỖI: lệnh xuất thoát mã {done.returncode}", file=sys.stderr)
        return 5
    print(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
