"""PROTOTYPE — vứt sau khi chốt (đừng tưởng là code sản phẩm).

Câu hỏi cần trả lời: sơ đồ kiến trúc trong dashboard nên VẼ QN OS THẬT
như thế nào? Ba biến thể khác hẳn nhau về cấu trúc, chuyển bằng thanh nổi
đáy màn hình hoặc phím mũi tên; chọn xong biến thể thắng sẽ được viết lại
tử tế vào llmops/dashboard.py rồi XÓA file này.

Chạy: python3 -m llmops.prototype_so_do  →  dashboard/prototype-so-do-qnos.html
"""

from __future__ import annotations

import json

from llmops.config import DASHBOARD_DIR, TRACE_FILE
from llmops.dashboard import CSS

# Số liệu thật của vault, đo ngày sinh prototype (xem lệnh find trong phiên
# build) — prototype nên khi tích hợp thật sẽ đo lại lúc sinh trang.
DEM = {
    "ghi_chep": 146,   # 00 Notes 129 + 01 Journals 14 + 04 Reviews 3
    "projects": 3011,
    "ontology": 47,
    "ea": 54,
    "adr": 21,
    "chess": 6,
    "skills": 9,
    "templates": 12,
}


def _stats() -> tuple[int, int]:
    n_phien = n_viol = 0
    if TRACE_FILE.exists():
        with open(TRACE_FILE, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    n_phien += 1
                    n_viol += len(json.loads(line).get("vi_pham", []))
    return n_phien, n_viol


def _box(x, y, w, h, title, sub, sub2=""):
    out = (f'<g class="node"><rect class="bx" x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>'
           f'<text class="nt" x="{x+13}" y="{y+24}">{title}</text>')
    if sub:
        out += f'<text class="ns" x="{x+13}" y="{y+42}">{sub}</text>'
    if sub2:
        out += f'<text class="ns" x="{x+13}" y="{y+58}">{sub2}</text>'
    return out + "</g>"


def _sot(x, y, w, h, title, sub):
    return (f'<g class="node"><rect class="gate" x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>'
            f'<text class="nt" x="{x+13}" y="{y+24}">{title}</text>'
            f'<text class="ns" x="{x+13}" y="{y+42}">{sub}</text></g>')


def _lbl(x, y, t):
    return f'<text class="grp" x="{x}" y="{y}">{t}</text>'


def _fl(x, y, t, anchor="start"):
    return f'<text class="fl" x="{x}" y="{y}" text-anchor="{anchor}">{t}</text>'


def _flow(d, cls=""):
    return f'<path class="flow {cls}" d="{d}"/>'


def _svg(vb_h: int, body: str) -> str:
    return (f'<div style="overflow-x:auto"><svg viewBox="0 0 1044 {vb_h}" class="arch" role="img">'
            '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            'markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="head"/>'
            f"</marker></defs>{body}</svg></div>")


def v1(n_phien: int, n_viol: int) -> str:
    """V1 — Dòng chảy phiên làm việc, ruột là đồ thật của vault."""
    b = f"""
<rect class="container" x="12" y="20" width="1020" height="620" rx="16"/>
{_lbl(32, 48, "HARNESS — Claude Code + Fable · vault QN OS thật")}
{_box(32, 72, 128, 56, "Giám đốc", "Obsidian · ra lệnh")}
{_flow("M160 100 L192 100")}
{_box(192, 72, 168, 56, "Skill vault (9)", "review-van-ban · +8 skill")}
{_flow("M360 100 L392 100")}
<rect class="loopbox" x="392" y="56" width="190" height="166" rx="12"/>
{_lbl(406, 48, "PHIÊN LÀM VIỆC")}
{_box(406, 72, 162, 50, "Fable agent", "Claude Code · đủ tool")}
{_box(406, 152, 162, 52, "Tools", "NotebookLM · Perplexity")}
{_flow("M474 122 L474 152")}{_flow("M496 152 L496 122")}{_fl(482, 141, "act")}
{_flow("M582 100 L598 104")}{_fl(584, 90, "xong")}
{_box(596, 84, 118, 52, "Sản phẩm (C)", "vào đúng repo")}
{_flow("M714 104 C728 102 740 102 752 106")}{_fl(718, 92, "vết")}
<path class="gate node" d="M300 250 L384 296 L300 342 L216 296 Z"/>
<text class="nt" x="300" y="290" text-anchor="middle">Cổng kiểm</text>
<text class="ns" x="300" y="308" text-anchor="middle">lint máy · đọc lạnh ≤2 vòng</text>
{_flow("M300 250 L466 224", "dash")}{_fl(316, 240, "fail → tự sửa ≤3 vòng")}
{_lbl(40, 398, "TRI THỨC — 9 repo thật của vault")}
<rect class="memgroup" x="28" y="408" width="600" height="200" rx="12"/>
{_flow("M150 444 L282 336", "dash")}
{_flow("M330 444 L300 344", "dash")}
{_flow("M520 444 L318 340", "dash")}
{_fl(356, 380, "skill nạp đúng bộ · cổng đọc luật", "middle")}
{_box(44, 444, 132, 62, "Ghi chép", "146 file có ngày")}
{_box(188, 444, 132, 62, "03 Projects", "3.011 file")}
{_box(332, 444, 138, 62, "06 Ontology", "SoT tên · 47 file")}
{_box(482, 444, 132, 62, "07 EA", "D=SoT hệ · 54 file")}
{_box(44, 520, 132, 56, "02 Chess Moves", "chiến lược · 6 file")}
{_box(188, 520, 132, 56, "05 Skills", "9 skill · lint")}
{_box(332, 520, 138, 56, "99 Templates", "khuôn 5 loại")}
{_box(482, 520, 132, 56, "CLAUDE.md", "luật các cấp")}
<rect class="container ops" x="736" y="40" width="280" height="380" rx="14"/>
{_lbl(752, 64, "LLM OPS — repo qnos-harness")}
{_fl(752, 80, "quan sát mỗi phiên · cải tiến harness")}
{_box(752, 92, 250, 50, "Trace", f"{n_phien} phiên · luôn bật")}
{_flow("M878 142 L878 156")}
{_box(752, 156, 250, 50, "Chấm hợp đồng", "5 mục máy · 2 mục giám khảo")}
{_flow("M878 206 L878 220")}
{_box(752, 220, 250, 50, "Vi phạm cần xem", f"{n_viol} đang mở")}
{_flow("M878 270 L878 284")}
{_box(752, 284, 250, 50, "Release gate", "bộ đề xanh + Giám đốc duyệt")}
{_flow("M878 334 L878 348")}
{_box(752, 348, 250, 50, "Release", "luật · skill bản mới")}
<path class="flow dash" d="M752 374 C700 392 660 420 636 444"/>
{_fl(632, 436, "luật + skill cải tiến", "end")}
"""
    return _svg(660, b)


def v2(n_phien: int, n_viol: int) -> str:
    """V2 — Bản đồ nguồn sự thật: chủ quyền SoT là nhân vật chính."""
    b = f"""
{_lbl(32, 40, "QN OS — BẢN ĐỒ NGUỒN SỰ THẬT (SoT HAI CẤP)")}
{_box(360, 56, 330, 54, "Phiên Fable (Claude Code)", "đọc theo luật · ghi có cổng kiểm")}
{_flow("M480 110 L200 160", "dash")}{_flow("M525 110 L525 160", "dash")}{_flow("M570 110 L850 160", "dash")}
{_fl(525, 136, "tra trước khi viết", "middle")}
{_sot(48, 160, 290, 74, "06 Ontology", "entity-names · 47 file")}
{_fl(193, 252, "thắng mọi tranh chấp TÊN", "middle")}
{_sot(378, 160, 290, 74, "07 EA Artifacts", "artifact D · 54 file · 21 ADR")}
{_fl(523, 252, "thắng danh sách HỆ THỐNG", "middle")}
{_sot(708, 160, 290, 74, "02 Chess Moves", "chiến lược đã cam kết · 6 file")}
{_fl(853, 252, "thắng nội dung CHIẾN LƯỢC", "middle")}
{_box(48, 290, 224, 64, "03 Projects", "việc & trạng thái · 3.011 file")}
{_box(292, 290, 214, 64, "05 Skills", "cách làm cho Claude · 9 skill")}
{_box(526, 290, 214, 64, "99 Templates", "khuôn 5 loại · 12 file")}
{_box(760, 290, 238, 64, "CLAUDE.md các cấp", "luật thi hành — ADR chỉ là log")}
{_flow("M160 290 L175 234", "dash")}{_flow("M390 290 L480 234", "dash")}{_flow("M620 290 L555 234", "dash")}
{_fl(500, 276, "wikilink / render tự động — CẤM chép tay", "middle")}
{_box(48, 404, 560, 58, "00 Notes · 01 Journals · 04 Reviews", "ảnh chụp theo thời gian · 146 file — được phép trùng")}
{_flow("M330 404 L330 354", "dash")}{_fl(340, 384, "thăng cấp khi chín")}
{_box(640, 404, 180, 58, "ADR (21)", "log quyết định")}
{_flow("M770 404 L820 354")}{_fl(826, 384, "chép luật vào")}
<rect class="container ops" x="36" y="500" width="972" height="120" rx="14"/>
{_lbl(52, 524, "LLM OPS — QNOS-HARNESS QUAN SÁT MỌI PHIÊN")}
{_box(64, 540, 220, 50, "Trace", f"{n_phien} phiên · luôn bật")}
{_flow("M284 565 L304 565")}
{_box(304, 540, 220, 50, "Chấm hợp đồng", "7 mục · 5 máy + 2 giám khảo")}
{_flow("M524 565 L544 565")}
{_box(544, 540, 220, 50, "Vi phạm cần xem", f"{n_viol} đang mở")}
{_flow("M764 565 L784 565")}
{_box(784, 540, 200, 50, "Vòng học", "ca hồi quy + release")}
"""
    return _svg(650, b)


def v3(n_phien: int, n_viol: int) -> str:
    """V3 — Ba tầng: cửa vào / vận hành / tri thức, ops xuyên bên phải."""
    b = f"""
<rect class="container" x="16" y="36" width="760" height="96" rx="12"/>
{_lbl(32, 58, "CỬA VÀO")}
{_box(36, 68, 150, 52, "Giám đốc", "ra lệnh · duyệt")}
{_box(206, 68, 150, 52, "Obsidian", "đọc · sửa tay")}
{_box(376, 68, 170, 52, "Claude Code", "phiên Fable")}
{_box(566, 68, 180, 52, "Nhịp theo lịch", "signal-brief · để sau")}
{_flow("M400 132 L400 168")}
<rect class="container" x="16" y="168" width="760" height="180" rx="12"/>
{_lbl(32, 190, "VẬN HÀNH — MỘT LƯỢT VIỆC")}
{_box(36, 204, 170, 52, "Skill định tuyến", "nạp đúng tri thức")}
{_flow("M206 230 L226 230")}
{_box(226, 204, 170, 52, "Phiên Fable", "làm việc đủ tool")}
{_flow("M396 230 L416 230")}
{_box(416, 204, 150, 52, "Ghi file (C)", "vào đúng repo")}
{_flow("M566 230 L586 230")}
{_box(586, 204, 170, 52, "Lint máy (hook)", "0 lỗi mới được qua")}
{_flow("M671 256 L671 286")}
{_box(586, 286, 170, 50, "Đọc lạnh", "giám khảo ≤2 vòng")}
{_flow("M586 311 L556 311")}
{_box(366, 286, 190, 50, "Sản phẩm đạt chuẩn", "báo Giám đốc")}
{_flow("M636 286 C560 268 460 262 412 256", "dash")}{_fl(468, 276, "fail → sửa lại")}
{_flow("M400 348 L400 384")}
<rect class="container" x="16" y="384" width="760" height="240" rx="12"/>
{_lbl(32, 406, "TRI THỨC — VAULT QN OS + BỘ NHỚ")}
{_box(36, 420, 168, 58, "CLAUDE.md", "luật các cấp")}
{_box(222, 420, 168, 58, "06 Ontology", "SoT tên · 47 file")}
{_box(408, 420, 168, 58, "07 EA Artifacts", "D=SoT hệ · 54 file")}
{_box(594, 420, 166, 58, "02 Chess Moves", "chiến lược · 6 file")}
{_box(36, 494, 168, 58, "03 Projects", "3.011 file")}
{_box(222, 494, 168, 58, "05 Skills + khuôn", "9 skill · 5 loại")}
{_box(408, 494, 168, 58, "Ghi chép có ngày", "146 file")}
{_box(594, 494, 166, 58, "Memory Claude", "~/.claude · bài học")}
{_fl(396, 650, "luật chảy xuống · vết chảy lên · lỗi thành bài học", "middle")}
<rect class="container ops" x="800" y="36" width="216" height="380" rx="14"/>
{_lbl(816, 60, "LLM OPS")}
{_box(816, 76, 184, 46, "Trace", f"{n_phien} phiên")}
{_flow("M908 122 L908 138")}
{_box(816, 138, 184, 46, "Chấm 7 mục", "máy + giám khảo")}
{_flow("M908 184 L908 200")}
{_box(816, 200, 184, 46, "Vi phạm", f"{n_viol} đang mở")}
{_flow("M908 246 L908 262")}
{_box(816, 262, 184, 46, "Vòng học", "ca hồi quy")}
{_flow("M908 308 L908 324")}
{_box(816, 324, 184, 46, "Release", "Giám đốc duyệt")}
{_flow("M776 100 L800 100", "dash")}{_flow("M776 240 L800 240", "dash")}{_flow("M776 480 C792 480 796 300 800 260", "dash")}
"""
    return _svg(670, b)


EXTRA_CSS = """
.protobar{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);
  background:var(--accent);color:#fff;border-radius:99px;padding:8px 16px;
  display:flex;gap:12px;align-items:center;box-shadow:0 4px 18px rgba(0,0,0,.35);
  z-index:50;font-weight:600;font-size:13px}
.protobar button{background:rgba(255,255,255,.18);border:none;color:#fff;border-radius:99px;
  width:26px;height:26px;cursor:pointer;font-size:13px}
.protobar .tag{font-size:10px;text-transform:uppercase;letter-spacing:.08em;opacity:.75}
"""

JS = """
const KEYS=["1","2","3"];
const NAMES={"1":"Dòng chảy phiên làm việc","2":"Bản đồ nguồn sự thật (SoT)","3":"Ba tầng: cửa vào · vận hành · tri thức"};
function cur(){const p=new URLSearchParams(location.search);const v=p.get("v");return KEYS.includes(v)?v:"1"}
function show(v){KEYS.forEach(k=>{document.getElementById("v"+k).style.display=k===v?"":"none"});
  document.getElementById("plabel").textContent="V"+v+" — "+NAMES[v];
  const p=new URLSearchParams(location.search);p.set("v",v);history.replaceState(null,"","?"+p)}
function step(d){const i=KEYS.indexOf(cur());show(KEYS[(i+d+KEYS.length)%KEYS.length])}
document.addEventListener("keydown",e=>{
  const a=document.activeElement;
  if(a&&(["INPUT","TEXTAREA"].includes(a.tagName)||a.isContentEditable))return;
  if(e.key==="ArrowLeft")step(-1);if(e.key==="ArrowRight")step(1)});
show(cur());
"""


def main() -> None:
    n_phien, n_viol = _stats()
    variants = {"1": v1(n_phien, n_viol), "2": v2(n_phien, n_viol), "3": v3(n_phien, n_viol)}
    divs = "".join(f'<div id="v{k}" style="display:none">{svg}</div>' for k, svg in variants.items())
    html = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PROTOTYPE — sơ đồ QN OS (3 biến thể)</title><style>{CSS}{EXTRA_CSS}</style></head>
<body>
<nav>
  <div class="brand">QNOS harness<small>PROTOTYPE — sơ đồ QN OS</small></div>
  <div class="grp">Biến thể</div>
  <a href="?v=1">V1 — Dòng chảy</a>
  <a href="?v=2">V2 — Bản đồ SoT</a>
  <a href="?v=3">V3 — Ba tầng</a>
</nav>
<main>
  <header class="pagehead">
    <h1>Sơ đồ QN OS — xem trước 3 biến thể</h1>
    <div class="sub">prototype vứt được · chốt biến thể xong sẽ gắn vào make dashboard rồi xóa file này
    · chuyển bằng thanh dưới đáy hoặc phím ← →</div>
  </header>
  {divs}
</main>
<div class="protobar"><span class="tag">Prototype</span>
  <button onclick="step(-1)" title="Biến thể trước">←</button>
  <span id="plabel"></span>
  <button onclick="step(1)" title="Biến thể sau">→</button>
</div>
<script>{JS}</script></body></html>"""
    out = DASHBOARD_DIR / "prototype-so-do-qnos.html"
    out.write_text(html, encoding="utf-8")
    print(f"✓ prototype → {out}")


if __name__ == "__main__":
    main()
