"""PROTOTYPE — vứt sau khi chốt (KHÔNG phải code sản phẩm).

Câu hỏi cần trả lời: bấm một Ô trong sơ đồ thì log của vùng đó nên hiện ra
THẾ NÀO để Giám đốc thấy NGAY (không bị khuất dưới sơ đồ)? Ba biến thể tương
tác khác hẳn nhau, chuyển bằng thanh nổi dưới đáy hoặc phím ← →:

  A · Popup ngay cạnh ô        — log bật ra sát ô vừa bấm, bấm ra ngoài thì tắt
  B · Trang riêng (drill-in)   — bấm ô là chuyển hẳn sang màn log đầy đủ + nút quay lại
  C · Panel dính bên phải      — sơ đồ trái, log phải luôn hiện; bấm ô nào panel đổi theo

Dùng lại đúng dữ liệu + sơ đồ của dashboard thật. Chốt biến thể xong sẽ gắn
vào dashboard.py rồi XÓA file này.

Chạy: python3 -m llmops.prototype_click  →  dashboard/prototype-click.html
"""

from __future__ import annotations

import json

from llmops.config import DASHBOARD_DIR
from llmops.dashboard import (
    CSS,
    _diagram_records,
    _load,
    _parts_map,
    _short_ts,
    _svg_arch,
)

EXTRA_CSS = """
#stage{position:relative;margin-top:4px}
body.va-c #stage{display:flex;gap:16px;align-items:flex-start}
body.va-c .frame{flex:1;min-width:0}
.dh{font-size:15px;font-weight:600;margin-bottom:6px}
.dh .dsub{font-size:11.5px;color:var(--ink3);font-weight:400}
#popover{display:none;position:absolute;z-index:30;width:370px;max-height:340px;overflow:auto;
   background:var(--panel);border:1px solid var(--line2);border-radius:10px;
   box-shadow:0 10px 34px rgba(0,0,0,.34);padding:12px 15px}
body.va-a #popover.show{display:block}
#sidelog{display:none}
body.va-c #sidelog{display:block;width:430px;flex-shrink:0;position:sticky;top:12px;max-height:82vh;
   overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:15px 17px}
#fullview{display:none}
body.va-b.viewing .frame{display:none}
body.va-b.viewing #fullview{display:block;background:var(--panel);border:1px solid var(--line);
   border-radius:12px;padding:18px 22px;min-height:420px}
.backbtn{background:var(--accent-soft);color:var(--accent);border:none;border-radius:8px;
   padding:7px 14px;font-size:13px;font-weight:600;cursor:pointer;margin-bottom:14px}
.hint2{color:var(--ink3);font-size:13px}
.protobar{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:var(--accent);
   color:#fff;border-radius:99px;padding:9px 17px;display:flex;gap:13px;align-items:center;
   box-shadow:0 6px 22px rgba(0,0,0,.38);z-index:50;font-weight:600;font-size:13.5px}
.protobar button{background:rgba(255,255,255,.2);border:none;color:#fff;border-radius:99px;
   width:27px;height:27px;cursor:pointer;font-size:14px}
.protobar .tag{font-size:10px;text-transform:uppercase;letter-spacing:.08em;opacity:.8}
"""

JS = r"""
const S = %DATA%;
const PARTS = %PARTS%;
const byId = Object.fromEntries(S.map(s => [s.id, s]));
let cur = null;
function esc(t){ const d = document.createElement("div"); d.textContent = t == null ? "" : t; return d.innerHTML; }
function curVariant(){ const v = (new URLSearchParams(location.search).get("v") || "A").toUpperCase();
  return ["A","B","C"].includes(v) ? v : "A"; }
function list(items, fmt){
  if (!items || !items.length) return '<div class="lg-empty">— không có mục nào trong log phiên này —</div>';
  return '<div class="lg-list">' + items.map(fmt).join("") + "</div>";
}
function logData(k, s){
  const c = s.chi_tiet || {};
  switch(k){
    case "gateway": case "um": return list(c.prompts, p => '<div class="lg">' + esc(p) + "</div>");
    case "tools": return list(c.tools, t => '<div class="lg"><b>' + esc(t.t) + "</b> " + esc(t.x) + "</div>");
    case "reply": return list(c.replies, r => '<div class="lg">' + esc(r) + "</div>");
    case "working": return list(c.reads, f => '<div class="lg">' + esc(f) + "</div>");
    case "proc": case "gate": return list(c.skills, x => '<div class="lg"><b>' + esc(x) + "</b></div>");
    case "sem": return list(c.mem_files, f => '<div class="lg">' + esc(f) + "</div>");
    case "det": return list(s.viph, v => '<div class="lg"><b class="bad">' + esc(v.loai) + "</b> " + esc(v.chi_tiet) + "</div>");
    case "epi": return '<div class="lg-empty">' + s.n_compact + " lần nén hội thoại / tóm tắt phiên</div>";
    case "obs": return '<div class="lg-empty">' + s.tokens_out + " tokens · " + s.viols + " vi phạm</div>";
    default: return '<div class="lg-empty">' + esc((PARTS[k] || {}).dn || "") + "</div>";
  }
}
function head(k, s){
  const p = PARTS[k] || {label: k};
  return '<div class="dh">' + esc(p.label) + ' <span class="dsub">— log của vùng · phiên ' + s.id8 + "</span></div>";
}
// tô số cho vài ô để sơ đồ trông sống (prototype — không cần đủ)
function bind(s){
  cur = s;
  const set = (id, t) => { const e = document.getElementById(id); if (e) e.textContent = t; };
  set("t_gw", s.n_lenh + " lệnh"); set("t_um", "User message · " + s.n_lenh);
  set("t_ch", "Chat history · " + s.su_kien); set("t_model", s.model);
  set("t_think", s.n_think + " lượt"); set("t_reply", "× " + s.n_reply);
  const t = s.tools_top;
  set("t_tool1", t[0] ? t[0][0] + " × " + t[0][1] : "—");
  set("t_tool2", t[1] ? t[1][0] + " × " + t[1][1] : "");
  set("t_tool3", t[2] ? t[2][0] + " × " + t[2][1] : "");
  set("t_det", s.viols + " vi phạm"); set("t_gate", s.mem_recall + " mem · " + s.skills_n + " skill");
  set("t_proc", s.skills_n + " skill"); set("t_sem", s.mem_recall + " nhắc"); set("t_epi", s.n_compact + " compact");
  set("t_wm", (s.mem_recall + s.n_read) + " mục"); set("t_db", s.su_kien + " sự kiện");
  set("t_trace", "đã ghi vết"); set("t_obs", s.tokens_out + " tok");
  resetPanels();
}
function pick(){}  // nuốt onclick inline của .hit trong sơ đồ (đã bind listener riêng)
function onHit(k, el){
  if (!cur) return;
  const v = curVariant();
  if (v === "A") showPopover(k, el);
  else if (v === "B") showFull(k);
  else showSide(k);
}
function showPopover(k, el){
  const pop = document.getElementById("popover");
  pop.innerHTML = head(k, cur) + logData(k, cur);
  const stage = document.getElementById("stage").getBoundingClientRect();
  const r = el.getBoundingClientRect();
  let left = r.right - stage.left + 12;
  if (left + 380 > stage.width) left = r.left - stage.left - 382;
  if (left < 0) left = 8;
  pop.style.left = left + "px";
  pop.style.top = Math.max(0, r.top - stage.top) + "px";
  pop.classList.add("show");
}
function showFull(k){
  const fv = document.getElementById("fullview");
  fv.innerHTML = '<button class="backbtn" onclick="closeFull()">← Quay lại sơ đồ</button>'
    + head(k, cur) + logData(k, cur);
  document.body.classList.add("viewing");
}
function closeFull(){ document.body.classList.remove("viewing"); }
function showSide(k){
  const sl = document.getElementById("sidelog");
  sl.innerHTML = head(k, cur) + logData(k, cur);
}
function resetPanels(){
  document.getElementById("popover").classList.remove("show");
  document.body.classList.remove("viewing");
  document.getElementById("sidelog").innerHTML =
    '<div class="hint2">Bấm một ô trong sơ đồ — log của vùng đó hiện ở đây.</div>';
}
const VN = {A: "Popup ngay cạnh ô", B: "Trang riêng (drill-in)", C: "Panel dính bên phải"};
function setVariant(v){
  document.body.className = "va-" + v.toLowerCase();
  document.getElementById("plabel").textContent = v + " — " + VN[v];
  const p = new URLSearchParams(location.search); p.set("v", v);
  history.replaceState(null, "", "?" + p);
  resetPanels();
}
function step(d){ const ks = ["A","B","C"]; const i = ks.indexOf(curVariant());
  setVariant(ks[(i + d + 3) % 3]); }
document.addEventListener("keydown", e => {
  const a = document.activeElement;
  if (a && (["INPUT","TEXTAREA","SELECT"].includes(a.tagName) || a.isContentEditable)) return;
  if (e.key === "ArrowLeft") step(-1); if (e.key === "ArrowRight") step(1);
});
// bind box clicks (không dùng onclick inline vì nó gọi pick())
document.querySelectorAll(".hit").forEach(h =>
  h.addEventListener("click", e => { e.preventDefault && e.preventDefault(); onHit(h.dataset.part, h); }));
// bấm ra vùng trống của sơ đồ → tắt popup (biến thể A)
document.getElementById("stage").addEventListener("click", e => {
  if (curVariant() === "A" && !e.target.closest(".hit") && !e.target.closest("#popover"))
    document.getElementById("popover").classList.remove("show");
});
const sel = document.getElementById("sess");
sel.addEventListener("change", () => bind(byId[sel.value]));
setVariant(curVariant());
bind(byId[sel.value]);
"""


def main() -> None:
    rows = _load()
    sessions = _diagram_records(rows)
    options = "".join(
        f'<option value="{s["id"]}">{_short_ts(s["end"])} · {s["mo_ta"][:56]}</option>'
        for s in sessions
    )
    js = (JS.replace("%DATA%", json.dumps(sessions, ensure_ascii=False))
            .replace("%PARTS%", json.dumps(_parts_map(), ensure_ascii=False)))
    html = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PROTOTYPE — bấm ô hiện log (3 kiểu)</title><style>{CSS}{EXTRA_CSS}</style></head>
<body class="va-a">
<main style="padding:24px 36px 80px">
  <h1 style="font-size:17px;font-weight:600">Prototype — bấm ô thì log hiện ra thế nào?</h1>
  <div class="sub" style="margin:4px 0 14px">3 kiểu tương tác · chuyển bằng thanh dưới đáy hoặc phím ← →
  · chọn kiểu ưng rồi tôi gắn vào dashboard thật</div>
  <div class="sessrow">
    <label for="sess">Phiên:</label>
    <select id="sess">{options}</select>
  </div>
  <div id="stage">
    <div class="frame">{_svg_arch()}</div>
    <aside id="sidelog"></aside>
    <div id="popover"></div>
    <div id="fullview"></div>
  </div>
</main>
<div class="protobar"><span class="tag">Prototype</span>
  <button onclick="step(-1)" title="Kiểu trước">←</button>
  <span id="plabel"></span>
  <button onclick="step(1)" title="Kiểu sau">→</button>
</div>
<script>{js}</script></body></html>"""
    out = DASHBOARD_DIR / "prototype-click.html"
    out.write_text(html, encoding="utf-8")
    print(f"✓ prototype → {out}")


if __name__ == "__main__":
    main()
