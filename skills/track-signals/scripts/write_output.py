#!/usr/bin/env python3
"""Stage 6 tất định: ghi brief vào vault và cập nhật state của track-signals.

Luật (chép từ bản văn xuôi):
  - Ghi file vào output.path/output.filename (đã tính ở compute_window). File ngày đó
    đã tồn tại thì nối thêm mục "(cập nhật HH:MM)", không ghi đè.
  - state.last_run = giờ chạy; surfaced_ids thêm id mọi signal đã lên brief.
  - open_items: thêm item cao mới (status open, first_seen = hôm nay); item cũ gặp lại
    cập nhật last_seen; item xác nhận xử lý -> resolved; item quá tuổi -> expired.
    resolved/expired giữ đúng một chu kỳ rồi xóa, state phải gọn, không thành log.

  write_output.py --brief /tmp/brief.md --window /tmp/window.json --surfaced /tmp/surfaced.json \
      --open-items /tmp/open_items.json [--resolved ids.json] [--expired ids.json] [--vault <gốc QN OS>] [--now ISO]
In JSON tóm tắt ra stdout.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

def _log_step(run_id: str | None, node: str, status: str, note: str | None = None) -> None:
    """Tự ghi vết nút của chính script này khi được truyền --run, để dấu thời gian là thật."""
    if not run_id:
        return
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "write-document" / "scripts"))
        from skill_run_log import append  # noqa: WPS433
        append({"ts": datetime.now().astimezone().isoformat(timespec="seconds"), "event": "step",
                "run_id": run_id, "node": node, "status": status, "branch": None, "note": note})
    except Exception as exc:  # không để lỗi ghi vết làm hỏng việc chính
        print(f"{Path(__file__).name}: không ghi được vết: {exc}", file=sys.stderr)


DEFAULT_VAULT = Path.home() / "Projects" / "AI Brain" / "QN OS"
FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)


def _load_json(path: str | None, default):
    if not path:
        return default
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_brief(target: Path, draft: str, now: datetime) -> bool:
    """Ghi hoặc nối brief. Trả về True nếu đã nối vào file có sẵn."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        body = FRONTMATTER.sub("", draft, count=1).strip()
        with target.open("a", encoding="utf-8") as fh:
            fh.write(f"\n\n---\n\n## (cập nhật {now.strftime('%H:%M')})\n\n{body}\n")
        return True
    target.write_text(draft if draft.endswith("\n") else draft + "\n", encoding="utf-8")
    return False


def update_state(state: dict, *, now: datetime, brief_rel: str, surfaced: list[str],
                 open_items: list[dict], resolved: list[str], expired: list[str]) -> dict:
    today = now.strftime("%Y-%m-%d")
    now_iso = now.isoformat(timespec="seconds")
    new_state = dict(state)
    new_state["last_run"] = now_iso
    new_state["last_brief"] = brief_rel

    seen = list(state.get("surfaced_ids", []) or [])
    known = set(seen)
    for sid in surfaced:
        if sid and sid not in known:
            seen.append(sid)
            known.add(sid)
    new_state["surfaced_ids"] = seen

    items = [dict(o) for o in (state.get("open_items", []) or [])]
    by_id = {o.get("id"): o for o in items if o.get("id")}
    for inc in open_items:
        sid = inc.get("id")
        if not sid:
            continue
        if sid in by_id:
            cur = by_id[sid]
            cur["last_seen"] = today
            for k in ("title", "tier", "link", "source", "due", "note"):
                if inc.get(k):
                    cur[k] = inc[k]
            if cur.get("status") != "open":
                cur["status"] = "open"
                cur.pop("closed_at", None)
        else:
            row = {"id": sid, "title": inc.get("title"), "first_seen": today, "last_seen": today,
                   "tier": inc.get("tier"), "link": inc.get("link"), "source": inc.get("source"),
                   "status": "open"}
            for k in ("due", "note"):
                if inc.get(k):
                    row[k] = inc[k]
            items.append(row)
            by_id[sid] = row
    for sid, status in [(s, "resolved") for s in resolved] + [(s, "expired") for s in expired]:
        if sid in by_id and by_id[sid].get("status") == "open":
            by_id[sid]["status"] = status
            by_id[sid]["closed_at"] = now_iso

    kept = []
    for o in items:
        if o.get("status") in ("resolved", "expired"):
            closed = o.get("closed_at")
            if closed and closed != now_iso:
                continue  # đã giữ một chu kỳ, xóa
            if not closed:
                o["closed_at"] = now_iso  # bản ghi cũ chưa có mốc, giữ thêm một chu kỳ
        kept.append(o)
    new_state["open_items"] = kept
    return new_state


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--brief", required=True, help="file markdown brief đã soạn (nút summarize)")
    ap.add_argument("--window", required=True, help="JSON của compute_window.py")
    ap.add_argument("--surfaced", required=True, help="JSON: danh sách id signal đã lên brief")
    ap.add_argument("--open-items", required=True, help="JSON: danh sách item cao {id,title,tier,link,source,due?,note?}")
    ap.add_argument("--resolved", help="JSON: danh sách id xác nhận đã xử lý")
    ap.add_argument("--expired", help="JSON: danh sách id quá tuổi theo dõi")
    ap.add_argument("--vault", default=str(DEFAULT_VAULT))
    ap.add_argument("--now", help="ISO 8601, mặc định giờ hiện tại")
    ap.add_argument("--run", help="mã lần chạy; có thì script tự ghi vết nút write-output")
    args = ap.parse_args(argv)
    try:
        draft = Path(args.brief).read_text(encoding="utf-8")
        window = _load_json(args.window, {})
        surfaced = _load_json(args.surfaced, [])
        open_items = _load_json(args.open_items, [])
        resolved = _load_json(args.resolved, [])
        expired = _load_json(args.expired, [])
    except (OSError, json.JSONDecodeError) as exc:
        print(f"write_output: không đọc được đầu vào: {exc}", file=sys.stderr)
        _log_step(args.run, "write-output", "fail", str(exc))
        return 1
    now = datetime.fromisoformat(args.now) if args.now else datetime.now().astimezone()
    out = window.get("output", {})
    if not out.get("path") or not out.get("filename"):
        print("write_output: window.json thiếu output.path/filename", file=sys.stderr)
        return 1
    rel = f"{out['path']}/{out['filename']}"
    target = Path(args.vault) / rel
    appended = write_brief(target, draft, now)

    state_path = Path(os.path.expandvars(os.path.expanduser(window.get("state_file") or "")))
    state = {}
    if state_path and state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    new_state = update_state(state, now=now, brief_rel=rel, surfaced=surfaced, open_items=open_items,
                             resolved=resolved, expired=expired)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(new_state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(state_path)

    print(json.dumps({"brief_path": str(target), "appended": appended,
                      "surfaced_total": len(new_state["surfaced_ids"]),
                      "open_count": sum(1 for o in new_state["open_items"] if o.get("status") == "open"),
                      "resolved": len(resolved), "expired": len(expired)}, ensure_ascii=False))
    _log_step(args.run, "write-output", "ok", f"appended={appended} open={sum(1 for o in new_state['open_items'] if o.get('status') == 'open')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
