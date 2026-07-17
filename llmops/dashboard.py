"""Dashboard local — đọc traces/luot-viec.jsonl, sinh dashboard/index.html.

Một file HTML tự chứa (không mạng, không thư viện ngoài) — mở bằng
`make dashboard`. Chạy: python3 -m llmops.dashboard
"""

from __future__ import annotations

import datetime
import html
import json

from llmops.config import DASHBOARD_DIR, DASHBOARD_FILE, TRACE_FILE

CSS = """
:root { --bg:#faf9f5; --fg:#1a1a17; --mut:#6b6a63; --line:#dedcd2; --card:#ffffff;
  --ok:#0f6e56; --okbg:#e1f5ee; --bad:#a32d2d; --badbg:#fcebeb; --warn:#854f0b; --warnbg:#faeeda; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#1f1e1b; --fg:#eceae3; --mut:#a3a198; --line:#3a3934; --card:#2a2926;
    --ok:#5dcaa5; --okbg:#123a2e; --bad:#f09595; --badbg:#3f1717; --warn:#fac775; --warnbg:#3d2c0d; }
}
* { box-sizing:border-box; margin:0; }
body { background:var(--bg); color:var(--fg); font:14px/1.6 -apple-system,'Segoe UI',sans-serif; padding:28px; max-width:1100px; margin:0 auto; }
h1 { font-size:19px; font-weight:600; }
h2 { font-size:15px; font-weight:600; margin:26px 0 10px; }
.sub { color:var(--mut); font-size:12.5px; margin-top:2px; }
.tiles { display:flex; gap:10px; flex-wrap:wrap; margin-top:18px; }
.tile { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:10px 16px; min-width:130px; }
.tile b { font-size:20px; display:block; }
.tile span { color:var(--mut); font-size:12px; }
.bar { display:flex; height:22px; border-radius:6px; overflow:hidden; margin-top:16px; font-size:11.5px; color:#fff; }
.bar div { display:flex; align-items:center; padding:0 8px; white-space:nowrap; }
table { width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line); border-radius:10px; overflow:hidden; }
th,td { text-align:left; padding:7px 10px; border-top:1px solid var(--line); font-size:12.5px; vertical-align:top; }
th { background:transparent; color:var(--mut); font-weight:600; border-top:none; font-size:11.5px; }
.badge { display:inline-block; font-size:11px; padding:1px 8px; border-radius:999px; margin:1px 2px 1px 0; white-space:nowrap; }
.b-ok { background:var(--okbg); color:var(--ok); }
.b-bad { background:var(--badbg); color:var(--bad); }
.b-warn { background:var(--warnbg); color:var(--warn); }
.mut { color:var(--mut); }
.mono { font-family:ui-monospace,Menlo,monospace; font-size:11.5px; }
.note { color:var(--mut); font-size:12px; margin-top:22px; border-top:1px solid var(--line); padding-top:10px; }
"""


def _load() -> list[dict]:
    if not TRACE_FILE.exists():
        return []
    rows = []
    with open(TRACE_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _esc(s) -> str:
    return html.escape(str(s or ""))


def _short_ts(ts: str) -> str:
    if not ts:
        return "—"
    try:
        local = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
        return local.strftime("%m-%d %H:%M")
    except ValueError:
        return ts.replace("T", " ")[5:16]


def _badge_for(loai: str) -> str:
    cls = {"bảo mật": "b-warn", "format": "b-bad", "tra trước khi viết": "b-bad"}.get(loai, "b-bad")
    return f'<span class="badge {cls}">{_esc(loai)}</span>'


def render(rows: list[dict]) -> str:
    n_phien = len(rows)
    n_lenh = sum(r.get("cau_lenh_user", 0) for r in rows)
    n_su_kien = sum(r.get("su_kien", 0) for r in rows)
    files = {fp for r in rows for fp in r.get("file_da_ghi", [])}
    viols = [(r, v) for r in rows for v in r.get("vi_pham", [])]
    n_sach = sum(1 for r in rows if not r.get("vi_pham"))
    n_ban = n_phien - n_sach
    pct_sach = round(100 * n_sach / n_phien) if n_phien else 0

    out = [f"<!doctype html><html lang='vi'><meta charset='utf-8'>"
           f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>qnos-harness — LLMops</title><style>{CSS}</style><body>"]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out.append(f"<h1>LLMops — vault QN OS</h1>"
               f"<div class='sub'>nguồn: bản ghi phiên Claude Code · cập nhật {now}</div>")

    out.append("<div class='tiles'>")
    for val, label in [(n_phien, "phiên"), (n_lenh, "câu lệnh của Giám đốc"),
                       (n_su_kien, "hành động tool"), (len(files), "file đã ghi"),
                       (len(viols), "vi phạm bắt được")]:
        out.append(f"<div class='tile'><b>{val}</b><span>{label}</span></div>")
    out.append("</div>")

    if n_phien:
        out.append("<div class='bar'>")
        if n_sach:
            out.append(f"<div style='background:#0f6e56;flex:{n_sach}'>{n_sach} phiên sạch</div>")
        if n_ban:
            out.append(f"<div style='background:#a32d2d;flex:{n_ban}'>{n_ban} phiên có vi phạm</div>")
        out.append("</div>")
        out.append(f"<div class='sub'>{pct_sach}% phiên không dính vi phạm nào — ba phép chấm: bảo mật · format · tra trước khi viết</div>")

    out.append("<h2>Vi phạm cần xem</h2>")
    if viols:
        out.append("<table><tr><th>Phiên</th><th>Loại</th><th>Chi tiết</th><th>Đường dẫn / lệnh</th></tr>")
        for r, v in viols:
            out.append(
                f"<tr><td class='mono'>{_esc(r['phien'][:8])}<br><span class='mut'>{_short_ts(r.get('ket_thuc'))}</span></td>"
                f"<td>{_badge_for(v['loai'])}</td>"
                f"<td>{_esc(v['chi_tiet'])}</td>"
                f"<td class='mono'>{_esc(v['duong_dan'])}</td></tr>")
        out.append("</table>")
    else:
        out.append("<div class='mut'>Không có vi phạm trong khoảng quét.</div>")

    out.append("<h2>Các phiên gần nhất</h2>")
    out.append("<table><tr><th>Kết thúc</th><th>Phiên là gì (câu lệnh đầu)</th>"
               "<th>Lệnh</th><th>Hành động</th><th>File ghi</th><th>Chấm</th></tr>")
    for r in rows:
        vs = r.get("vi_pham", [])
        badges = "".join(_badge_for(v["loai"]) for v in vs) if vs else "<span class='badge b-ok'>sạch</span>"
        out.append(
            f"<tr><td class='mono'>{_short_ts(r.get('ket_thuc'))}</td>"
            f"<td>{_esc(r.get('mo_ta') or '(không có câu lệnh — phiên nền)')}"
            f"<br><span class='mut mono'>{_esc(r['phien'][:8])} · {_esc(r.get('nguon','')[-20:])}</span></td>"
            f"<td>{r.get('cau_lenh_user', 0)}</td><td>{r.get('su_kien', 0)}</td>"
            f"<td>{len(r.get('file_da_ghi', []))}</td><td>{badges}</td></tr>")
    out.append("</table>")

    out.append("<div class='note'>Ghi chú đọc số liệu: vi phạm <b>bảo mật</b> cần người xem lại — "
               "Giám đốc chỉ định trực tiếp đọc một file trong vùng cấm là ngoại lệ hợp lệ; máy chỉ khoanh vùng. "
               "Vi phạm <b>format</b> = file (C) đã sửa nhưng lint máy còn lỗi ở trạng thái hiện tại. "
               "<b>Tra trước khi viết</b> = phiên sửa artifact EA mà không thấy tra artifact D / entity-names trước đó.</div>")
    out.append("</body></html>")
    return "".join(out)


def main() -> None:
    rows = _load()
    DASHBOARD_DIR.mkdir(exist_ok=True)
    DASHBOARD_FILE.write_text(render(rows), encoding="utf-8")
    print(f"✓ dashboard → {DASHBOARD_FILE} ({len(rows)} phiên)")


if __name__ == "__main__":
    main()
