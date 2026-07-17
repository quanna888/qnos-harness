"""Dashboard local — đọc traces/luot-viec.jsonl, sinh dashboard/index.html.

Giao diện chép nguyên hệ thiết kế dashboard của qnos-agent (upstream
waku-agent, MIT): design token, sidebar, tiles, splitbar, sơ đồ kiến trúc
SVG bấm được — để hai dashboard nhìn giống hệt nhau theo yêu cầu Giám đốc.
Trang tĩnh, không backend: `make dashboard` sinh lại là cách làm mới số liệu.

Chạy: python3 -m llmops.dashboard
"""

from __future__ import annotations

import datetime
import html
import json

from llmops.config import DASHBOARD_DIR, DASHBOARD_FILE, TRACE_FILE

# CSS chép từ qnos-agent/qnos/ops/static/style.css (subset dùng đến) —
# đổi ở đây thì đổi cả bên đó nếu muốn hai bên tiếp tục giống hệt.
CSS = """
:root{
  --bg:#fafaf9;--panel:#ffffff;--line:#e7e6e4;--line2:#d9d8d5;
  --ink:#21201d;--ink2:#6f6e69;--ink3:#a3a29d;
  --accent:#5e6ad2;--accent-soft:#eef0fb;
  --good:#1f7a4d;--good-soft:#e8f4ee;--bad:#c0392b;--bad-soft:#faeceb;
  --mono:ui-monospace,'SF Mono',Menlo,monospace;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#101012;--panel:#18181b;--line:#26262a;--line2:#333338;
  --ink:#ececea;--ink2:#96959f;--ink3:#5f5e66;
  --accent:#7c8aec;--accent-soft:#20223a;
  --good:#4cc38a;--good-soft:#12291d;--bad:#e5655a;--bad-soft:#331714;
}}
*{box-sizing:border-box;margin:0}
body{background:var(--bg);color:var(--ink);
     font:14px/1.55 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
     display:flex;height:100vh;overflow:hidden}
nav{width:208px;flex-shrink:0;border-right:1px solid var(--line);padding:20px 12px;
    height:100vh;overflow-y:auto}
.brand{font-weight:650;font-size:15px;padding:0 10px 4px}
.brand small{display:block;color:var(--ink3);font-weight:400;font-size:11px;margin-top:2px}
nav a{display:flex;justify-content:space-between;align-items:center;color:var(--ink2);
      text-decoration:none;padding:6px 10px;border-radius:6px;font-size:13.5px;margin-top:2px}
nav a:hover{background:var(--panel);color:var(--ink)}
nav a.on{background:var(--accent-soft);color:var(--accent);font-weight:550}
nav .n{font-size:11px;color:var(--ink3);font-variant-numeric:tabular-nums}
nav .grp{font-size:10.5px;text-transform:uppercase;letter-spacing:.09em;color:var(--ink3);
         padding:16px 10px 4px}
main{flex:1;min-width:0;height:100vh;overflow-y:auto;padding:0 40px 32px}
.pagehead{position:sticky;top:0;z-index:6;background:var(--bg);padding:28px 0 10px;
          border-bottom:1px solid var(--line);margin-bottom:18px}
h1{font-size:17px;font-weight:600;margin-bottom:2px}
.sub{color:var(--ink3);font-size:12px;font-family:var(--mono)}
h2{font-size:11px;text-transform:uppercase;letter-spacing:.09em;color:var(--ink2);
   font-weight:600;margin:28px 0 10px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:10px}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.tile b{font-size:19px;font-weight:600;font-variant-numeric:tabular-nums;display:block}
.tile b.money{color:var(--good)} .tile b.hot{color:var(--bad)}
.tile span{color:var(--ink2);font-size:11.5px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:8px;
      padding:14px 16px;margin-bottom:10px}
.card.empty{color:var(--ink3)}
.pill{font-size:11.5px;padding:2px 9px;border-radius:99px;font-weight:600}
.pill.pass{background:var(--good-soft);color:var(--good)}
.pill.fail{background:var(--bad-soft);color:var(--bad)}
.pill.skip{background:var(--accent-soft);color:var(--accent)}
.meta{color:var(--ink3);font-size:11.5px;margin-top:8px;font-variant-numeric:tabular-nums}
.live{display:inline-flex;align-items:center;gap:6px}
.dot{width:7px;height:7px;border-radius:99px;flex-shrink:0;background:var(--good)}
.live .dot{animation:pulse 2s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
@media (prefers-reduced-motion:reduce){.live .dot{animation:none}}
.splitbar{display:flex;height:26px;border-radius:6px;overflow:hidden;border:1px solid var(--line);margin-top:2px}
.splitbar div{display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:600;color:#fff;min-width:0;overflow:hidden;white-space:nowrap}
.seg-skip{background:var(--accent)} .seg-ret{background:#c8951f}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
tr:last-child td{border-bottom:none}
th{color:var(--ink3);font-size:10.5px;text-transform:uppercase;letter-spacing:.07em;font-weight:600}
code{font-family:var(--mono);font-size:12px;background:var(--bg);border:1px solid var(--line);
     padding:1px 5px;border-radius:4px}
.mono{font-family:var(--mono);font-size:11.5px;color:var(--ink2)}
.u{font-weight:550}
.scrolly{max-height:62vh;overflow:auto;border:1px solid var(--line);border-radius:8px;background:var(--panel)}
.scrolly table{border:none}
.scrolly th{position:sticky;top:0;background:var(--panel);z-index:1}
.arch{width:100%;min-width:760px;height:auto;font-family:-apple-system,system-ui,sans-serif}
.arch .container{fill:none;stroke:var(--line2);stroke-dasharray:5 4}
.arch .container.ops{fill:var(--accent-soft);opacity:.5;stroke:var(--accent);stroke-width:1.6;stroke-dasharray:none}
.arch .bx{fill:var(--panel);stroke:var(--line);stroke-width:1;transition:stroke .15s ease}
.arch .node{cursor:pointer}
.arch .node:hover .bx{stroke:var(--accent);stroke-width:1.5}
.arch .loopbox{fill:none;stroke:var(--accent);stroke-width:1.5}
.arch .memgroup{fill:var(--accent-soft);opacity:.4;stroke:var(--line2);stroke-width:1;stroke-dasharray:5 4}
.arch .gate{fill:var(--accent-soft);stroke:var(--accent);stroke-width:1.2}
.arch .nt{fill:var(--ink);font-size:12.5px;font-weight:600}
.arch .ns{fill:var(--ink2);font-size:10.5px}
.arch .grp{fill:var(--ink3);font-size:10px;font-weight:700;letter-spacing:.07em}
.arch .fl{fill:var(--ink3);font-size:9.5px}
.arch .flow{fill:none;stroke:var(--ink3);stroke-width:1.3;marker-end:url(#arr)}
.arch .flow.dash{stroke-dasharray:4 3;opacity:.75}
.arch .head{fill:var(--ink3)}
"""

JS = """
const GEN = document.body.dataset.gen * 1000;
function ago(){
  const s = Math.max(0, Math.round((Date.now() - GEN) / 1000));
  const t = s < 60 ? s + "s" : s < 3600 ? Math.round(s/60) + " phút" : Math.round(s/3600) + " giờ";
  document.getElementById("ago").textContent = "cập nhật " + t + " trước";
}
ago(); setInterval(ago, 15000);
const links = document.querySelectorAll("nav a");
links.forEach(a => a.addEventListener("click", () => {
  links.forEach(x => x.classList.remove("on")); a.classList.add("on");
}));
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


def _pill(loai: str) -> str:
    cls = "skip" if loai == "bảo mật" else "fail"
    return f'<span class="pill {cls}">{_esc(loai)}</span>'


def _splitbar(n_sach: int, n_ban: int) -> str:
    """Thanh chia hai màu — chép nguyên gateSplit của qnos (nhãn chỉ hiện
    khi đoạn đủ rộng)."""
    tot = n_sach + n_ban
    if not tot:
        return '<div class="splitbar"><div class="seg-skip" style="width:100%;opacity:.35"></div></div>'
    pct = round(100 * n_sach / tot)

    def seg(cls, n, label, p):
        text = f"{n} {label}" if p >= 14 else ""
        return f'<div class="{cls}" style="width:{p}%">{text}</div>'

    return (
        '<div class="splitbar">'
        + seg("seg-skip", n_sach, "phiên sạch", pct)
        + seg("seg-ret", n_ban, "có vi phạm", 100 - pct)
        + f'</div><div class="meta" style="margin-top:6px">{pct}% phiên không dính vi phạm nào'
        ' — ba phép chấm: bảo mật · format · tra trước khi viết</div>'
    )


def _arch_svg(n_phien: int, n_viol: int) -> str:
    """Sơ đồ kiến trúc harness — cùng ngôn ngữ hình của archSVG bên qnos
    (container dashed · loopbox · gate kim cương · nhóm tri thức · panel ops)."""
    def box(x, y, w, h, title, sub, href, nid=""):
        return (
            f'<g class="node" data-node="{nid}" onclick="location.hash=\'{href}\'">'
            f'<rect class="bx" x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>'
            f'<text class="nt" x="{x+13}" y="{y+24}">{title}</text>'
            + (f'<text class="ns" x="{x+13}" y="{y+42}">{sub}</text>' if sub else "")
            + "</g>"
        )

    def lbl(x, y, t):
        return f'<text class="grp" x="{x}" y="{y}">{t}</text>'

    def flow(d, cls=""):
        return f'<path class="flow {cls}" d="{d}"/>'

    def fl(x, y, t, anchor="start"):
        return f'<text class="fl" x="{x}" y="{y}" text-anchor="{anchor}">{t}</text>'

    return f"""<div style="overflow-x:auto"><svg viewBox="0 0 1044 640" class="arch" role="img">
<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0 0 L10 5 L0 10 z" class="head"/></marker></defs>
<rect class="container" x="12" y="20" width="1020" height="600" rx="16"/>
{lbl(32, 48, "HARNESS — Claude Code + Fable · chạy trên máy Giám đốc")}
{box(32, 72, 128, 56, "Giám đốc", "gõ /skill · ra lệnh", "#overview", "gd")}
{flow("M160 100 L192 100")}
{box(192, 72, 150, 56, "Skill loại việc", "quy trình + tri thức nạp", "#overview", "skill")}
{flow("M342 100 L374 100")}
<rect class="loopbox" x="374" y="56" width="180" height="166" rx="12"/>
{lbl(388, 48, "PHIÊN LÀM VIỆC")}
{box(388, 72, 152, 50, "Fable agent", "hợp đồng 7 mục", "#viphampham", "agent")}
{box(388, 152, 152, 52, "Tools", "Read · Edit · tools/", "#overview", "tools")}
{flow("M456 122 L456 152")}{flow("M478 152 L478 122")}
{fl(464, 141, "act")}
{flow("M554 100 L574 106")}{fl(558, 88, "xong")}
{box(574, 84, 122, 52, "Sản phẩm (C)", "vào vault", "#phien", "sp")}
<path class="gate node" data-node="gate" onclick="location.hash='#viphampham'" d="M300 250 L384 296 L300 342 L216 296 Z"/>
<text class="nt" x="300" y="290" text-anchor="middle" style="pointer-events:none">Cổng kiểm — hook</text>
<text class="ns" x="300" y="308" text-anchor="middle" style="pointer-events:none">lint khi ghi · chặn kết phiên</text>
{flow("M300 250 L448 224", "dash")}{fl(310, 240, "fail → trả lỗi, tự sửa ≤3 vòng")}
{lbl(40, 400, "TRI THỨC — vault QN OS")}
<rect class="memgroup" x="28" y="410" width="600" height="128" rx="12"/>
{flow("M150 448 L282 336", "dash")}
{flow("M330 448 L300 344", "dash")}
{flow("M520 448 L318 340", "dash")}
{fl(360, 390, "skill nạp đúng bộ · cổng đọc luật", "middle")}
{box(44, 448, 180, 72, "Luật", "CLAUDE.md các cấp", "#overview", "luat")}
{box(236, 448, 200, 72, "EA + Ontology", "artifact D · entity-names", "#overview", "ea")}
{box(448, 448, 164, 72, "Khuôn văn bản", "5 template + chuẩn", "#overview", "khuon")}
{box(44, 556, 568, 48, "Vòng học", "lỗi thật → ca hồi quy trong evals/dataset", "#viphampham", "hoc")}
{flow("M340 556 L340 520")}{fl(350, 544, "đúc luật")}
<rect class="container ops" x="736" y="40" width="280" height="380" rx="14"/>
{lbl(752, 64, "LLM OPS — vòng cải tiến offline")}
{fl(752, 80, "quan sát mỗi phiên · cải tiến harness")}
<path class="flow" d="M696 104 C716 100 730 100 752 106"/>
{fl(700, 94, "mỗi phiên")}
{box(752, 92, 250, 50, "Trace", f"{n_phien} phiên · luôn bật", "#phien", "trace")}
{flow("M878 142 L878 156")}
{box(752, 156, 250, 50, "Chấm hợp đồng", "5 mục máy · 2 mục giám khảo", "#viphampham", "cham")}
{flow("M878 206 L878 220")}
{box(752, 220, 250, 50, "Vi phạm cần xem", f"{n_viol} đang mở", "#viphampham", "vipham")}
{flow("M878 270 L878 284")}
{box(752, 284, 250, 50, "Release gate", "bộ đề xanh + Giám đốc duyệt", "#overview", "release")}
{flow("M878 334 L878 348")}
{box(752, 348, 250, 50, "Release", "luật · skill · gate bản mới", "#overview", "rel2")}
<path class="flow dash" d="M752 374 C700 390 660 420 636 448"/>
{fl(636, 440, "luật + skill cải tiến", "end")}
</svg></div>"""


def render(rows: list[dict]) -> str:
    n_phien = len(rows)
    n_lenh = sum(r.get("cau_lenh_user", 0) for r in rows)
    n_su_kien = sum(r.get("su_kien", 0) for r in rows)
    files = {fp for r in rows for fp in r.get("file_da_ghi", [])}
    viols = [(r, v) for r in rows for v in r.get("vi_pham", [])]
    n_sach = sum(1 for r in rows if not r.get("vi_pham"))
    n_ban = n_phien - n_sach
    gen_epoch = int(datetime.datetime.now().timestamp())

    tiles = "".join(
        f'<div class="tile"><b class="{cls}">{val}</b><span>{label}</span></div>'
        for val, label, cls in [
            (n_phien, "phiên", ""),
            (n_lenh, "câu lệnh của Giám đốc", ""),
            (n_su_kien, "hành động tool", ""),
            (len(files), "file đã ghi", ""),
            (len(viols), "vi phạm bắt được", "hot" if viols else "money"),
        ]
    )

    if viols:
        viol_rows = "".join(
            f'<tr><td class="mono">{_esc(r["phien"][:8])}<br>{_short_ts(r.get("ket_thuc"))}</td>'
            f"<td>{_pill(v['loai'])}</td>"
            f'<td>{_esc(v["chi_tiet"])}</td>'
            f'<td class="mono">{_esc(v["duong_dan"])}</td></tr>'
            for r, v in viols
        )
        viol_html = (f'<div class="scrolly"><table><tr><th>Phiên</th><th>Loại</th>'
                     f"<th>Chi tiết</th><th>Đường dẫn / lệnh</th></tr>{viol_rows}</table></div>")
    else:
        viol_html = '<div class="card empty">không có vi phạm trong khoảng quét</div>'

    def _sess_row(r: dict) -> str:
        pills = " ".join(_pill(v["loai"]) for v in r.get("vi_pham", []))
        pills = pills or '<span class="pill pass">sạch</span>'
        mo_ta = _esc(r.get("mo_ta") or "(không có câu lệnh — phiên nền)")
        return (
            f'<tr><td class="mono">{_short_ts(r.get("ket_thuc"))}</td>'
            f'<td><span class="u">{mo_ta}</span><br>'
            f'<span class="mono">{_esc(r["phien"][:8])} · {_esc(r.get("nguon", "")[-22:])}</span></td>'
            f'<td>{r.get("cau_lenh_user", 0)}</td><td>{r.get("su_kien", 0)}</td>'
            f'<td>{len(r.get("file_da_ghi", []))}</td><td>{pills}</td></tr>'
        )

    sess_rows = "".join(_sess_row(r) for r in rows)

    latest = rows[0] if rows else None
    if latest:
        pills = "".join(_pill(v["loai"]) for v in latest.get("vi_pham", [])) or '<span class="pill pass">sạch</span>'
        latest_html = (
            f'<div class="card"><span class="u">{_esc(latest.get("mo_ta") or "(phiên nền)")}</span>'
            f'<div class="meta" style="margin-top:4px">{pills}</div>'
            f'<div class="meta">{_short_ts(latest.get("ket_thuc"))} · {latest.get("cau_lenh_user", 0)} câu lệnh · '
            f'{latest.get("su_kien", 0)} hành động tool · {len(latest.get("file_da_ghi", []))} file ghi · '
            f'<code>{_esc(latest["phien"][:8])}</code></div></div>'
        )
    else:
        latest_html = '<div class="card empty">chưa có phiên nào — làm việc trong vault rồi chạy make dashboard</div>'

    nav = f"""<nav>
  <div class="brand">QNOS harness<small>LLMops — vault QN OS</small></div>
  <div class="grp">Hệ thống</div>
  <a href="#overview" class="on">Tổng quan</a>
  <a href="#viphampham">Vi phạm <span class="n">{len(viols)}</span></a>
  <a href="#phien">Phiên <span class="n">{n_phien}</span></a>
</nav>"""

    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>QNOS harness — LLMops</title><style>{CSS}</style></head>
<body data-gen="{gen_epoch}">
{nav}
<main>
  <header class="pagehead" id="overview">
    <h1>Tổng quan</h1>
    <div class="sub live"><span class="dot"></span><span id="ago">cập nhật vừa xong</span>
    &nbsp;·&nbsp; ~/Projects/qnos-harness &nbsp;·&nbsp; bản tĩnh — chạy <code>make dashboard</code> để làm mới</div>
  </header>
  <div class="tiles">{tiles}</div>
  <h2>Ba phép chấm — quyết định anh hùng</h2>
  {_splitbar(n_sach, n_ban)}
  <h2>Kiến trúc — bấm vào ô bất kỳ</h2>
  {_arch_svg(n_phien, len(viols))}
  <h2>Phiên gần nhất</h2>
  {latest_html}
  <h2 id="viphampham">Vi phạm cần xem</h2>
  {viol_html}
  <div class="card" style="margin-top:10px"><span class="u">Cách đọc:</span>
    <span class="pill skip">bảo mật</span> cần người xem lại — Giám đốc chỉ định trực tiếp là ngoại lệ hợp lệ, máy chỉ khoanh vùng.
    <span class="pill fail">format</span> file (C) đã sửa nhưng lint máy còn lỗi ở trạng thái hiện tại.
    <span class="pill fail">tra trước khi viết</span> phiên sửa artifact EA mà không thấy tra artifact D / entity-names trước đó.</div>
  <h2 id="phien">Các phiên gần nhất</h2>
  <div class="scrolly"><table>
    <tr><th>Kết thúc</th><th>Phiên là gì (câu lệnh đầu)</th><th>Lệnh</th><th>Hành động</th><th>File ghi</th><th>Chấm</th></tr>
    {sess_rows}
  </table></div>
</main>
<script>{JS}</script></body></html>"""


def main() -> None:
    rows = _load()
    DASHBOARD_DIR.mkdir(exist_ok=True)
    DASHBOARD_FILE.write_text(render(rows), encoding="utf-8")
    print(f"✓ dashboard → {DASHBOARD_FILE} ({len(rows)} phiên)")


if __name__ == "__main__":
    main()
