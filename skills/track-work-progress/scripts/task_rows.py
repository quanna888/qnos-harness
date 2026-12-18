"""Hàm dùng chung cho các script của track-work-progress: cấu hình, nạp module pipeline, đọc dòng việc, link GSheet.

Dòng việc đọc THEO TÊN CỘT bằng contract_validator.read_sheet của pipeline (cùng cách đọc của bộ kiểm hợp đồng),
nên bước 1 và bước 2, 3 nhìn cùng một bộ dòng. Mỗi dòng có khóa tham chiếu `<sheet>:<số dòng>` (sheet = nvtt | dept).
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REQUIRED_KEYS = {"thang", "don_vi", "ten_sp", "cong_viec", "deadline", "phase", "tien_do", "trang_thai",
                 "ket_qua", "ke_hoach_tt", "kho_khan"}
DEFAULT_CONFIG = HERE.parent / "config.yaml"


def expand(p: str) -> str:
    return os.path.expandvars(os.path.expanduser(p))


def load_config(path: str | Path = DEFAULT_CONFIG) -> dict:
    import yaml  # nạp muộn: hàm thuần của skill test được trên Python không có PyYAML

    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def import_pipeline(cfg: dict):
    """→ (contract_validator, sheet_columns). Thêm thư mục script pipeline vào sys.path."""
    sys.path.insert(0, expand(cfg["pipeline_scripts"]))
    import contract_validator as cv  # noqa: WPS433
    import sheet_columns as sc  # noqa: WPS433
    return cv, sc


def read_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: str | Path, obj) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def log_step(run_id: str | None, node: str, status: str, note: str | None = None) -> None:
    """Tự ghi vết nút của script khi được truyền --run; lỗi ghi vết không làm hỏng việc chính."""
    if not run_id:
        return
    try:
        sys.path.insert(0, str(HERE.parent.parent / "write-document" / "scripts"))
        from skill_run_log import append  # noqa: WPS433
        append({"ts": datetime.now().astimezone().isoformat(timespec="seconds"), "event": "step",
                "run_id": run_id, "node": node, "status": status, "branch": None, "note": note})
    except Exception as exc:  # noqa: BLE001
        print(f"không ghi được vết: {exc}", file=sys.stderr)


def month_of(cv, row: dict) -> str:
    return cv.norm(row.get("thang"))[:7]


def load_rows(cv, sc, xlsx: str | Path) -> dict[str, list[dict]]:
    """{nvtt|dept: [dòng]} đọc theo tên cột; mỗi dòng thêm _ref = '<sheet>:<số dòng>'."""
    from openpyxl import load_workbook

    wb = load_workbook(Path(xlsx), data_only=True)
    out: dict[str, list[dict]] = {}
    for kind in ("nvtt", "dept"):
        name = sc.find_sheet(wb, kind)
        rows, _colmap, missing = cv.read_sheet(wb, name)
        lost = sorted(set(missing) & REQUIRED_KEYS)
        if lost:  # bộ đọc của contract_validator không thấy cột mà các bước cần: dừng, không chấm trên cột rỗng
            raise RuntimeError(f"[{name}] contract_validator.read_sheet không tìm thấy cột: {', '.join(lost)}")
        seen: dict = {}
        for r in rows:
            r["_ref"] = f"{kind}:{r['_row']}"
            base = f"{kind}|{cv.norm(r.get('thang'))[:7]}|{cv.norm(r.get('don_vi'))}|{cv.frame_key(r)}"
            seen[base] = seen.get(base, 0) + 1
            r["_dup"] = seen[base]  # dòng nhập trùng trong cùng kỳ: ghép với kỳ trước theo thứ tự xuất hiện
        out[kind] = rows
    return out


_SID_CACHE: dict[str, str] = {}


def spreadsheet_id(cfg: dict) -> str:
    """Mã GSheet nguồn. Repo công khai nên config không ghi mã: tra qua ontology_binding của pipeline,
    đọc khối MonthlyReportSource trong `06 Ontology/bindings.md` của vault. Config ghi sẵn mã thì dùng mã đó."""
    g = cfg["gsheet"]
    if g.get("spreadsheet_id"):
        return g["spreadsheet_id"]
    scripts = expand(cfg["pipeline_scripts"])
    key = f"{scripts}|{g.get('source', 'C')}"
    if key not in _SID_CACHE:
        if scripts not in sys.path:
            sys.path.insert(0, scripts)
        import ontology_binding as ob  # noqa: WPS433
        _SID_CACHE[key] = ob.resolve_sources(Path(scripts))[g.get("source", "C")]["sid"]
    return _SID_CACHE[key]


def row_link(cfg: dict, ref: str) -> str:
    kind, row = ref.split(":")
    g = cfg["gsheet"]
    return f"https://docs.google.com/spreadsheets/d/{spreadsheet_id(cfg)}/edit#gid={g['gids'][kind]}&range=A{row}"


def describe_row(cv, cfg: dict, r: dict) -> dict:
    """Nhãn người-đọc của một dòng việc, kèm link GSheet để bản tổng lược trỏ thẳng về dòng."""
    return {"ref": r["_ref"], "link": row_link(cfg, r["_ref"]), "don_vi": str(r.get("don_vi") or "").strip(),
            "ten_sp": " ".join(str(r.get("ten_sp") or "").split())[:80],
            "viec": " ".join(str(r.get("cong_viec") or "").split())[:120],
            "trang_thai": cv.strip_emoji(str(r.get("trang_thai") or "")).strip(),
            "phase": str(r.get("phase") or "").split("\n")[0].strip(),
            "tien_do": cv.parse_progress(r.get("tien_do"))}


def norm_text(v) -> str:
    import unicodedata

    return " ".join(unicodedata.normalize("NFC", str(v or "")).split()).lower()


def flat(text, limit: int = 300) -> str:
    return " ".join(str(text or "").split())[:limit]


def _clean(cv, v) -> str:
    return "" if cv.is_empty(v) or cv.is_na(v) else flat(v, 600)


def view(cv, cfg: dict, r: dict) -> dict:
    """Dòng việc đã chuẩn hóa thành dict thuần: logic các bước chỉ đọc dict này, không gọi lại pipeline."""
    kind, dl = cv.parse_deadline(r.get("deadline"))
    status = cv.norm_status(r.get("trang_thai"))
    return {**describe_row(cv, cfg, r),
            "month": month_of(cv, r), "key": f"{r['_ref'].split(':')[0]}|{cv.norm(r.get('don_vi'))}|{cv.frame_key(r)}#{r.get('_dup', 1)}",
            "done": "done" in status, "on_track": "on track" in status,
            "risk": "at risk" in status or "blocked" in status,
            "deadline": dl.isoformat() if kind == "date" else None,
            "phase_key": cv.norm(r.get("phase")),
            "plan": _clean(cv, r.get("ke_hoach_tt")), "result": _clean(cv, r.get("ket_qua")),
            "kho_khan": "" if cv.is_empty(r.get("kho_khan")) or cv.is_na(r.get("kho_khan")) else str(r.get("kho_khan")),
            "giai_phap": _clean(cv, r.get("giai_phap")), "de_xuat": _clean(cv, r.get("de_xuat_bgd"))}


def load_views(cfg: dict, xlsx: str | Path) -> dict[str, list[dict]]:
    cv, sc = import_pipeline(cfg)
    return {k: [view(cv, cfg, r) for r in rows] for k, rows in load_rows(cv, sc, xlsx).items()}


def of_month(rows: list[dict], month: str) -> list[dict]:
    return [r for r in rows if r["month"] == month]
