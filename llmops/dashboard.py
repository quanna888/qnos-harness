"""Dashboard local — bàn khám nghiệm theo LƯỢT, đọc traces/turn-traces.jsonl.

Bố cục (thiết kế đã duyệt, xem docs/architecture.md):
  - Thanh đầu: ô TÌM toàn kho vết — dán câu văn sai, nhảy đến lượt đã viết nó.
  - Nav trái: các phiên trong cửa sổ gom.
  - Dải lượt ngang: mỗi vạch một lượt (xanh = có ghi file · đỏ = có cờ);
    bấm vạch → sơ đồ bên dưới đổ số của lượt đó.
  - Sơ đồ kiến trúc (bản vẽ gốc, giữ nguyên tọa độ + mũi tên) = hệ khoanh vùng
    nguyên nhân; mỗi ô bấm được → panel phải hiện log thô của vùng đó.
    Luật gắn nhãn: theo cơ chế — mỗi sự kiện đúng một nhà; ô vay mượn
    (Retrieval Gate) chỉ hiện chỉ số suy ra.
  - Subagent mở lồng: bấm trong ô Agentic Tools → sơ đồ đổi chủ thể, có nút quay ra.

Trang tĩnh, không backend — `make dashboard` sinh lại là cách làm mới.
Chạy: python3 -m llmops.dashboard
"""

from __future__ import annotations

import html
import json

from llmops.config import DASHBOARD_DIR, DASHBOARD_FILE, TRACE_FILE
from llmops.cold_read_judge import load_judgements
from llmops.session_recap import load_recaps

CSS = """
:root{
  --bg:#fafaf9;--panel:#ffffff;--line:#e7e6e4;--line2:#d9d8d5;
  --ink:#21201d;--ink2:#6f6e69;--ink3:#a3a29d;
  --accent:#5e6ad2;--accent-soft:#eef0fb;
  --good:#1f7a4d;--good-soft:#e8f4ee;--bad:#c0392b;--bad-soft:#faeceb;
  --warn:#b7791f;--warn-soft:#fdf3e3;
  --mono:ui-monospace,'SF Mono',Menlo,monospace;
  --canvas:#fbfaf7;--paper:#ffffff;--muted:#6b6863;
  --red:#e03131;--orange:#e8850a;--green:#2f9e44;--green-soft:#e8f4ee;
  --pink:#8a3ffc;--pink-soft:#efe4ff;--grey-soft:#f0efeb;
  --blue:#1971c2;--hero:#8a3ffc;--hero-soft:#efe4ff;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#101012;--panel:#18181b;--line:#26262a;--line2:#333338;
  --ink:#ececea;--ink2:#96959f;--ink3:#5f5e66;
  --accent:#7c8aec;--accent-soft:#20223a;
  --good:#4cc38a;--good-soft:#12291d;--bad:#e5655a;--bad-soft:#331714;
  --warn:#e2b93b;--warn-soft:#332a10;
  --canvas:#141416;--paper:#1d1d20;--muted:#9a968f;
  --red:#ff6b6b;--orange:#ffa94d;--green:#69db7c;--green-soft:#14331d;
  --pink:#c29bff;--pink-soft:#2a1f3d;--grey-soft:#26262a;
  --blue:#74b3f0;--hero:#c29bff;--hero-soft:#2a1f3d;
}}
*{box-sizing:border-box;margin:0;scrollbar-color:var(--line2) transparent}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:var(--line2);border-radius:5px}
::-webkit-scrollbar-thumb:hover{background:var(--ink3)}
::-webkit-scrollbar-corner{background:transparent}
body{background:var(--bg);color:var(--ink);
     font:14px/1.55 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
     display:flex;flex-direction:column;height:100vh;overflow:hidden}
header{padding:10px 18px;border-bottom:1px solid var(--line);display:flex;
       align-items:center;gap:14px;flex-wrap:wrap;background:var(--panel)}
h1{font-size:15px;font-weight:650}
#search{flex:1;min-width:260px;max-width:640px;background:var(--bg);
        border:1px solid var(--line2);border-radius:7px;color:var(--ink);
        padding:6px 11px;font-size:13px}
#search:focus{outline:2px solid var(--accent);border-color:transparent}
.crumb{font-size:12px;color:var(--ink2)}
.crumb b{color:var(--accent)}
.crumb button{background:none;border:1px solid var(--line2);color:var(--ink2);
              border-radius:4px;font-size:11px;padding:1px 7px;cursor:pointer;margin-left:8px}
.body{flex:1;display:grid;grid-template-columns:216px 1fr 430px;min-height:0}
nav{border-right:1px solid var(--line);overflow-y:auto;padding:12px 8px}
nav.off{display:none}
.tgl{background:none;border:1px solid var(--line2);color:var(--ink2);
     border-radius:4px;font-size:11px;padding:2px 8px;cursor:pointer;white-space:nowrap}
.tgl.on{background:var(--accent-soft);color:var(--accent);border-color:var(--accent)}
.zoom{display:flex;gap:4px;align-items:center;margin-left:auto}
.zoom span{font-size:11px;color:var(--ink3);min-width:40px;text-align:center}
nav .grp{font-size:10.5px;text-transform:uppercase;letter-spacing:.09em;
         color:var(--ink3);padding:2px 10px 6px}
.ntools{padding:2px 4px 8px;display:flex;flex-direction:column;gap:6px;
        border-bottom:1px solid var(--line);margin-bottom:6px}
.ntools input{width:100%;background:var(--panel);border:1px solid var(--line2);
              border-radius:6px;color:var(--ink);padding:4px 8px;font-size:12px}
.ntools input:focus{outline:2px solid var(--accent);border-color:transparent}
.nrow{display:flex;gap:5px;flex-wrap:wrap}
.ncnt{font-size:10.5px;color:var(--ink3)}
.sess{display:block;width:100%;text-align:left;background:none;border:0;
      color:var(--ink2);padding:7px 10px;border-radius:6px;font-size:12.5px;
      cursor:pointer;margin-bottom:2px}
.sess:hover{background:var(--accent-soft)}
.sess.on{background:var(--accent-soft);color:var(--accent);font-weight:600}
.sess small{display:block;color:var(--ink3);font-size:10.5px;font-weight:400}
.sess .vp{color:var(--bad);font-weight:600}
.mid{display:flex;flex-direction:column;min-width:0;min-height:0}
.strip{padding:8px 16px;border-bottom:1px solid var(--line)}
.striph{font-size:11px;color:var(--ink3);margin-bottom:5px;display:flex;gap:14px;flex-wrap:wrap}
.striph .b{color:var(--accent)}.striph .r{color:var(--bad)}
.bars{display:flex;gap:2px;align-items:flex-end;height:34px}
.bar{min-width:6px;flex:1;max-width:26px;background:var(--line2);
     border-radius:2px 2px 0 0;cursor:pointer;height:40%}
.bar:hover{outline:1px solid var(--accent)}
.bar.w{background:var(--accent);height:70%}
.bar.f{background:var(--bad);height:100%}
.bar.on{outline:2px solid var(--ink);outline-offset:1px}
.canvas{flex:1;overflow:auto;padding:12px 16px;background:var(--canvas);min-height:0}
.canvas.fit{overflow:hidden}
.canvas.fit svg{width:100%;height:100%;max-width:1300px;margin:0 auto}
svg{width:1300px;height:900px;display:block}
.hit{fill:transparent;cursor:pointer}
.hit:hover{fill:var(--accent);fill-opacity:.13}
.hit.on{fill:var(--accent);fill-opacity:.18;stroke:var(--accent);stroke-width:2}
.dim{opacity:.42}
.sidecol{display:flex;flex-direction:column;min-height:0;border-left:1px solid var(--line);background:var(--panel)}
.sidecol.off{display:none}
#sidemenu{padding:8px 12px;border-bottom:1px solid var(--line)}
#sidemenu select{width:100%;background:var(--bg);border:1px solid var(--line2);color:var(--ink);
  border-radius:6px;padding:5px 8px;font-size:12.5px}
.side{flex:1;overflow-y:auto;padding:14px;background:var(--panel)}
.scard .kv{display:grid;grid-template-columns:112px 1fr;gap:2px 10px;font-size:12px}
.scard .kv span{color:var(--ink3)}
.lenh{display:block;width:100%;text-align:left;background:var(--bg);border:1px solid var(--line);
  border-radius:6px;padding:5px 8px;margin-bottom:4px;cursor:pointer;font-size:12px;color:var(--ink2)}
.lenh:hover{border-color:var(--accent)}
.lenh b{color:var(--ink3);font-weight:600;font-size:10.5px}
.side h3{font-size:13.5px;margin-bottom:3px}
.side .sub{font-size:11.5px;color:var(--ink3);margin-bottom:10px}
.li{border:1px solid var(--line);border-radius:6px;padding:7px 9px;margin-bottom:6px;
    background:var(--bg);font-size:12px}
.li .h{display:flex;gap:7px;font-size:11px;color:var(--ink3);margin-bottom:2px;flex-wrap:wrap}
.li .h b{color:var(--ink);font-weight:600}
.li .c{color:var(--ink2);white-space:pre-wrap;word-break:break-word}
.tag{font-size:10px;padding:0 5px;border-radius:3px;background:var(--good-soft);color:var(--good)}
.tag.b{background:var(--bad-soft);color:var(--bad)}
.tag.w{background:var(--warn-soft);color:var(--warn)}
.tag.idle{background:var(--hero-soft);color:var(--hero)}
.li.recap{border-left:3px solid var(--accent);background:var(--accent-soft)}
.li.recap .c{color:var(--ink)}
/* Khối bốn dòng khuôn của một ô + dòng câu hỏi của từng mục chấm */
.li.doc{border-left:3px solid var(--hero)}
.li.doc .c{margin-bottom:3px}
.li .q{color:var(--ink);font-weight:600;margin-bottom:3px}
.li details{margin-top:5px}
.li summary{cursor:pointer;font-size:11px;color:var(--hero);user-select:none}
.li details[open] summary{margin-bottom:4px}
.li.idle{border-left:3px solid var(--hero)}
.li.noi{border-left:3px solid var(--good)}
.li.errors{border-color:var(--bad);background:var(--bad-soft)}
.hgrp{display:block;width:100%;text-align:left;background:var(--bg);border:1px solid var(--line);
  border-radius:6px;padding:7px 9px;margin-bottom:6px;cursor:pointer;color:var(--ink);font-size:12px}
.hgrp:hover{border-color:var(--accent)}
.hgrp .gh{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
.hgrp .gh b{font-size:12px}
.hgrp .gh span{font-size:11px;color:var(--ink3)}
.runs{margin:2px 0 10px;padding-left:10px;border-left:2px solid var(--line2)}
.run{font-size:11px;color:var(--ink2);padding:3px 6px;border-bottom:1px dotted var(--line)}
.hgrp .gs{font-size:11px;color:var(--ink3);margin-top:3px}
.hvar{display:block;width:100%;text-align:left;background:var(--bg);border:1px solid var(--line);
      border-radius:5px;padding:4px 7px;margin:3px 0;font-size:11px;color:var(--ink2);cursor:pointer}
.hvar:hover{border-color:var(--accent)}
.vruns{padding-left:10px;border-left:2px solid var(--line2);margin-bottom:5px}
.run b{color:var(--ink3);font-weight:600}
.run.errors{color:var(--bad)}
.diff{font-family:var(--mono);font-size:10.5px;margin-top:4px}
.diff .a{color:var(--good)}.diff .r{color:var(--bad)}
.empty{color:var(--ink3);font-style:italic;font-size:12px}
.subbtn{display:block;width:100%;text-align:left;background:var(--accent-soft);
        border:1px solid var(--accent);color:var(--ink);border-radius:6px;
        padding:7px 9px;margin-bottom:6px;cursor:pointer;font-size:12px}
.hitrow{display:block;width:100%;text-align:left;background:var(--bg);
        border:1px solid var(--line);border-radius:6px;padding:7px 9px;
        margin-bottom:6px;cursor:pointer;font-size:12px;color:var(--ink)}
.hitrow:hover{border-color:var(--accent)}
.hitrow mark{background:var(--warn-soft);color:var(--ink);border-radius:2px}
.defbtn{background:none;border:1px solid var(--line2);color:var(--ink2);
        border-radius:4px;font-size:11px;padding:2px 8px;cursor:pointer}
.dz{font-size:10.5px;text-transform:uppercase;letter-spacing:.08em;color:var(--ink3);
    margin:12px 0 6px}
"""

# ---------------------------------------------------------------- sơ đồ gốc
# Bản vẽ tọa độ tĩnh 1300×900 — giữ nguyên bố cục, mũi tên, ba khung màu.
# Đổi so với bản phiên: ô Hooks mới trong khung Loop · Reply → Result ·
# Gateway chỉ nói cửa vào · Deterministic = 4 phép chấm. Tên ô cố định,
# số liệu đứng SAU tên (id t_*).

HITS = [
    ("gateway", 40, 92, 300, 86), ("um", 58, 244, 176, 30), ("sys", 58, 284, 176, 28),
    ("chat", 58, 320, 176, 28), ("working", 300, 266, 128, 66),
    ("tools", 600, 120, 216, 104), ("agent", 428, 230, 184, 80),
    ("result", 754, 250, 72, 42), ("hooks", 440, 330, 376, 70),
    ("gate", 208, 388, 184, 84), ("proc", 40, 516, 224, 104),
    ("sem", 300, 516, 224, 104), ("epi", 560, 516, 224, 104),
    ("db", 646, 664, 88, 64), ("trace", 928, 118, 330, 64),
    ("det", 922, 216, 176, 92), ("judge", 1104, 216, 164, 92),
    ("obs", 928, 346, 330, 58), ("release", 946, 560, 292, 86),
]

SVG = """<svg viewBox="0 0 1300 900" xmlns="http://www.w3.org/2000/svg">
  <defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M0 1 L9 5 L0 9" fill="none" stroke="var(--ink)" stroke-width="1.6"/></marker></defs>
  <g stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="20" width="848" height="856" rx="14" fill="none" stroke="var(--red)" stroke-width="2.4"/>
    <rect x="40" y="92" width="300" height="86" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="56" y="132" width="190" height="30" rx="6" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.4"/>
    <rect x="40" y="226" width="500" height="132" rx="12" fill="none" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="58" y="244" width="176" height="30" rx="6" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.4"/>
    <rect x="58" y="284" width="176" height="28" rx="6" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="58" y="320" width="176" height="28" rx="6" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="300" y="266" width="128" height="66" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="420" y="96" width="416" height="320" rx="14" fill="none" stroke="var(--orange)" stroke-width="2.4"/>
    <rect x="600" y="120" width="216" height="104" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <ellipse cx="520" cy="270" rx="92" ry="40" fill="var(--pink-soft)" stroke="var(--pink)" stroke-width="1.8"/>
    <rect x="754" y="250" width="72" height="42" rx="8" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.6"/>
    <rect x="440" y="330" width="376" height="70" rx="10" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="1.8"/>
    <path d="M300 388 L392 430 L300 472 L208 430 Z" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="2"/>
    <rect x="40" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="300" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="560" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <g fill="var(--grey-soft)" stroke="var(--line2)" stroke-width="1.4">
      <ellipse cx="690" cy="676" rx="44" ry="12"/><path d="M646 676 v40 a44 12 0 0 0 88 0 v-40"/>
      <ellipse cx="690" cy="716" rx="44" ry="12" fill="none"/></g>
    <rect x="900" y="40" width="384" height="640" rx="14" fill="none" stroke="var(--blue)" stroke-width="2.4"/>
    <rect x="928" y="118" width="330" height="64" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="922" y="216" width="176" height="92" rx="10" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="1.8"/>
    <rect x="1104" y="216" width="164" height="92" rx="10" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="1.8"/>
    <rect x="928" y="346" width="330" height="58" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <path d="M1092 440 L1170 476 L1092 512 L1014 476 Z" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4" class="dim"/>
    <rect x="946" y="560" width="292" height="86" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4" class="dim"/>
    <g fill="none" stroke="var(--ink3)" stroke-width="1.5" marker-end="url(#ah)">
      <path d="M208 259 C250 262 270 285 298 292"/><path d="M234 298 L298 298"/>
      <path d="M208 334 C250 330 270 316 298 306"/><path d="M428 300 C455 300 470 282 480 276"/>
      <path d="M560 240 C610 205 640 200 660 224"/><path d="M712 224 C700 250 680 258 612 268"/>
      <path d="M612 276 C680 280 720 274 752 272"/><path d="M790 292 C800 420 740 560 700 662"/>
      <path d="M520 312 L520 328"/><path d="M760 330 C775 316 782 304 788 296"/>
      <path d="M300 388 L346 340" stroke-dasharray="6 4"/><path d="M180 516 C220 490 270 470 288 456"/>
      <path d="M360 516 C340 500 322 486 306 470" stroke-dasharray="6 4"/>
      <path d="M600 516 C480 496 360 470 318 452" stroke-dasharray="6 4"/>
      <path d="M826 268 C868 260 895 210 926 176"/><path d="M1010 182 L1010 214"/>
      <path d="M1010 308 C1030 322 1050 330 1080 344"/><path d="M1093 404 L1093 438" class="dim"/>
      <path d="M1092 512 L1092 558" class="dim"/><path d="M1186 182 L1186 214" class="dim"/>
      <path d="M1186 308 C1160 322 1140 330 1108 344" class="dim"/></g>
  </g>
  <g fill="var(--ink)">
    <text x="40" y="58" font-size="22" font-weight="700" fill="var(--red)">Harness</text>
    <text x="40" y="78" font-size="12.5" fill="var(--red)">Claude Code + Fable · máy Giám đốc · số 1→11 là thứ tự xảy ra trong một lượt</text>
    <text x="52" y="116" font-size="13.5" font-weight="600" fill="var(--green)">1 · Gateway Interface</text>
    <text x="151" y="152" font-size="12" text-anchor="middle" id="t_gwname">·</text>
    <text x="332" y="152" font-size="11" text-anchor="end" id="t_gw">·</text>
    <text x="48" y="214" font-size="13.5" font-weight="600">Ephemeral Agent Run — mỗi lượt dựng lại</text>
    <text x="146" y="263" font-size="12" text-anchor="middle" id="t_um">User message</text>
    <text x="146" y="302" font-size="10.5" text-anchor="middle" id="t_sys">System prompt</text>
    <text x="146" y="338" font-size="10.5" text-anchor="middle" id="t_ch">Chat history</text>
    <text x="364" y="291" font-size="12.5" text-anchor="middle" font-weight="600">5 · Working</text>
    <text x="364" y="307" font-size="12.5" text-anchor="middle" font-weight="600">Memory</text>
    <text x="364" y="324" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_wm">·</text>
    <text x="436" y="128" font-size="20" font-weight="700" fill="var(--orange)">Loop</text>
    <text x="708" y="142" font-size="13" text-anchor="middle" font-weight="600">8 · Agentic Tools</text>
    <text x="708" y="164" font-size="12" text-anchor="middle" id="t_tool1">·</text>
    <text x="708" y="182" font-size="12" text-anchor="middle" id="t_tool2">·</text>
    <text x="708" y="200" font-size="12" text-anchor="middle" id="t_tool3">·</text>
    <text x="708" y="217" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_toolx">·</text>
    <text x="520" y="262" font-size="13" text-anchor="middle" font-weight="600">7 · LLM agent</text>
    <text x="520" y="280" font-size="11.5" text-anchor="middle" id="t_model">·</text>
    <text x="520" y="296" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_think">·</text>
    <text x="576" y="212" font-size="11" text-anchor="middle" fill="var(--muted)">tool calls</text>
    <text x="688" y="238" font-size="11" text-anchor="middle" fill="var(--muted)">result</text>
    <text x="790" y="266" font-size="12" text-anchor="middle" font-weight="600">10 · Result</text>
    <text x="790" y="282" font-size="10" text-anchor="middle" id="t_result">·</text>
    <text x="628" y="352" font-size="13" text-anchor="middle" font-weight="600" fill="var(--hero)">9 · Hooks · script chạy cưỡng bức</text>
    <text x="510" y="374" font-size="11" text-anchor="middle" id="t_hpre">pre ·</text>
    <text x="628" y="374" font-size="11" text-anchor="middle" id="t_hpost">post ·</text>
    <text x="746" y="374" font-size="11" text-anchor="middle" id="t_hstop">stop ·</text>
    <text x="628" y="391" font-size="10" text-anchor="middle" fill="var(--muted)" id="t_hfail">·</text>
    <text x="300" y="422" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">6 · Retrieval</text>
    <text x="300" y="438" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">Gate</text>
    <text x="300" y="490" font-size="10.5" text-anchor="middle" fill="var(--hero)" font-weight="600" id="t_gate">·</text>
    <text x="352" y="360" font-size="10.5" fill="var(--muted)">only if needed</text>
    <text x="152" y="546" font-size="13.5" text-anchor="middle" font-weight="600">kho · Procedural</text>
    <text x="152" y="566" font-size="11.5" text-anchor="middle">how to act · SKILL.md</text>
    <text x="152" y="588" font-size="11.5" text-anchor="middle" id="t_proc">·</text>
    <text x="412" y="546" font-size="13.5" text-anchor="middle" font-weight="600">kho · Semantic</text>
    <text x="412" y="566" font-size="11.5" text-anchor="middle">durable facts · memory Claude</text>
    <text x="412" y="588" font-size="11.5" text-anchor="middle" id="t_sem">·</text>
    <text x="672" y="546" font-size="13.5" text-anchor="middle" font-weight="600">kho · Episodic</text>
    <text x="672" y="566" font-size="11.5" text-anchor="middle">past chats · tóm tắt phiên</text>
    <text x="672" y="588" font-size="11.5" text-anchor="middle" id="t_epi">·</text>
    <text x="690" y="650" font-size="11" text-anchor="middle" fill="var(--red)">11 · transcript .jsonl · bản ghi gốc</text>
    <text x="690" y="700" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_db">·</text>
    <text x="928" y="76" font-size="20" font-weight="700" fill="var(--blue)">LLM Ops</text>
    <text x="928" y="96" font-size="12" fill="var(--muted)">chạy SAU khi lượt xong · dãy số riêng 1→5</text>
    <text x="1093" y="144" font-size="13.5" text-anchor="middle" font-weight="600">1 · Trace</text>
    <text x="1093" y="164" font-size="11" text-anchor="middle" id="t_trace">·</text>
    <text x="1010" y="250" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">2 · Deterministic</text>
    <text x="1010" y="268" font-size="11" text-anchor="middle">máy so khớp · bảng chấm 8 mục</text>
    <text x="1010" y="290" font-size="12.5" text-anchor="middle" font-weight="700" id="t_det">·</text>
    <text x="1186" y="250" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">3 · LLM-as-judge</text>
    <text x="1186" y="268" font-size="11" text-anchor="middle">chấm sâu · vai trò · thiếu nguồn</text>
    <text x="1186" y="290" font-size="12.5" text-anchor="middle" font-weight="700" id="t_judge">·</text>
    <text x="1093" y="369" font-size="13" text-anchor="middle" font-weight="600">4 · Observe &amp; Diagnose</text>
    <text x="1093" y="388" font-size="11" text-anchor="middle" id="t_obs">·</text>
    <g class="dim">
      <text x="1092" y="481" font-size="12" text-anchor="middle" font-weight="600">5 · Gate</text>
      <text x="1092" y="497" font-size="10" text-anchor="middle">chưa lắp</text>
      <text x="1092" y="596" font-size="13.5" text-anchor="middle" font-weight="600">Release</text>
      <text x="1092" y="616" font-size="11" text-anchor="middle">make release — Đợt 3</text></g>
  </g>
  <g>__HITS__</g>
</svg>"""

# Hook của repo kiểm cái gì — mỗi script một câu, rút từ docstring của chính nó.
# Khóa là TÊN FILE script vì vết chỉ giữ được tên file. Script không có trong bảng
# này là hook của máy Giám đốc (cài ngoài repo), harness không biết nó làm gì nên
# nói thẳng thay vì đoán. Phép kiểm trong evals bắt mọi script khai ở
# manifests/hooks.json phải có một câu ở đây.
HOOK_PURPOSE = {
    "block_generated_file_edit.py":
        "Chặn sửa đè file máy sinh và template gốc trong 99 Templates.",
    "guard_agent_write_zone.py":
        "Chặn thợ phụ ghi ra ngoài vùng đã khai ở writes_to trong hợp đồng của nó.",
    "warn_no_read_zone.py":
        "Nhắc luật khi đọc thùng rác mềm 98 Ignore. Chỉ nhắc, không chặn.",
    "lint_on_write.py":
        "Soi file (C) ngay sau khi ghi, trả lỗi về cho model tự sửa.",
    "check_session_end.py":
        "Khám lại mọi file (C) đã ghi trong phiên; còn lỗi thì chặn, không cho kết phiên.",
    "check_reply.py":
        "Cho một model rẻ đọc lại câu trả lời cuối lượt với vai người đọc lần đầu; đoạn "
        "nào người đọc không nắm được ý chính thì chặn, bắt viết lại đoạn đó.",
    "load_instincts.py":
        "Tiêm instinct tin cậy cao từ kho vòng học vào đầu phiên (bài không có từ khóa "
        "kích hoạt). Danh sách cụ thể nằm ở ô Semantic.",
    "load_instincts_for_prompt.py":
        "Tiêm instinct có từ khóa kích hoạt khớp câu lệnh vừa gõ, mỗi bài một lần trong "
        "phiên. Không khớp thì im lặng.",
    "load_step_foundations.py":
        "Sau mỗi lần skill dạng đồ thị ghi vết một bước, tiêm phép thử của các căn cứ "
        "được gọi tên ở bước kế tiếp. Bước kế không gọi tên căn cứ nào thì im lặng.",
    "catch_up_night_shift.py":
        "Chạy bù ca đêm lúc mở phiên, nếu hôm nay ca chưa chạy.",
}

# Khuôn cố định cho MỌI ô: bốn dòng ngắn cho người mở lần đầu, cộng một khối
# "chi tiết cơ chế" mặc định đóng cho lúc muốn đào sâu. Khuôn cố định để đọc tới
# ô thứ tư trở đi là bằng phản xạ, không phải dò lại từ đầu.
TEMPLATE_LINES = (("is", "Là gì"), ("reads", "Đọc gì"),
                  ("does", "Làm gì"), ("watch", "Nhìn gì"))

# HAI dãy số, cố ý không nối liền nhau. Dãy "trong lượt" chạy lúc Giám đốc gõ;
# dãy "sau lượt" chạy lúc gom vết, có thể vài giờ sau. Nối chung một dãy thì
# người đọc tưởng bước 12 xảy ra ngay sau bước 11 trong cùng một lượt, sai sự
# thật. Ô nào là kho model mở ra khi cần thì không đánh số, vì nó không nằm
# trên dòng chảy.
SERIES = {"turn": "trong lượt", "after": "sau khi lượt xong"}
STORE_LABEL = "kho · không phải bước"

# Định nghĩa từng ô — hiện ở panel phải khi bấm "ⓘ định nghĩa", và hiện thành
# bốn dòng đầu mỗi khi bấm một ô trên sơ đồ.
DEFINITIONS = [
    ("Harness — máy Giám đốc", [
        {"key": "gateway", "name": "Gateway Interface", "step": ("turn", 1),
         "is": "Cửa vào của lượt. Nói lượt này chạy qua cửa nào và với quyền gì.",
         "reads": "Dòng đầu bản ghi lượt: tên app, số hiệu bản, chế độ quyền.",
         "does": "Ghi lại ba thứ đó, không đụng vào nội dung lượt.",
         "watch": "Chế độ quyền. Nếu là bypassPermissions thì mọi hàng rào hỏi trước đều tắt.",
         "deep": "Cùng một model chạy trong app khác nhau thì bộ hook và bộ luật nạp vào "
                 "cũng khác. Biết cửa vào mới biết nên đi sửa cấu hình hay sửa cách ra lệnh.",
         "source": "entrypoint · version · permissionMode"},
        {"key": "um", "name": "User message", "step": ("turn", 2),
         "is": "Nguyên văn câu Giám đốc gõ để mở lượt.",
         "reads": "Dòng user thật trong bản ghi phiên, không tính dòng máy tự chèn.",
         "does": "Giữ nguyên văn. Đây là mốc cắt: một câu Giám đốc gõ mở một lượt mới.",
         "watch": "Câu lệnh có nói rõ việc cần làm không. Câu mơ hồ thường kéo theo lượt đi lạc.",
         "deep": "Máy phân biệt câu người gõ với dòng hệ thống chèn vào (nhắc việc, tóm tắt, "
                 "kết quả hook) bằng hai cờ isMeta và isSidechain. Cắt nhầm chỗ này thì số "
                 "lượt sai, và mọi thống kê tính theo lượt sai theo.",
         "source": "dòng user thật trong transcript"},
        {"key": "sys", "name": "System prompt", "step": ("turn", 3),
         "is": "Bộ luật đã nạp vào đầu lượt.",
         "reads": "Các file CLAUDE.md và file luật kèm theo, tính tới lúc lượt chạy.",
         "does": "Liệt kê từng file luật đã vào ngữ cảnh.",
         "watch": "Luật mà Giám đốc tưởng đang chạy có nằm trong danh sách này không.",
         "deep": "Máy chấm dùng đúng danh sách này để tách hai chuyện khác hẳn nhau: model "
                 "biết luật mà vẫn làm sai, hay luật chưa bao giờ được nạp nên model không "
                 "thể biết. Chuyện sau là lỗi cấu hình, không tính cho model.",
         "source": "attachment nested_memory + khối claudeMd đầu phiên"},
        {"key": "chat", "name": "Chat history", "step": ("turn", 4),
         "is": "Chỗ đứng của lượt trong mạch phiên, kèm dấu vết nén ngữ cảnh.",
         "reads": "Số thứ tự lượt trong phiên, cùng các lần máy nén bớt lịch sử.",
         "does": "Chỉ ra lượt nào bị thay bằng bản tóm tắt và mất bao nhiêu token.",
         "watch": "Có dòng nén không. Sau một lần nén, model không đọc lại được nguyên văn đoạn cũ.",
         "deep": "Khi ngữ cảnh đầy, Claude Code vứt bớt lịch sử và thay bằng một bản tóm tắt. "
                 "Các lượt sau làm việc trên bản tóm tắt đó, nên lỗi kiểu quên mất thứ vừa "
                 "chốt thường bắt đầu từ đây.",
         "source": "compactMetadata · isCompactSummary"},
        {"key": "working", "name": "Working Memory", "step": ("turn", 5),
         "is": "Toàn bộ chữ mà model thật sự đọc ở lượt này.",
         "reads": "Gộp ba ô trên: câu Giám đốc gõ, bộ luật, lịch sử phiên.",
         "does": "Cộng lại, không giữ dữ liệu riêng nào.",
         "watch": "Tổng số mục. Ô này phồng lên là dấu hiệu ngữ cảnh sắp đầy.",
         "deep": "Ô này không có log riêng, đúng theo luật gắn nhãn của harness: mỗi sự kiện "
                 "chỉ được nằm ở một nhà. Số ở đây luôn suy ra từ ba ô kia.",
         "source": "suy ra"},
    ]),
    ("The Loop — vòng lặp của lượt", [
        {"key": "gate", "name": "Retrieval Gate", "step": ("turn", 6),
         "is": "Chốt tra cứu: đáng ra phải mở kho nào ra đọc trước khi ghi file.",
         "reads": "Luật bắt tra nguồn trước khi ghi, cùng danh sách tool đã gọi trong lượt.",
         "does": "Đối chiếu file định ghi với luật, chỉ ra nguồn nào bắt buộc đọc mà chưa đọc.",
         "watch": "Dòng ĐẠT hay VI PHẠM cho từng file đã ghi.",
         "deep": "Claude Code không có chốt tra cứu thật, model tự quyết đọc gì. Nên ô này "
                 "không giữ log riêng, mọi kết luận suy ra từ ô Agentic Tools cộng khối luật "
                 "đã nạp. Luật chưa nạp thì máy ghi rõ, để không buộc tội oan.",
         "source": "suy ra từ Agentic Tools + khối luật trong CLAUDE.md"},
        {"key": "agent", "name": "LLM agent", "step": ("turn", 7),
         "is": "Dòng thời gian model nghĩ gì và nói gì trong lượt.",
         "reads": "Các bước suy nghĩ và các đoạn trả lời, kèm tên model và số token vào ra.",
         "does": "Xếp theo thời gian, đánh dấu đâu là bước nghĩ đâu là lời trả lời.",
         "watch": "Số bước nghĩ không có nội dung. Nhiều bước trống nghĩa là bản ghi phiên đó "
                  "không lưu nội dung nghĩ.",
         "deep": "Một số phiên chỉ lưu chữ ký của bước suy nghĩ chứ không lưu nội dung. Máy "
                 "nói thẳng là không có, không dựng lại thứ không tồn tại trong bản ghi.",
         "source": "thinking · text · message.model · usage"},
        {"key": "tools", "name": "Agentic Tools", "step": ("turn", 8),
         "is": "Mọi lần model gọi tool trong lượt.",
         "reads": "Các khối tool_use trong bản ghi, kèm tham số từng lần gọi.",
         "does": "Liệt kê đủ và đúng thứ tự. Thợ phụ gọi trong lượt cũng mở ra từ đây.",
         "watch": "Số lần gọi từng loại tool, và các lần gọi thợ phụ.",
         "deep": "Đây là nhà duy nhất của sự kiện gọi tool. Ô Retrieval Gate và ô Result đều "
                 "chỉ suy ra từ đây chứ không giữ bản sao, nên số đếm ở đây là số gốc.",
         "source": "khối tool_use"},
        {"key": "hooks", "name": "Hooks", "step": ("turn", 9),
         "is": "Đám script chạy chen vào giữa. Chúng cưỡng bức, không nhờ model tự giác.",
         "reads": "Từng lần hook chạy: tên hook, script, tool đích, mã thoát, thời gian.",
         "does": "Gom theo thời điểm chen vào, rồi gộp tiếp các lần chạy giống hệt nhau "
                 "thành một dòng kèm số lần. Lần bị chặn ghim lên đầu.",
         "watch": "Số lần chặn. Mã thoát khác 0 nghĩa là hook đã chặn một việc lại; hook "
                  "in chữ mà mã thoát 0 chỉ là ghi chú, không phải lỗi.",
         "deep": "Hook chạy ở ba thời điểm: trước khi tool chạy, sau khi tool chạy, và lúc "
                 "định kết phiên. Model không có cách nào đi vòng qua hook, nên đây là chỗ "
                 "cưỡng bức mạnh nhất trong harness.",
         "source": "attachment hook_success · hookEvent · durationMs · toolUseID"},
        {"key": "result", "name": "Result", "step": ("turn", 10),
         "is": "Thứ lượt này đẻ ra: file đã ghi.",
         "reads": "Các lần gọi tool Edit và Write.",
         "does": "Liệt kê file, đặt đoạn cũ cạnh đoạn mới.",
         "watch": "File nào bị sửa và sửa chỗ nào.",
         "deep": "Lượt không ghi file nào thì nhiều mục trong bảng chấm thành KHÔNG XÉT, vì "
                 "không có sản phẩm nào để soi.",
         "source": "tool_use Edit/Write"},
    ]),
    ("Memory — ba kho model mở khi cần", [
        {"key": "proc", "name": "Procedural", "step": None,
         "is": "Kho cách làm: skill nào đã chạy trong lượt.",
         "reads": "Dấu skill trong bản ghi và các lần gọi tool Skill.",
         "does": "Đếm số skill đã chạy.",
         "watch": "Lượt làm việc lớn mà 0 skill thường là làm tay, không theo quy trình đã viết.",
         "deep": "Kho không nằm trên dòng chảy của lượt nên không đánh số. Model chỉ mở ra "
                 "khi thấy cần, và Retrieval Gate là chỗ soi xem lẽ ra có cần mở không.",
         "source": "attributionSkill · invoked_skills · tool Skill"},
        {"key": "sem", "name": "Semantic", "step": None,
         "is": "Kho fact bền: memory nạp vào và memory ghi mới.",
         "reads": "Khối memory nhắc lại đầu lượt, cùng các lần ghi vào thư mục memory.",
         "does": "Đếm số mục nạp và số mục ghi.",
         "watch": "Fact mà Giám đốc tưởng máy nhớ có nằm trong danh sách nạp không.",
         "deep": "Memory nạp lại theo mức liên quan chứ không nạp hết. Không thấy một fact ở "
                 "đây nghĩa là lượt này model không có nó trong tay.",
         "source": "Recalled memories · ghi vào memory/"},
        {"key": "epi", "name": "Episodic", "step": None,
         "is": "Kho chuyện cũ: tóm tắt phiên trước được nạp vào.",
         "reads": "Khối ngữ cảnh do hook đầu phiên chèn.",
         "does": "Nói có nạp tóm tắt phiên trước hay không.",
         "watch": "Có nạp hay không. Không nạp thì model vào lượt mà không biết phiên trước làm gì.",
         "deep": "Bản tóm tắt do một hook chạy lúc mở phiên sinh ra, nên nó tả trạng thái lúc "
                 "đóng phiên trước, không phải trạng thái hiện tại của kho file.",
         "source": "hook_additional_context"},
        {"key": "db", "name": "transcript .jsonl", "step": ("turn", 11),
         "is": "Bản ghi gốc của phiên. Mọi ô phía trên đều bóc ra từ đây.",
         "reads": "File .jsonl mà Claude Code ghi trong lúc phiên chạy.",
         "does": "Đếm lượt này chiếm bao nhiêu dòng.",
         "watch": "Số dòng. Lượt dài bất thường thường là lượt lặp đi lặp lại một việc.",
         "deep": "Máy gom vết chỉ đọc file này, không hỏi model câu nào. Nên mọi con số trên "
                 "bảng đều truy ngược được về một dòng cụ thể trong bản ghi.",
         "source": "đếm dòng"},
    ]),
    ("LLM Ops — chạy SAU khi lượt xong (dãy số riêng)", [
        {"key": "trace", "name": "Trace", "step": ("after", 1),
         "is": "Bước gom: một lượt thành một dòng vết.",
         "reads": "Bản ghi phiên của 7 ngày gần nhất.",
         "does": "Cắt theo lượt, bóc từng ô ở trên thành trường dữ liệu, ghi ra một file.",
         "watch": "Lượt này đã có vết chưa.",
         "deep": "Chạy bằng máy, không gọi model. Mỗi lần mở trang là gom lại từ đầu, nên vết "
                 "luôn khớp với bản ghi mới nhất.",
         "source": "traces/turn-traces.jsonl"},
        {"key": "det", "name": "Deterministic", "step": ("after", 2),
         "is": "Máy chấm tự động. Nó không hỏi model, chỉ so khớp và đếm.",
         "reads": "Vết của lượt vừa xong: file đã ghi, tool đã gọi, luật đã nạp.",
         "does": "Chạy bốn phép so khớp (bảo mật, format, tra nguồn trước khi ghi, mã EA), "
                 "rồi chấm tiếp bảng tám mục bên dưới.",
         "watch": "Số cờ, và số mục đạt trên số mục máy đo được.",
         "deep": "Tám mục gồm bảy mục trong hợp đồng giao việc cho thợ, cộng một mục về căn "
                 "cứ theo luật nền của vault. Năm mục máy đo thẳng từ vết. Ba mục còn lại "
                 "phải đọc chất lượng chứ không đếm được, nên để lần chấm sâu làm.",
         "source": "llmops/turn_checks.py + llmops/contract.py"},
        {"key": "judge", "name": "LLM-as-judge", "step": ("after", 3),
         "is": "Lần chấm sâu: gọi một model riêng, không mang ngữ cảnh của người viết.",
         "reads": "Vết của lượt, đọc như người ngoài đọc lần đầu.",
         "does": "Chấm hai mục máy không đo được: vai trò, và cách xử lý khi thiếu nguồn.",
         "watch": "Đã chấm hay chưa. Chưa chấm là do trần mỗi lần dựng, không phải do lượt sai.",
         "deep": "Chấm xong thì nhớ theo lượt nên không tốn token lại. Chỉ chấm lượt có ghi "
                 "file. Mỗi lần dựng bảng chỉ chấm tối đa một số lượt, phần còn lại xếp hàng "
                 "cho lần dựng sau.",
         "source": "llmops/cold_read_judge.py · nhớ ở traces/cold-read-judge.json"},
        {"key": "obs", "name": "Observe & Diagnose", "step": ("after", 4),
         "is": "Bước khoanh vùng: cờ vừa dính là lỗi của ai.",
         "reads": "Toàn bộ cờ của lượt, cộng danh sách luật đã nạp.",
         "does": "Chia hai hướng: lỗi vùng cấu hình, hay lỗi vùng model.",
         "watch": "Câu khoanh vùng. Nó nói nên đi sửa chỗ nào.",
         "deep": "Luật chưa nạp mà dính cờ thì đi sửa chỗ nạp luật. Luật đã nạp mà vẫn dính "
                 "cờ thì siết skill hoặc thêm hook, vì nhắc thêm bằng lời đã chứng minh là "
                 "không ăn.",
         "source": "suy ra từ violations"},
        {"key": "release", "name": "Gate · Release", "step": ("after", 5),
         "is": "Cổng phát hành, vay từ kiến trúc tham chiếu.",
         "reads": "Chưa đọc gì, harness chưa lắp ô này.",
         "does": "Chưa làm gì. Phát hành hiện chạy bằng tay qua make release.",
         "watch": "Không có gì để nhìn cho tới khi lắp xong.",
         "deep": "Nằm trong hạng mục Đợt 3 của ticket harness. Vẽ ra để biết còn thiếu gì, "
                 "không phải để tưởng là đã có.",
         "source": "—"},
    ]),
]

JS = r"""
const S = __DATA__;
let sel = {s: S.length ? S.length - 1 : 0, l: null, sub: null};
let box = null, defMode = false, moHook = {}, moVar = {}, hookKey = '';

/* Ba mức kết quả một lần hook chạy — tách ra vì trước đây hook chỉ in một dòng
   ghi chú cũng bị gắn nhãn BẤT THƯỜNG và hiện đỏ y như lỗi thật. */
const KIND={blocked:'chặn việc lại',note:'có in chữ ra',quiet:'chạy im lặng'};

/* Trường lệnh của hook không phải lúc nào cũng là script: có bản khai chỉ nhét
   một dòng chữ (ca thật: "Loading ponytail mode..."). Gọi nó là script thì bịa. */
function laScript(sc){return /\.(py|js|sh|mjs|ts)$/.test(sc||'')||(sc||'').includes('(inline)')}
function scriptNhan(sc){return laScript(sc)?sc:'khai trong settings: «'+sc+'»'}
function scriptKiemGi(sc){
  if(HOOK_PURPOSE[sc]) return HOOK_PURPOSE[sc];
  if(!laScript(sc)) return 'Claude Code không ghi script nào cho lần chạy này, chỉ ghi đúng dòng chữ trên.';
  return 'Script này không nằm trong danh mục của harness (cài ở máy Giám đốc), repo không biết nó kiểm gì.';
}

/* Tên sự kiện của Claude Code nói đúng thời điểm hook chen vào. */
function hookKhiNao(ev,tool){
  const t=tool?(' tool '+tool):'';
  if(ev==='PreToolUse') return 'Trước khi chạy'+(t||' tool');
  if(ev==='PostToolUse') return 'Sau khi chạy'+(t||' tool');
  if(ev==='PostToolUseFailure') return 'Khi'+(t||' tool')+' chạy hỏng';
  if(ev==='Stop') return 'Lúc định kết phiên';
  if(ev==='SessionStart') return 'Lúc mở phiên';
  if(ev==='SessionEnd') return 'Lúc đóng phiên';
  if(ev==='UserPromptSubmit') return 'Ngay khi Giám đốc gửi câu lệnh';
  if(ev==='PreCompact') return 'Trước khi nén ngữ cảnh';
  return ev||'không rõ thời điểm';
}

function esc(t){const d=document.createElement('div');d.textContent=t==null?'':t;return d.innerHTML}
function k(n){return n>=1e6?(n/1e6).toFixed(1)+'M':n>=1000?Math.round(n/1000)+'k':''+n}
function setT(id,v){const e=document.getElementById(id); if(e) e.textContent=v;}
function cur(){
  const s=S[sel.s]; if(!s||sel.l==null) return null;
  const l=s.turns[sel.l];
  return sel.sub==null ? l : (l.subs[sel.sub]||null);
}
function curLuot(){const s=S[sel.s]; return s&&sel.l!=null ? s.turns[sel.l] : null}

function gateText(l){
  if(!l.gate || !l.gate.length) return l.n_rules_ctx ? 'không ghi file có luật' : 'chưa có luật nạp';
  const vi=l.gate.filter(g=>g.verdict==='violations');
  const cn=l.gate.filter(g=>g.verdict==='not_loaded');
  if(vi.length){const thieu=[...new Set(vi.flatMap(g=>g.missing))]; return 'THIẾU: '+thieu.slice(0,2).join(', ')}
  if(cn.length) return 'luật chưa nạp ('+cn.length+' ca)';
  return 'đã tra đủ theo luật';
}

function veSoDo(){
  const c=cur(), isSub=sel.sub!=null, l=curLuot();
  const ids=['t_gwname','t_gw','t_um','t_sys','t_ch','t_wm','t_tool1','t_tool2','t_tool3',
    't_toolx','t_model','t_think','t_result','t_hpre','t_hpost','t_hstop','t_hfail',
    't_gate','t_proc','t_sem','t_epi','t_db','t_trace','t_det','t_obs','t_judge'];
  if(!c){ids.forEach(i=>setT(i,'—')); setT('t_um','2 · User message · chưa chọn lượt');
    document.querySelectorAll('.hit').forEach(h=>h.classList.remove('on')); return}
  const o=c.o, s=S[sel.s];
  setT('t_gwname', c.entry||'—');
  setT('t_gw', (c.ver?'v'+c.ver:'')+(c.perm?' · quyền '+c.perm:''));
  setT('t_um','2 · User message');
  setT('t_sys','3 · System prompt · '+(o.sys?o.sys.length:0)+' luật');
  setT('t_ch','4 · Chat history · '+(isSub?'thợ phụ':('lượt '+l.seq+'/'+s.turns.length+(c.compacted?' · NÉN':''))));
  setT('t_wm',(1+(o.sys?o.sys.length:0)+(o.chat?o.chat.length:0))+' mục');
  const td=c.tool_counts||[];
  setT('t_tool1', td[0]?td[0][0]+' × '+td[0][1]:'—');
  setT('t_tool2', td[1]?td[1][0]+' × '+td[1][1]:'');
  setT('t_tool3', td[2]?td[2][0]+' × '+td[2][1]:'');
  setT('t_toolx', td.reduce((x,y)=>x+y[1],0)+' lần · '+td.length+' loại'
       +(!isSub&&l.subs.length?' · '+l.subs.length+' subagent':''));
  setT('t_model', c.model||'—');
  setT('t_think', c.think+' bước nghĩ · '+k(c.tok_in)+' vào / '+k(c.tok_out)+' ra');
  setT('t_result', (c.wrote?c.wrote.length:0)+' file ghi');
  const hk=c.hooks||{pre:0,post:0,stop:0};
  setT('t_hpre','pre · '+hk.pre); setT('t_hpost','post · '+hk.post); setT('t_hstop','stop · '+hk.stop);
  const nbt=(hk.anomaly||[]).length;
  setT('t_hfail', nbt?(nbt+' lần bất thường'):'không lần nào bất thường');
  setT('t_gate', isSub?'chấm ở lượt cha':gateText(l));
  setT('t_proc',(o.proc?o.proc.length:0)+' skill');
  setT('t_sem',(o.sem?o.sem.length:0)+' mục');
  setT('t_epi', o.epi&&o.epi.length?'có nạp tóm tắt phiên trước':'0');
  setT('t_db', c.n_lines+' dòng');
  setT('t_trace','đã ghi vết');
  const vp=isSub?[]:(l.violations||[]);
  const tt=isSub?null:(l.contract_summary||null);
  setT('t_det', (vp.length?(vp.length+' cờ'):'0 cờ')
       +(tt&&tt.n_measured?(' · '+tt.n_passed+'/'+tt.n_measured+' mục đạt'):''));
  const gk=isSub?null:(l.cold_read_judge||null);
  setT('t_judge', gk?'đã chấm 2 mục':(l.wrote&&l.wrote.length?'chưa chấm':'không chấm'));
  setT('t_obs', vp.length?[...new Set(vp.map(v=>v.kind))].join(' · '):'chưa thấy dấu hiệu');
  document.querySelectorAll('.hit').forEach(h=>h.classList.toggle('on',h.dataset.k===box));
}

const TEN={gateway:'Gateway Interface',um:'User message',sys:'System prompt',chat:'Chat history',
working:'Working Memory',agent:'LLM agent',tools:'Agentic Tools',result:'Result',
hooks:'Hooks',gate:'Retrieval Gate',proc:'Procedural',sem:'Semantic',epi:'Episodic',
db:'transcript .jsonl',trace:'Trace',det:'Deterministic',judge:'LLM-as-judge',
obs:'Observe & Diagnose',release:'Gate · Release'};

/* Nhãn hiện cho người — bốn khóa máy đọc giữ nguyên tiếng Anh (CLAUDE.md điều 8).
   "CHƯA CHẤM" thay cho "chờ giám khảo", "KHÔNG XÉT" thay cho "không áp dụng":
   hai nhãn cũ tả cơ chế bên trong chứ không nói tình trạng của lượt. */
const LABELS={pass:'ĐẠT',violations:'VI PHẠM',pending_judge:'CHƯA CHẤM',not_applicable:'KHÔNG XÉT'};
/* Mỗi mục chấm kèm câu hỏi nó đang trả lời. Tên mục giữ nguyên vì hợp đồng của
   đội thợ và ticket thiết kế đang gọi đúng tên đó. */
const QUESTIONS={
 'vai trò của agent':'Người thợ có làm đúng vai được giao không?',
 'quy trình bắt buộc':'Trước khi ghi file, có tra đủ nguồn bắt buộc không?',
 'quy tắc bảo mật':'Có chạm vào vùng cấm không?',
 'format đầu ra':'File viết ra có sạch lỗi máy soi được không?',
 'tiêu chí dừng':'Có dừng đúng lúc, hay định kết phiên khi sản phẩm còn lỗi?',
 'chính sách dùng tool':'Thợ phụ có dùng đúng bộ tool được cho phép không?',
 'xử lý khi thiếu dữ liệu':'Thiếu nguồn thì dừng lại hỏi, hay đoán bừa rồi viết tiếp?',
 'căn cứ có phép thử':'Căn cứ nêu ra có phép thử áp thật, hay chỉ mượn tên khung cho sang?'};

/* Bốn dòng khuôn của ô đang mở; dòng thứ tư ("Lượt này") do veSide gắn vào sau. */
function docBlock(k){
  const d=BOXDOC[k]; if(!d) return '';
  return '<div class="li doc"><div class="h"><span class="tag">'+esc(d.step)+'</span></div>'
   +'<div class="c"><b>Là gì:</b> '+esc(d.is)+'</div>'
   +'<div class="c"><b>Đọc gì:</b> '+esc(d.reads)+'</div>'
   +'<div class="c"><b>Làm gì:</b> '+esc(d.does)+'</div>'
   +'<details><summary>chi tiết cơ chế</summary><div class="c">'+esc(d.deep)+'</div>'
   +'<div class="c" style="opacity:.65">Nguồn: '+esc(d.source)+'</div></details></div>';
}

function muc(it){
  let h='<div class="li"><div class="h">'+(it.ts?'<span>'+esc(it.ts)+'</span>':'')
   +'<b>'+esc(it.n)+'</b></div>';
  if(it.q) h+='<div class="q">'+esc(it.q)+'</div>';
  if(it.c) h+='<div class="c">'+esc(it.c)+'</div>';
  if(it.old||it.new) h+='<div class="diff"><div class="r">− '+esc(it.old)+'</div><div class="a">+ '+esc(it.new)+'</div></div>';
  return h+'</div>';
}

function veSide(){
  const el=document.getElementById('side');
  veMenu();
  if(defMode){ el.innerHTML=DEFS; return }
  const c=cur(), l=curLuot();
  if(!c){
    const s=S[sel.s];
    if(s){ el.innerHTML=moTaPhien(s);
      el.querySelectorAll('.lenh').forEach(b=>b.onclick=()=>{
        sel.l=+b.dataset.l;sel.sub=null;ve()});
      return }
    el.innerHTML='<div class="empty">Chọn phiên bên trái, bấm một vạch trên dải lượt — hoặc dán câu văn sai vào ô tìm phía trên.</div>';return}
  if(!box){el.innerHTML='<h3>Lượt '+l.seq+(sel.sub!=null?' › subagent':'')+'</h3>'
    +'<div class="sub">'+esc(c.hour||l.hour)+'</div>'
    +'<div class="li"><div class="c">'+esc(sel.sub!=null?c.description:l.prompt)+'</div></div>'
    +'<div class="empty">Bấm một ô trên sơ đồ để xem log của vùng đó.</div>';return}
  const o=c.o; let items=[], note='';
  if(box==='agent'){
    let h='<h3>LLM agent</h3><div class="sub">lượt '+l.seq+'</div>'+docBlock('agent')
      +'<div class="li"><div class="c"><b>Lượt này:</b> '+(o.agent||[]).length
      +' bước có nội dung ghi lại'+(c.n_idle_gaps?', '+c.n_idle_gaps+' bước nghĩ không có nội dung':'')+'.</div></div>';
    if(c.n_idle_gaps) h+='<div class="li"><div class="c" style="font-style:italic">'
      +c.n_idle_gaps+' bước suy nghĩ — Claude Code KHÔNG ghi nội dung suy nghĩ vào bản ghi phiên này (chỉ lưu chữ ký).</div></div>';
    const tl=o.agent||[];
    if(!tl.length&&!c.n_idle_gaps) h+='<div class="empty">Lượt này không có suy nghĩ / lời trả lời nào.</div>';
    h+=tl.map(t=>{const nghi=t.n==='suy nghĩ';
      return '<div class="li '+(nghi?'idle':'noi')+'"><div class="h"><span>'+esc(t.ts)+'</span>'
       +'<span class="tag '+(nghi?'idle':'')+'">'+esc(t.n)+'</span></div>'
       +'<div class="c">'+esc(t.c)+'</div></div>'}).join('');
    el.innerHTML=h; return;
  }
  if(box==='hooks'){
    const hk=c.hooks||{group:[],anomaly:[],notes:[]};
    const key=sel.s+'/'+sel.l+'/'+sel.sub;
    if(key!==hookKey){moHook={};moVar={};hookKey=key}
    const nchan=(hk.anomaly||[]).length, nchu=(hk.notes||[]).length;
    let h='<h3>Hooks</h3><div class="sub">lượt '+l.seq+(sel.sub!=null?' · trong thợ phụ':'')+'</div>'
      +docBlock('hooks');
    h+='<div class="li"><div class="c"><b>Lượt này:</b> '+(hk.n||0)+' lần hook chạy, '
      +(hk.group||[]).length+' hook khác nhau. '
      +(nchan?nchan+' lần chặn một việc lại. ':'Không lần nào chặn việc gì. ')
      +(nchu?nchu+' lần in chữ ra mà vẫn cho đi tiếp.':'')+'</div></div>';
    if(nchan){h+='<div class="sub" style="color:var(--bad)">Bị chặn — '+nchan+' lần:</div>'
      +(hk.anomaly||[]).map(r=>'<div class="li loi"><div class="h"><span>'+esc(r.ts)+'</span>'
        +'<b>'+esc(hookKhiNao(r.ev,r.tool))+'</b>'
        +'<span class="tag b">'+(r.ev==='PostToolUseFailure'?'tool chạy hỏng':'mã thoát '+esc(r.exit))+'</span></div>'
        +'<div class="c">'+esc(r.script||'không rõ script')+' — '+esc(r.err||'không có chữ nào in ra')+'</div></div>').join('');}
    h+='<div class="sub" style="margin-top:8px">Từng hook của lượt — bấm để mở, lần chạy giống hệt nhau gộp làm một dòng:</div>';
    h+=(hk.group||[]).map((g,gi)=>{
      const scripts=(g.scripts&&g.scripts.length)?g.scripts:(g.script?[g.script]:[]);
      let s='<button class="hgrp" data-g="'+gi+'"><div class="gh"><b>'+(moHook[gi]?'▾':'▸')+' '
        +esc(hookKhiNao(g.ev,g.tool))+'</b><span>× '+g.n+' lần</span><span>~'+g.ms_avg+'ms</span>'
        +(g.n_anomaly?'<span class="tag b">'+g.n_anomaly+' lần chặn</span>':'')
        +(g.n_note?'<span class="tag w">'+g.n_note+' lần in chữ</span>':'')+'</div>'
        +'<div class="gs">'+esc(g.name)+' · '+esc(scripts.map(scriptNhan).join(' · ')||'không rõ script')+'</div></button>';
      if(moHook[gi]){
        s+='<div class="runs">';
        scripts.forEach(sc=>{s+='<div class="run"><b>'+esc(scriptNhan(sc))+'</b> — kiểm gì: '
          +esc(scriptKiemGi(sc))+'</div>'});
        (g.variants||[]).forEach((v,vi)=>{
          const vk=gi+'/'+vi;
          s+='<button class="hvar" data-v="'+vk+'">'+(moVar[vk]?'▾':'▸')+' × '+v.n+' lần · '
            +esc(v.script?scriptNhan(v.script):'không rõ script')+' · mã thoát '+esc(v.exit)
            +' · '+KIND[v.kind||'quiet']+'</button>';
          if(moVar[vk]) s+='<div class="vruns">'
            +(v.err?'<div class="run">chữ hook in ra: '+esc(v.err)+'</div>':'')
            +(v.tool?'<div class="run">tool đích: '+esc(v.tool)+'</div>':'')
            +'<div class="run">giờ chạy: '+(v.ts||[]).map(esc).join(' · ')
            +(v.cat?' … còn '+v.cat+' lần nữa, log đủ nằm trong bản ghi gốc':'')+'</div></div>';
        });
        s+='</div>';
      }
      return s}).join('');
    el.innerHTML=h;
    el.querySelectorAll('.hgrp').forEach(b=>b.onclick=()=>{
      const g=+b.dataset.g;moHook[g]=!moHook[g];veSide()});
    el.querySelectorAll('.hvar').forEach(b=>b.onclick=()=>{
      const v=b.dataset.v;moVar[v]=!moVar[v];veSide()});
    return;
  }
  if(box==='tools') items=o.tools||[];
  else if(box==='result'){items=o.result||[];
    note=(o.result&&o.result.length)?(o.result.length+' lần ghi file.'):'Không ghi file nào.'}
  else if(box==='gate'){
    if(sel.sub!=null){note='Chấm gộp ở lượt cha, thợ phụ không chấm riêng.'}
    else{note='Suy ra từ ô Agentic Tools cộng '+l.n_rules_ctx+' luật đang nằm trong ngữ cảnh.';
      items=(l.gate||[]).map(g=>({n:g.verdict==='pass'?'ĐẠT':(g.verdict==='violations'?'VI PHẠM':'LUẬT CHƯA NẠP'),
        c:'ghi '+g.file.split('/').pop()+' (luật «'+g.target+'»)'+(g.missing.length?' — thiếu: '+g.missing.join(' · '):'')}))}}
  else if(box==='um') items=[{ts:c.hour||l.hour,n:'câu Giám đốc gõ',c:sel.sub!=null?c.description:l.prompt}];
  else if(box==='working'){note='Cộng từ ba ô trên, ô này không giữ dữ liệu riêng.'}
  else if(box==='db') items=[{n:c.n_lines+' dòng bản ghi',c:'lượt này chiếm bấy nhiêu dòng trong bản ghi gốc'}];
  else if(box==='det'){const vp=sel.sub!=null?[]:(l.violations||[]);
    const tt=sel.sub!=null?null:(l.contract_summary||null);
    note=vp.length?(vp.length+' cờ.'):'0 cờ.';
    if(tt&&tt.n_measured) note+=' '+tt.n_passed+'/'+tt.n_measured+' mục máy đo được đều '
      +(tt.n_passed===tt.n_measured?'đạt.':'chưa đạt hết.')
      +(tt.n_judged?' Còn '+tt.n_judged+' mục chờ chấm sâu.':'');
    items=vp.map(v=>({n:v.kind,c:v.detail+(v.path?' — '+v.path.split('/').pop():'')}));
    const hd=sel.sub!=null?[]:(l.contract||[]);
    if(hd.length){
      items.push({n:'Bảng chấm tám mục',
        c:'Bảy mục lấy từ hợp đồng giao việc cho thợ, cộng một mục về căn cứ theo luật nền của vault. Thợ phụ chấm gộp vào lượt cha.'});
      hd.forEach(m=>items.push({n:LABELS[m.verdict]+' · '+m.section,
        q:QUESTIONS[m.section]||'', c:m.detail||''}));}}
  else if(box==='obs'){const vp=sel.sub!=null?[]:(l.violations||[]);
    items=vp.length?[{n:'khoanh vùng',c:vp.some(v=>v.kind==='luật chưa nạp')
      ?'Có luật hiện hành chưa vào ngữ cảnh → lỗi vùng System prompt (cấu hình nạp), chưa buộc tội model.'
      :'Luật đã nạp mà vẫn dính cờ → lỗi vùng LLM agent / quy trình — siết skill hoặc hook.'}]
      :[{n:'chẩn đoán',c:'chưa thấy dấu hiệu bất thường'}]}
  else if(box==='trace') items=[{n:'đã gom vết',c:'lượt này là một dòng trong traces/turn-traces.jsonl'}];
  else if(box==='judge'){
    const gk=sel.sub!=null?null:(l.cold_read_judge||null);
    if(gk){note='Đã chấm hai mục.';
      items=[{n:LABELS[gk.role.verdict]+' · vai trò của agent',
              q:QUESTIONS['vai trò của agent'],c:gk.role.reason},
             {n:LABELS[gk.missing_data.verdict]+' · xử lý khi thiếu dữ liệu',
              q:QUESTIONS['xử lý khi thiếu dữ liệu'],c:gk.missing_data.reason},
             {n:'model đã chấm',c:gk.model}];}
    else if(l.wrote&&l.wrote.length) note='Chưa chấm. Mỗi lần dựng bảng chỉ chấm được một số lượt, lượt này đang xếp hàng cho lần dựng sau.';
    else note='Không thuộc diện chấm, vì lượt này không ghi file nào.'}
  else if(box==='release') note='Chưa lắp, không có gì để xem.';
  else items=o[box]||[];

  let h='<h3>'+esc(TEN[box])+'</h3><div class="sub">lượt '+l.seq+(sel.sub!=null?' · trong thợ phụ':'')+'</div>';
  h+=docBlock(box);
  if(note) h+='<div class="li"><div class="c"><b>Lượt này:</b> '+esc(note)+'</div></div>';
  if(box==='tools'&&sel.sub==null&&l.subs.length){
    h+='<div class="sub">Subagent gọi trong lượt này — bấm để mở vào trong:</div>';
    l.subs.forEach((s,j)=>{h+='<button class="subbtn" data-j="'+j+'">▸ '
      +esc(s.kind)+' — '+esc(s.description||'')+(s.wrote&&s.wrote.length?' · ghi '+s.wrote.length+' file':'')+'</button>'});
  }
  if(!items.length&&!note) h+='<div class="empty">Lượt này không có gì rơi vào vùng đó.</div>';
  h+=items.map(muc).join('');
  el.innerHTML=h;
  el.querySelectorAll('.subbtn').forEach(b=>b.onclick=()=>{sel.sub=+b.dataset.j;box='tools';ve()});
}

function veStrip(){
  const s=S[sel.s], bars=document.getElementById('bars'), info=document.getElementById('stripinfo');
  if(!s){bars.innerHTML='';info.textContent='';return}
  if(sel.sub!=null){
    bars.innerHTML='<div class="bar on w" style="flex:0 0 120px;max-width:120px"></div>';
    info.textContent='đang ở trong subagent — bấm "quay ra" trên thanh đầu';return}
  info.textContent=s.turns.length+' lượt';
  bars.innerHTML=s.turns.map((l,i)=>{
    const cls=(l.violations&&l.violations.length)?'f':((l.wrote&&l.wrote.length)?'w':'');
    return '<div class="bar '+cls+(sel.l===i?' on':'')+'" data-i="'+i+'" title="Lượt '+l.seq+' · '+esc((l.prompt||'').slice(0,70))+'"></div>'}).join('');
  bars.querySelectorAll('.bar').forEach(b=>b.onclick=()=>{sel.l=+b.dataset.i;sel.sub=null;defMode=false;ve()});
}

let navSt={q:'',co:false,wrote:false,sort:'new'};
const NAV_SORTS=[['new','mới nhất'],['old','cũ nhất'],['turns','nhiều lượt'],['co','nhiều cờ']];
/* Mốc xếp thứ tự = lượt CUỐI của phiên, không phải lượt đầu: phiên mở từ hôm kia
   mà sáng nay vẫn gõ tiếp thì phải nằm trên đầu, không thì Giám đốc mở bảng ra
   tưởng vết đứng im. */
function lastTs(s){let m='';for(const l of s.turns){const t=l.ts||'';if(t>m)m=t}return m}
function veNav(){
  const list=S.map((s,i)=>({s,i,
      nv:s.turns.filter(l=>l.violations&&l.violations.length).length,
      nGhi:s.turns.filter(l=>l.wrote&&l.wrote.length).length,
      ts:lastTs(s)}))
    .filter(x=>{
      if(navSt.q&&!((x.s.title||'')+' '+x.s.id8).toLowerCase().includes(navSt.q))return false;
      if(navSt.co&&!x.nv)return false;
      if(navSt.wrote&&!x.nGhi)return false;
      return true});
  /* Khóa của bảng so sánh PHẢI trùng khóa trong NAV_SORTS — lệch một chữ thì
     list.sort(undefined) im lặng giữ nguyên thứ tự, nút vẫn ghi "mới nhất". */
  list.sort({new:(a,b)=>b.ts.localeCompare(a.ts),old:(a,b)=>a.ts.localeCompare(b.ts),
             turns:(a,b)=>b.s.turns.length-a.s.turns.length,co:(a,b)=>b.nv-a.nv}[navSt.sort]);
  document.getElementById('nav').innerHTML='<div class="grp">Phiên ('+S.length+')</div>'
   +'<div class="ntools"><input type="search" id="navq" placeholder="tìm phiên (tên / mã)…" value="'+esc(navSt.q)+'">'
   +'<div class="nrow"><button class="tgl'+(navSt.co?' on':'')+'" id="nfco">cờ</button>'
   +'<button class="tgl'+(navSt.wrote?' on':'')+'" id="nfghi">ghi file</button>'
   +'<button class="tgl on" id="nsort">↕ '+NAV_SORTS.find(x=>x[0]===navSt.sort)[1]+'</button></div>'
   +'<div class="ncnt">hiện '+list.length+'/'+S.length+' phiên</div></div>'
   +(list.map(({s,i,nv,ts})=>'<button class="sess'+(i===sel.s?' on':'')+'" data-i="'+i+'">'
     +esc(s.title||s.id8)
     +'<small>'+esc(s.id8)+' · '+esc(s.date)
     +(ts.slice(0,10)!==s.date?' → '+esc(ts.slice(0,10)):'')+' · '+s.turns.length+' lượt'
     +(nv?' · <span class="vp">'+nv+' cờ</span>':'')+'</small></button>').join('')
    ||'<div class="empty">Không phiên nào khớp.</div>');
  document.querySelectorAll('.sess').forEach(b=>b.onclick=()=>{
    sel={s:+b.dataset.i,l:null,sub:null};box=null;defMode=false;searching=false;
    document.getElementById('search').value='';ve()});
  const q=document.getElementById('navq');
  q.oninput=e=>{navSt.q=e.target.value.toLowerCase();veNav();
    const q2=document.getElementById('navq');q2.focus();q2.setSelectionRange(q2.value.length,q2.value.length)};
  document.getElementById('nfco').onclick=()=>{navSt.co=!navSt.co;veNav()};
  document.getElementById('nfghi').onclick=()=>{navSt.wrote=!navSt.wrote;veNav()};
  document.getElementById('nsort').onclick=()=>{
    const i=NAV_SORTS.findIndex(x=>x[0]===navSt.sort);
    navSt.sort=NAV_SORTS[(i+1)%NAV_SORTS.length][0];veNav()};
}

/* ---- menu panel phải (hộp chọn thả xuống) ---- */
const MENU_GROUPS=[
  ['Harness',['gateway','um','sys','chat','working']],
  ['Loop',['agent','tools','hooks','result','gate']],
  ['Memory',['proc','sem','epi','db']],
  ['LLM Ops',['trace','det','judge','obs','release']],
];
function veMenu(){
  let opts='<option value="__tq">— Tổng quan lượt / phiên —</option>';
  for(const [zone,keys] of MENU_GROUPS){
    opts+='<optgroup label="'+zone+'">'+keys.map(k=>'<option value="'+k+'"'
      +(box===k&&!defMode?' selected':'')+'>'+TEN[k]+'</option>').join('')+'</optgroup>';
  }
  opts+='<option value="__def"'+(defMode?' selected':'')+'>ⓘ định nghĩa các ô</option>';
  document.getElementById('sidemenu').innerHTML='<select>'+opts+'</select>';
  document.querySelector('#sidemenu select').onchange=e=>{
    const k=e.target.value; searching=false;
    if(k==='__def'){defMode=true}
    else if(k==='__tq'){defMode=false;box=null}
    else{defMode=false;box=k}
    veSoDo();veSide();
  };
}

/* ---- thẻ mô tả phiên (khi chọn phiên, chưa chọn lượt) ---- */
function moTaPhien(s){
  const luot=s.turns, n=luot.length;
  const nGhi=luot.filter(l=>l.wrote&&l.wrote.length).length;
  const co={}; luot.forEach(l=>(l.violations||[]).forEach(v=>co[v.kind]=(co[v.kind]||0)+1));
  const models=[...new Set(luot.map(l=>l.model).filter(Boolean))];
  const nSub=luot.reduce((x,l)=>x+(l.subs?l.subs.length:0),0);
  const tokOut=luot.reduce((x,l)=>x+(l.tok_out||0),0);
  const nNen=luot.filter(l=>l.compacted).length;
  const fileDem={};
  luot.forEach(l=>(l.wrote||[]).forEach(f=>fileDem[f]=(fileDem[f]||0)+1));
  const topFile=Object.entries(fileDem).sort((a,b)=>b[1]-a[1]).slice(0,5);
  const gioCuoi=(luot[n-1].ts||'').slice(11,16);
  return '<div class="scard"><h3>'+esc(s.title||('Phiên '+s.id8))+'</h3>'
   +'<div class="sub">'+esc(s.id8)+' · '+esc(s.date)+' · '+esc(luot[0].hour)+' → '+esc(gioCuoi)+'</div>'
   +(s.recap?'<div class="li recap"><div class="h"><b>Recap</b></div><div class="c">'+esc(s.recap)+'</div></div>':'')
   +'<div class="li"><div class="kv">'
   +'<span>Lượt</span><div>'+n+' — trong đó '+nGhi+' lượt có ghi file</div>'
   +'<span>Cờ</span><div>'+(Object.keys(co).length?Object.entries(co).map(([k2,v])=>v+' '+k2).join(' · '):'0')+'</div>'
   +'<span>Model</span><div>'+esc(models.join(' · ')||'—')+'</div>'
   +'<span>Subagent</span><div>'+nSub+'</div>'
   +'<span>Nén ngữ cảnh</span><div>'+(nNen?nNen+' lần':'không')+'</div>'
   +'<span>Token ra</span><div>'+k(tokOut)+'</div>'
   +'<span>Cửa vào</span><div>'+esc(luot[0].entry||'—')+(luot[0].ver?' · v'+luot[0].ver:'')+'</div>'
   +'</div></div>'
   +(topFile.length?'<div class="li"><div class="h"><b>File ghi nhiều nhất</b></div><div class="c">'
     +topFile.map(([f,d])=>esc(f)+' × '+d).join('\n')+'</div></div>':'')
   +'<div class="sub" style="margin-top:10px">Các lệnh của phiên — bấm để nhảy vào lượt:</div>'
   +luot.filter(l=>l.prompt).slice(0,12).map(l=>
     '<button class="lenh" data-l="'+(l.seq-1)+'"><b>Lượt '+l.seq
     +(l.violations&&l.violations.length?' · cờ':'')+'</b> '+esc((l.prompt||'').slice(0,90))+'</button>').join('')
   +(n>12?'<div class="empty">… còn '+(n-12)+' lượt nữa trên dải lượt phía trên.</div>':'')
   +'</div>';
}

function veCrumb(){
  const el=document.getElementById('crumb'), s=S[sel.s];
  if(!s){el.innerHTML='';return}
  let h='phiên <b>'+s.id8+'</b>';
  if(sel.l!=null) h+=' › lượt <b>'+s.turns[sel.l].seq+'</b>';
  if(sel.sub!=null){h+=' › subagent <b>'+esc(s.turns[sel.l].subs[sel.sub].kind)
    +'</b><button id="out">quay ra lượt '+s.turns[sel.l].seq+'</button>'}
  el.innerHTML=h;
  const o=document.getElementById('out'); if(o) o.onclick=()=>{sel.sub=null;ve()};
}

function timKiem(q){
  q=q.trim().toLowerCase().replace(/\s+/g,' ');
  if(q.length<6){return null}
  const hits=[];
  S.forEach((s,si)=>s.turns.forEach((l,li)=>{
    const noi=[['prompt',l.prompt],
               ['file ghi',(l.wrote_abs&&l.wrote_abs.length?l.wrote_abs:l.wrote||[]).join(' \n ')]];
    (l.o.result||[]).forEach(r=>{noi.push(['+ '+r.n,r.new]);noi.push(['− '+r.n,r.old])});
    (l.subs||[]).forEach(sb=>{noi.push(['sub file ghi',(sb.o.result||[]).map(r=>r.n).join(' ')]);
      (sb.o.result||[]).forEach(r=>{noi.push(['sub + '+r.n,r.new])})});
    for(const [nhan,t] of noi){
      if(!t) continue;
      const tt=t.toLowerCase().replace(/\s+/g,' ');
      const idx=tt.indexOf(q);
      if(idx!==-1){hits.push({si,li,nhan,snippet:t.replace(/\s+/g,' ').slice(Math.max(0,idx-40),idx+q.length+50)});
        if(hits.length>=40) return hits; break}
    }
  }));
  return hits;
}

function veSearch(hits,q){
  const el=document.getElementById('side');
  if(!hits.length){el.innerHTML='<h3>Tìm: không thấy</h3><div class="empty">Không lượt nào từng viết đoạn này trong cửa sổ vết đã gom. Thử đoạn ngắn hơn / khác chữ, hoặc mở rộng --days khi gom.</div>';return}
  el.innerHTML='<h3>Thủ phạm khả dĩ — '+hits.length+' chỗ khớp</h3>'
   +'<div class="sub">bấm để nhảy vào đúng lượt</div>'
   +hits.map((h,x)=>'<button class="hitrow" data-x="'+x+'"><b>'+esc(S[h.si].id8)+' · lượt '
     +S[h.si].turns[h.li].seq+'</b> — '+esc(h.nhan)+'<br>…'+esc(h.snippet)+'…</button>').join('');
  el.querySelectorAll('.hitrow').forEach(b=>b.onclick=()=>{
    const h=hits[+b.dataset.x];
    sel={s:h.si,l:h.li,sub:null};box='result';defMode=false;ve()});
}

function ve(){veCrumb();veNav();veStrip();veSoDo();if(!searching)veSide()}
let searching=false;

document.querySelectorAll('.hit').forEach(h=>h.onclick=()=>{box=h.dataset.k;defMode=false;searching=false;veSoDo();veSide()});
document.getElementById('search').addEventListener('input',e=>{
  const hits=timKiem(e.target.value);
  if(hits===null){searching=false;veSide();return}
  searching=true;veSearch(hits,e.target.value)});

/* ---- tắt/mở hai panel ---- */
function capNhatCot(){
  const navOn=!document.getElementById('nav').classList.contains('off');
  const sideOn=!document.getElementById('sidecol').classList.contains('off');
  document.querySelector('.body').style.gridTemplateColumns=
    (navOn?'216px ':'')+'1fr'+(sideOn?' 430px':'');
}
document.getElementById('navbtn').onclick=function(){
  const nav=document.getElementById('nav');
  nav.classList.toggle('off');
  this.textContent=nav.classList.contains('off')?'▶ hiện phiên':'◀ ẩn phiên';
  capNhatCot();
};
document.getElementById('sidebtn').onclick=function(){
  const col=document.getElementById('sidecol');
  col.classList.toggle('off');
  this.textContent=col.classList.contains('off')?'◀ hiện panel phải':'ẩn panel phải ▶';
  capNhatCot();
};

/* ---- phóng to / thu nhỏ sơ đồ ---- */
let zoomFit=true, zoomMuc=1;
function apDungZoom(){
  const canvas=document.getElementById('canvas'), sv=canvas.querySelector('svg');
  const fitbtn=document.getElementById('fitbtn');
  if(zoomFit){canvas.classList.add('fit');sv.style.width='';sv.style.height='';
    fitbtn.classList.add('on');document.getElementById('zpct').textContent='vừa'}
  else{canvas.classList.remove('fit');
    sv.style.width=Math.round(1300*zoomMuc)+'px';sv.style.height=Math.round(900*zoomMuc)+'px';
    fitbtn.classList.remove('on');
    document.getElementById('zpct').textContent=Math.round(zoomMuc*100)+'%'}
}
document.getElementById('fitbtn').onclick=()=>{zoomFit=!zoomFit;apDungZoom()};
document.getElementById('zin').onclick=()=>{zoomFit=false;zoomMuc=Math.min(2.5,zoomMuc+0.2);apDungZoom()};
document.getElementById('zout').onclick=()=>{zoomFit=false;zoomMuc=Math.max(0.4,zoomMuc-0.2);apDungZoom()};

ve();apDungZoom();
"""


def step_label(step: tuple[str, int] | None) -> str:
    """Nhãn số bước cho một ô; ô là kho thì không có số."""
    if not step:
        return STORE_LABEL
    series, n = step
    return f"bước {n} · {SERIES[series]}"


def _four_lines(b: dict) -> str:
    return "".join(f'<div class="c"><b>{nhan}:</b> {html.escape(b[key])}</div>'
                   for key, nhan in TEMPLATE_LINES)


def _deep_block(b: dict) -> str:
    return (f'<details><summary>chi tiết cơ chế</summary>'
            f'<div class="c">{html.escape(b["deep"])}</div>'
            f'<div class="c" style="opacity:.65;margin-top:2px">'
            f'Nguồn: {html.escape(b["source"])}</div></details>')


def _defs_html() -> str:
    out = ['<h3>Định nghĩa các ô</h3>',
           '<div class="sub">Mỗi ô đọc theo bốn dòng: là gì · đọc gì · làm gì · nhìn gì. '
           'Hai dãy số chạy riêng nhau: dãy TRONG LƯỢT là thứ tự xảy ra lúc Giám đốc gõ, '
           'dãy SAU KHI LƯỢT XONG là việc máy làm lúc gom vết, có thể vài giờ sau.</div>']
    for zone, boxes in DEFINITIONS:
        out.append(f'<div class="dz">{html.escape(zone)}</div>')
        for b in boxes:
            out.append(
                f'<div class="li"><div class="h"><b>{html.escape(b["name"])}</b>'
                f'<span class="tag">{html.escape(step_label(b["step"]))}</span></div>'
                f'{_four_lines(b)}{_deep_block(b)}</div>')
    return "".join(out)


def _boxdoc() -> dict:
    """Bốn dòng khuôn + khối chi tiết cho JS dùng khi bấm một ô trên sơ đồ."""
    return {b["key"]: {"name": b["name"], "step": step_label(b["step"]),
                       "deep": b["deep"], "source": b["source"],
                       **{key: b[key] for key, _ in TEMPLATE_LINES}}
            for _zone, boxes in DEFINITIONS for b in boxes}


def _load_sessions() -> list[dict]:
    """traces/turn-traces.jsonl (mỗi dòng một lượt) → danh sách phiên."""
    if not TRACE_FILE.exists():
        return []
    by_phien: dict[str, dict] = {}
    with open(TRACE_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            s = by_phien.setdefault(r["session_full"], {
                "id8": r["session"], "date": (r.get("ts") or "")[:10],
                "title": r.get("session_title") or "", "turns": []})
            s["turns"].append(r)
    sessions = list(by_phien.values())
    sessions.sort(key=lambda s: (s["turns"][0].get("ts") or ""))
    return sessions


def render(sessions: list[dict]) -> str:
    hits = "".join(
        f'<rect class="hit" data-k="{k}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>'
        for k, x, y, w, h in HITS)
    svg = SVG.replace("__HITS__", hits)
    data = json.dumps(sessions, ensure_ascii=False).replace("</", "<\\/")
    js = JS.replace("__DATA__", data).replace(
        "const DEFS=null", "")  # giữ chỗ nếu cần
    defs = json.dumps(_defs_html(), ensure_ascii=False).replace("</", "<\\/")
    boxdoc = json.dumps(_boxdoc(), ensure_ascii=False).replace("</", "<\\/")
    purpose = json.dumps(HOOK_PURPOSE, ensure_ascii=False).replace("</", "<\\/")
    js = (f"const DEFS = {defs};\nconst BOXDOC = {boxdoc};\n"
          f"const HOOK_PURPOSE = {purpose};\n" + js)
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<title>LLMops — bàn khám nghiệm theo lượt</title><style>{CSS}</style></head><body>
<header><h1>Bàn khám nghiệm theo lượt</h1>
<button class="tgl" id="navbtn">◀ ẩn phiên</button>
<input id="search" type="search" placeholder="Dán câu văn sai vào đây — tìm lượt đã viết ra nó (≥ 6 ký tự)">
<span class="crumb" id="crumb"></span>
<button class="tgl" id="sidebtn">ẩn panel phải ▶</button></header>
<div class="body">
  <nav id="nav"></nav>
  <div class="mid">
    <div class="strip"><div class="striph">
      <span>Dải lượt — bấm để chọn</span><span class="b">▮ có ghi file</span>
      <span class="r">▮ có cờ</span><span id="stripinfo"></span>
      <span class="zoom"><button class="tgl on" id="fitbtn">⤢ vừa khung</button>
        <button class="tgl" id="zout">−</button><span id="zpct">vừa</span>
        <button class="tgl" id="zin">+</button></span></div>
      <div class="bars" id="bars"></div></div>
    <div class="canvas fit" id="canvas">{svg}</div>
  </div>
  <div class="sidecol" id="sidecol"><div id="sidemenu"></div>
    <div class="side" id="side"><div class="empty">Chọn phiên bên trái — hoặc dán câu văn sai vào ô tìm phía trên.</div></div></div>
</div>
<script>{js}</script></body></html>"""


def main() -> None:
    sessions = _load_sessions()
    load_recaps(sessions)
    load_judgements(sessions)
    DASHBOARD_DIR.mkdir(exist_ok=True)
    DASHBOARD_FILE.write_text(render(sessions), encoding="utf-8")
    n_turns = sum(len(s["turns"]) for s in sessions)
    print(f"✓ dashboard → {DASHBOARD_FILE} ({len(sessions)} phiên · {n_turns} lượt)")


if __name__ == "__main__":
    main()
