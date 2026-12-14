#!/usr/bin/env python3
"""Nạp gói khuôn của một loại văn bản từ references/report-types.json.

Gói khuôn là bộ file riêng của một loại văn bản: khuôn, khối bắt buộc, script
tính và soát, đường xuất. Nút load-type-package chạy ở chặng 1, để loại chưa có
gói bị chặn trước khi tốn công nghiên cứu.

Chạy: load_type_package.py <loại> [--run <run_id>]
Mã thoát: 0 = nạp được (in JSON gói khuôn); 2 = loại chưa đăng ký; 3 = gói trỏ file không tồn tại.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]


class UnknownType(Exception):
    """Loại văn bản chưa có trong bảng đăng ký."""


def registry(skill_dir: Path = SKILL_DIR) -> dict:
    return json.loads((skill_dir / "references" / "report-types.json").read_text(encoding="utf-8"))


def _resolve(skill_dir: Path, rel: str | None) -> str | None:
    return str((skill_dir / rel).resolve()) if rel else None


def _blocks(skill_dir: Path, spec: dict) -> list[dict]:
    """Khối bắt buộc khai tại chỗ, hoặc mượn từ file đăng ký của skill khác qua blocks_from."""
    if "blocks" in spec:
        return spec["blocks"]
    ref = spec.get("blocks_from")
    if not ref:
        return []
    path, _, key = ref.partition("#")
    data = json.loads((skill_dir / path).read_text(encoding="utf-8"))
    return data["types"][key]["blocks"]


def load(type_key: str, skill_dir: Path = SKILL_DIR) -> dict:
    reg = registry(skill_dir)
    types = reg["types"]
    if type_key not in types:
        raise UnknownType(
            f"Loại '{type_key}' chưa có gói khuôn. Các loại đã đăng ký: {sorted(types)}. "
            "Mở gói mới cần ba bản thật cùng loại.")
    spec = types[type_key]
    scripts = {name: _resolve(skill_dir, rel) for name, rel in spec.get("scripts", {}).items()}
    files = {name: _resolve(skill_dir, spec.get(name)) for name in ("reference", "template")}
    blocks_src = spec.get("blocks_from", "").partition("#")[0]
    to_check = [p for p in list(scripts.values()) + list(files.values()) if p]
    if blocks_src:
        to_check.append(_resolve(skill_dir, blocks_src))
    missing_files = [p for p in to_check if not Path(p).exists()]
    return {
        "key": type_key,
        "label": spec["label"],
        "status": spec["status"],
        "missing_parts": spec.get("missing_parts", []),
        "five_questions": spec["five_questions"],
        "reference": files["reference"],
        "template": files["template"],
        "vault_template": spec.get("vault_template"),
        "blocks": [] if missing_files else _blocks(skill_dir, spec),
        "scripts": scripts,
        "export_format": spec.get("export_format"),
        "review_mapping_before_draft": spec.get("review_mapping_before_draft", False),
        "learned_root": reg.get("learned_root"),
        "missing_files": missing_files,
    }


def _log_choice(run_id: str | None, type_key: str, status: str) -> None:
    """Ghi loại văn bản đã chọn vào sổ chạy skill, để máy dò chuỗi toàn trình biết
    lượt có lỗi đã dùng gói khuôn nào (mắt xích "khuôn sản phẩm")."""
    if not run_id:
        return
    import skill_run_log
    skill_run_log.append({"ts": skill_run_log._now(), "event": "step", "run_id": run_id,
                          "node": "load-type-package", "status": status,
                          "branch": type_key, "note": None})


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("type_key")
    p.add_argument("--run")
    args = p.parse_args(argv)
    try:
        pkg = load(args.type_key)
    except UnknownType as exc:
        _log_choice(args.run, args.type_key, "fail")
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    _log_choice(args.run, args.type_key, "ok" if not pkg["missing_files"] else "fail")
    print(json.dumps(pkg, ensure_ascii=False, indent=2))
    if pkg["missing_files"]:
        print(f"DỪNG: gói khuôn trỏ file không tồn tại: {pkg['missing_files']}", file=sys.stderr)
        return 3
    if pkg["status"] != "ready":
        print(f"CẢNH BÁO: gói khuôn chưa đủ, còn thiếu: {pkg['missing_parts']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
