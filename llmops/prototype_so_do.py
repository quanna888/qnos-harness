"""PROTOTYPE — vứt sau khi chốt (không phải code sản phẩm).

Câu hỏi: trang "bóc log phiên Claude Code vào sơ đồ kiến trúc" trông thế nào?
Yêu cầu Giám đốc đã chốt qua grill:
  - Sơ đồ giống hệt qnos-agent/docs/architecture.html (vẽ tay, khung đỏ/cam/xanh,
    tên phần giữ tiếng Anh), BỎ: chip cửa chưa có thật · 3 tool ví dụ ·
    nhánh Consolidation + Summarizer · hero cards + footer · cost.
  - Retrieval Gate = cổng nạp bộ nhớ thật: N memory được nhắc · M skill kích hoạt.
  - Ô chưa build (LLM-as-judge · Gate · Release) vẽ mờ, nhãn "chưa lắp".
  - Có bộ chọn phiên — chọn phiên nào, mọi ô đổ số phiên đó.

Chạy: python3 -m llmops.prototype_so_do  →  dashboard/prototype-so-do-qnos.html
"""

from __future__ import annotations

import json
import re
import time
from collections import Counter
from pathlib import Path

from llmops.config import DASHBOARD_DIR, TRACE_FILE, TRANSCRIPT_DIRS, WRITE_TOOLS

MAX_SESSIONS = 20
DAYS = 7

# lệnh CLI có sẵn của Claude Code — không phải skill, lọc khỏi Procedural
SKIP_CMDS = {"compact", "model", "clear", "help", "status", "context",
             "resume", "rewind", "cost", "doctor", "init", "config"}


# ---------- bóc log một phiên thành số liệu cho từng phần sơ đồ ----------

def _fmt_tokens(n: int) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}k"
    return str(n)


def extract(path: Path) -> dict:
    n_lines = n_lenh = n_think = n_reply = n_compact = 0
    mem_recall = mem_write = 0
    tokens_out = 0
    first_ts = last_ts = ""
    mo_ta = ""
    models: Counter = Counter()
    tools: Counter = Counter()
    skills: list[str] = []
    read_files: set[str] = set()

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            n_lines += 1
            ts = row.get("timestamp") or ""
            if ts:
                first_ts = first_ts or ts
                last_ts = ts
            rtype = row.get("type")
            msg = row.get("message") or {}
            content = msg.get("content")

            if rtype == "user" and isinstance(content, str):
                if content.startswith("<") or "Caveat:" in content:
                    mem_recall += content.count("Recalled memories")
                    n_compact += content.count("Compacted")
                    for m in re.findall(r"<command-name>/?([^<]+)</command-name>", content):
                        if m.strip() not in SKIP_CMDS:
                            skills.append(m.strip())
                else:
                    n_lenh += 1
                    mem_recall += content.count("Recalled memories")
                    if not mo_ta:
                        mo_ta = " ".join(content.split())[:96]
            elif rtype == "user" and isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        mem_recall += str(block.get("text", "")).count("Recalled memories")
            elif rtype == "assistant":
                if msg.get("model") and "synthetic" not in str(msg.get("model")):
                    models[msg["model"]] += 1
                usage = msg.get("usage") or {}
                tokens_out += usage.get("output_tokens", 0)
                has_tool = has_text = False
                for block in content or []:
                    if not isinstance(block, dict):
                        btype = getattr(block, "type", "")
                    else:
                        btype = block.get("type")
                    if btype == "tool_use":
                        has_tool = True
                        name = block.get("name", "")
                        inp = block.get("input") or {}
                        tools[name] += 1
                        if name == "Skill" and inp.get("skill"):
                            skills.append(str(inp["skill"]))
                        if name == "Read" and inp.get("file_path"):
                            read_files.add(inp["file_path"])
                        if name in WRITE_TOOLS and "/memory/" in str(inp.get("file_path", "")):
                            mem_write += 1
                    elif btype == "text":
                        has_text = True
                n_think += 1
                if has_text and not has_tool:
                    n_reply += 1
            elif rtype == "summary":
                n_compact += 1

    phut = 0
    try:
        from datetime import datetime
        t0 = datetime.fromisoformat(first_ts.replace("Z", "+00:00"))
        t1 = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
        phut = max(0, int((t1 - t0).total_seconds() // 60))
    except ValueError:
        pass

    skill_names = sorted(set(skills))
    return {
        "id": path.stem,
        "id8": path.stem[:8],
        "end": last_ts,
        "mo_ta": mo_ta or "(phiên nền — không có câu lệnh)",
        "n_lenh": n_lenh,
        "n_think": n_think,
        "n_reply": n_reply,
        "model": (models.most_common(1)[0][0] if models else "?").replace("claude-", ""),
        "tools_top": tools.most_common(3),
        "tools_total": sum(tools.values()),
        "tools_khac": max(0, len(tools) - 3),
        "n_read": len(read_files),
        "mem_recall": mem_recall,
        "mem_write": mem_write,
        "skills_n": len(skill_names),
        "skills": ", ".join(skill_names[:2]) + ("…" if len(skill_names) > 2 else ""),
        "n_compact": n_compact,
        "tokens_out": _fmt_tokens(tokens_out),
        "phut": phut,
        "su_kien": n_lines,
    }


def _viol_map() -> dict[str, int]:
    out: dict[str, int] = {}
    if TRACE_FILE.exists():
        with open(TRACE_FILE, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    row = json.loads(line)
                    out[row["phien"]] = len(row.get("vi_pham", []))
    return out


def load_sessions() -> list[dict]:
    cutoff = time.time() - DAYS * 86400
    paths = [p for d in TRANSCRIPT_DIRS if d.is_dir() for p in d.glob("*.jsonl")
             if p.stat().st_mtime >= cutoff]
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    viols = _viol_map()
    out = []
    for p in paths[:MAX_SESSIONS]:
        s = extract(p)
        if s["n_lenh"] == 0 and s["tools_total"] == 0:
            continue
        s["viols"] = viols.get(s["id"], 0)
        out.append(s)
    return out


# ---------- trang HTML: sơ đồ vẽ tay + bộ chọn phiên ----------

CSS = """
:root{
  --canvas:#fbfaf7; --ink:#1f1e1c; --muted:#6b6863; --paper:#ffffff;
  --red:#e03131; --red-soft:#ffe9e9; --orange:#e8850a; --orange-soft:#fff2df;
  --blue:#1971c2; --blue-soft:#e7f0fb; --green:#2f9e44; --green-soft:#c5f0cf;
  --pink:#ff8787; --pink-soft:#ffd4d4; --grey:#9aa0a6; --grey-soft:#e9ecef;
  --hero:#8a3ffc; --hero-soft:#efe4ff;
}
@media (prefers-color-scheme: dark){:root{
  --canvas:#161719; --ink:#e9e7e3; --muted:#9a968f; --paper:#212225;
  --red:#ff6b6b; --red-soft:#3a1f22; --orange:#ffa94d; --orange-soft:#3a2a15;
  --blue:#74b3f0; --blue-soft:#16283c; --green:#69db7c; --green-soft:#14331d;
  --pink:#ff9b9b; --pink-soft:#3a2226; --grey:#8b9096; --grey-soft:#2a2c2f;
  --hero:#c29bff; --hero-soft:#2a1f3d;
}}
*{box-sizing:border-box;margin:0}
body{background:var(--canvas);color:var(--ink);
     font-family:'Inter',-apple-system,system-ui,sans-serif;
     padding:28px 20px 40px;-webkit-font-smoothing:antialiased}
header{max-width:1300px;margin:0 auto 18px;padding:0 6px}
h1{font-size:30px;font-weight:800;letter-spacing:-.02em}
h1 .hl{color:var(--red)}
.tag{color:var(--muted);font-size:15px;margin-top:4px}
.legend{display:flex;gap:18px;flex-wrap:wrap;margin-top:14px;font-size:13px;color:var(--muted)}
.legend b{display:inline-flex;align-items:center;gap:7px;font-weight:500;color:var(--ink)}
.sw{width:13px;height:13px;border-radius:3px;border:2px solid}
.sessrow{display:flex;gap:10px;align-items:center;margin-top:14px;flex-wrap:wrap}
.sessrow label{font-size:13px;color:var(--muted);font-weight:600}
select{background:var(--paper);color:var(--ink);border:1.6px solid var(--ink);
       border-radius:8px;padding:7px 10px;font-size:13.5px;max-width:560px}
.sessmeta{font-size:12.5px;color:var(--muted)}
.protopill{font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;
  background:var(--hero);color:#fff;border-radius:99px;padding:3px 10px}
.frame{max-width:1300px;margin:0 auto;overflow-x:auto;
       border:1px solid color-mix(in srgb,var(--ink) 12%,transparent);
       border-radius:14px;background:var(--canvas);padding:6px}
svg{width:100%;min-width:1120px;height:auto;display:block}
svg text{font-family:'Comic Sans MS','Chalkboard SE','Bradley Hand','Segoe Print',cursive}
.dim{opacity:.42}
"""


def svg_arch() -> str:
    return """<svg viewBox="0 0 1300 820" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <filter id="rough" x="-2%" y="-2%" width="104%" height="104%">
      <feTurbulence type="fractalNoise" baseFrequency="0.014" numOctaves="2" seed="7" result="n"/>
      <feDisplacementMap in="SourceGraphic" in2="n" scale="3.2"/>
    </filter>
    <marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 1 L9 5 L0 9" fill="none" stroke="var(--ink)" stroke-width="1.6"/>
    </marker>
  </defs>

  <g filter="url(#rough)" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="20" width="848" height="776" rx="16" fill="none" stroke="var(--red)" stroke-width="3"/>
    <rect x="40" y="92" width="300" height="86" rx="10" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <rect x="56" y="132" width="190" height="30" rx="6" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.6"/>
    <rect x="40" y="226" width="500" height="132" rx="12" fill="none" stroke="var(--ink)" stroke-width="1.6"/>
    <rect x="58" y="244" width="176" height="30" rx="6" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.6"/>
    <rect x="58" y="284" width="176" height="28" rx="6" fill="var(--paper)" stroke="var(--ink)" stroke-width="1.6"/>
    <rect x="58" y="320" width="176" height="28" rx="6" fill="var(--paper)" stroke="var(--ink)" stroke-width="1.6"/>
    <rect x="300" y="266" width="128" height="66" rx="10" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <rect x="420" y="96" width="416" height="248" rx="14" fill="none" stroke="var(--orange)" stroke-width="3"/>
    <rect x="600" y="120" width="216" height="104" rx="10" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <ellipse cx="520" cy="270" rx="92" ry="40" fill="var(--pink-soft)" stroke="var(--pink)" stroke-width="2.4"/>
    <rect x="754" y="250" width="72" height="42" rx="8" fill="var(--green-soft)" stroke="var(--green)" stroke-width="2"/>
    <path d="M300 388 L392 430 L300 472 L208 430 Z" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="2.6"/>
    <rect x="40" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <rect x="300" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <rect x="560" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <g fill="var(--grey-soft)" stroke="var(--ink)" stroke-width="1.8">
      <ellipse cx="690" cy="676" rx="44" ry="12"/>
      <path d="M646 676 v40 a44 12 0 0 0 88 0 v-40" fill="var(--grey-soft)"/>
      <ellipse cx="690" cy="716" rx="44" ry="12" fill="none"/>
    </g>
    <rect x="900" y="40" width="384" height="640" rx="16" fill="none" stroke="var(--blue)" stroke-width="3"/>
    <rect x="928" y="118" width="330" height="64" rx="10" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <rect x="922" y="216" width="176" height="92" rx="10" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="2.4"/>
    <rect x="1104" y="216" width="164" height="92" rx="10" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="2.4" class="dim"/>
    <rect x="928" y="346" width="330" height="58" rx="10" fill="var(--paper)" stroke="var(--ink)" stroke-width="2"/>
    <path d="M1092 440 L1170 476 L1092 512 L1014 476 Z" fill="var(--paper)" stroke="var(--ink)" stroke-width="2" class="dim"/>
    <rect x="946" y="560" width="292" height="86" rx="10" fill="var(--paper)" stroke="var(--ink)" stroke-width="2" class="dim"/>

    <g fill="none" stroke="var(--ink)" stroke-width="1.7" marker-end="url(#ah)">
      <path d="M208 259 C250 262 270 285 298 292"/>
      <path d="M234 298 L298 298"/>
      <path d="M208 334 C250 330 270 316 298 306"/>
      <path d="M428 300 C455 300 470 282 480 276"/>
      <path d="M560 240 C610 205 640 200 660 224"/>
      <path d="M712 224 C700 250 680 258 612 268"/>
      <path d="M612 276 C680 280 720 274 752 272"/>
      <path d="M790 292 C800 420 740 560 700 662"/>
      <path d="M300 388 L346 340" stroke-dasharray="6 4"/>
      <path d="M180 516 C220 490 270 470 288 456"/>
      <path d="M360 516 C340 500 322 486 306 470" stroke-dasharray="6 4"/>
      <path d="M600 516 C480 496 360 470 318 452" stroke-dasharray="6 4"/>
    </g>
    <g fill="none" stroke="var(--ink)" stroke-width="1.7" marker-end="url(#ah)">
      <path d="M826 268 C868 260 895 210 926 176"/>
      <path d="M1010 182 C1010 196 1010 202 1010 214"/>
      <path d="M1186 182 C1186 196 1186 202 1186 214" class="dim"/>
      <path d="M1010 308 C1030 322 1050 330 1080 344"/>
      <path d="M1186 308 C1160 322 1140 330 1108 344" class="dim"/>
      <path d="M1093 404 L1093 438" class="dim"/>
      <path d="M1092 512 C1092 534 1092 544 1092 558" class="dim"/>
    </g>
    <path d="M946 600 C700 560 700 360 838 300" fill="none" stroke="var(--blue)" stroke-width="1.8" stroke-dasharray="7 5" marker-end="url(#ah)" class="dim"/>
  </g>

  <g fill="var(--ink)">
    <text x="40" y="58" font-size="30" font-weight="700" fill="var(--red)">Harness</text>
    <text x="40" y="80" font-size="14" fill="var(--red)">Claude Code + Fable — chạy trên máy Giám đốc</text>

    <text x="52" y="118" font-size="15" font-weight="700" fill="var(--green)">Gateway Interface</text>
    <text x="151" y="152" font-size="13" text-anchor="middle">Claude Code · Obsidian</text>
    <text x="332" y="152" font-size="12.5" text-anchor="end" id="t_gw">·</text>

    <text x="48" y="216" font-size="15" font-weight="700">Ephemeral Agent Run — rebuilt every turn</text>
    <text x="146" y="264" font-size="13" text-anchor="middle" id="t_um">User message</text>
    <text x="146" y="302" font-size="12.5" text-anchor="middle">System prompt · CLAUDE.md</text>
    <text x="146" y="338" font-size="12.5" text-anchor="middle" id="t_ch">Chat history</text>
    <text x="364" y="292" font-size="13" text-anchor="middle" font-weight="600">Working</text>
    <text x="364" y="308" font-size="13" text-anchor="middle" font-weight="600">Memory</text>
    <text x="364" y="325" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_wm">·</text>

    <text x="436" y="130" font-size="26" font-weight="700" fill="var(--orange)">Loop</text>
    <text x="708" y="142" font-size="13.5" text-anchor="middle" font-weight="700">Agentic Tools</text>
    <text x="708" y="164" font-size="12" text-anchor="middle" id="t_tool1">·</text>
    <text x="708" y="182" font-size="12" text-anchor="middle" id="t_tool2">·</text>
    <text x="708" y="200" font-size="12" text-anchor="middle" id="t_tool3">·</text>
    <text x="708" y="217" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_toolx">·</text>
    <text x="520" y="262" font-size="13.5" text-anchor="middle" font-weight="700">LLM agent</text>
    <text x="520" y="280" font-size="11.5" text-anchor="middle" id="t_model">·</text>
    <text x="520" y="296" font-size="11" text-anchor="middle" fill="var(--muted)" id="t_think">·</text>
    <text x="576" y="212" font-size="11.5" text-anchor="middle" fill="var(--muted)">tool calls</text>
    <text x="688" y="238" font-size="11.5" text-anchor="middle" fill="var(--muted)">result</text>
    <text x="790" y="268" font-size="13" text-anchor="middle" font-weight="600">Reply</text>
    <text x="790" y="284" font-size="10.5" text-anchor="middle" id="t_reply">·</text>
    <text x="700" y="260" font-size="11" text-anchor="middle" fill="var(--muted)">end-loop guardrails</text>

    <text x="300" y="422" font-size="12.5" text-anchor="middle" font-weight="700" fill="var(--hero)">Retrieval</text>
    <text x="300" y="438" font-size="12.5" text-anchor="middle" font-weight="700" fill="var(--hero)">Gate</text>
    <text x="300" y="490" font-size="11" text-anchor="middle" fill="var(--hero)" font-weight="700" id="t_gate">·</text>
    <text x="352" y="360" font-size="11" fill="var(--muted)">only if needed</text>
    <text x="300" y="506" font-size="10.5" text-anchor="middle" fill="var(--muted)">memory tự nhắc + skill tự kích hoạt</text>

    <text x="152" y="546" font-size="14" text-anchor="middle" font-weight="700">Procedural</text>
    <text x="152" y="566" font-size="12" text-anchor="middle">how to act · SKILL.md</text>
    <text x="152" y="588" font-size="11.5" text-anchor="middle" id="t_proc">·</text>
    <text x="152" y="606" font-size="11" text-anchor="middle" fill="var(--red)">05 Skills · .claude/skills</text>

    <text x="412" y="546" font-size="14" text-anchor="middle" font-weight="700">Semantic</text>
    <text x="412" y="566" font-size="12" text-anchor="middle">durable facts · memory Claude</text>
    <text x="412" y="588" font-size="11.5" text-anchor="middle" id="t_sem">·</text>
    <text x="412" y="606" font-size="11" text-anchor="middle" fill="var(--red)">memory/ + MEMORY.md</text>

    <text x="672" y="546" font-size="14" text-anchor="middle" font-weight="700">Episodic</text>
    <text x="672" y="566" font-size="12" text-anchor="middle">past chats · tóm tắt phiên</text>
    <text x="672" y="588" font-size="11.5" text-anchor="middle" id="t_epi">·</text>
    <text x="672" y="606" font-size="11" text-anchor="middle" fill="var(--muted)">transcript cũ + summary</text>

    <text x="690" y="650" font-size="11.5" text-anchor="middle" fill="var(--red)">transcript .jsonl — log phiên</text>
    <text x="690" y="748" font-size="11" text-anchor="middle" fill="var(--muted)" id="t_db">·</text>
    <text x="815" y="470" font-size="11.5" text-anchor="middle" fill="var(--muted)" transform="rotate(78 815 470)">save messages</text>
    <text x="300" y="700" font-size="12" text-anchor="middle" fill="var(--muted)">(nhánh Consolidation + Summarizer đã bỏ theo yêu cầu —</text>
    <text x="300" y="718" font-size="12" text-anchor="middle" fill="var(--muted)">chưng cất tri thức sẽ do Vòng học bên LLM Ops đảm nhiệm)</text>

    <text x="928" y="78" font-size="26" font-weight="700" fill="var(--blue)">LLM Ops</text>
    <text x="928" y="98" font-size="13" fill="var(--muted)">not the agent — the loop that improves it</text>
    <text x="1093" y="146" font-size="14" text-anchor="middle" font-weight="700">Trace</text>
    <text x="1093" y="166" font-size="11.5" text-anchor="middle" id="t_trace">·</text>
    <text x="1010" y="252" font-size="12.5" text-anchor="middle" font-weight="700" fill="var(--hero)">Deterministic</text>
    <text x="1010" y="270" font-size="11.5" text-anchor="middle">3 phép chấm máy</text>
    <text x="1010" y="292" font-size="13" text-anchor="middle" font-weight="700" id="t_det">·</text>
    <g class="dim">
      <text x="1186" y="252" font-size="12.5" text-anchor="middle" font-weight="700" fill="var(--hero)">LLM-as-judge</text>
      <text x="1186" y="270" font-size="11.5" text-anchor="middle">was it good?</text>
      <text x="1186" y="292" font-size="13" text-anchor="middle" font-weight="700">chưa lắp</text>
    </g>
    <text x="1093" y="371" font-size="13.5" text-anchor="middle" font-weight="700">Observe &amp; Diagnose</text>
    <text x="1093" y="390" font-size="11.5" text-anchor="middle" id="t_obs">·</text>
    <g class="dim">
      <text x="1092" y="481" font-size="12.5" text-anchor="middle" font-weight="700">Gate</text>
      <text x="1092" y="497" font-size="10" text-anchor="middle">chưa lắp</text>
      <text x="1200" y="482" font-size="11" text-anchor="middle" fill="var(--muted)">pass</text>
      <text x="1092" y="596" font-size="14" text-anchor="middle" font-weight="700">Release</text>
      <text x="1092" y="616" font-size="11.5" text-anchor="middle">make release — Đợt 3</text>
      <text x="1092" y="632" font-size="11.5" text-anchor="middle">luật · skill · gate bản mới</text>
      <text x="712" y="384" font-size="11.5" text-anchor="middle" fill="var(--blue)" transform="rotate(-24 712 384)">improved prompt + config</text>
    </g>
  </g>
</svg>"""


def render(sessions: list[dict]) -> str:
    data = json.dumps(sessions, ensure_ascii=False)
    options = "".join(
        f'<option value="{s["id"]}">{(s["end"] or "")[5:16].replace("T", " ")} · '
        f'{s["mo_ta"][:64]}</option>'
        for s in sessions
    )
    js = """
const S = %DATA%;
const byId = Object.fromEntries(S.map(s => [s.id, s]));
function set(id, txt){ const el = document.getElementById(id); if (el) el.textContent = txt; }
function dur(p){ return p > 120 ? Math.round(p/60) + " giờ (phiên kéo dài)" : p + " phút"; }
function bind(s){
  set("t_gw", s.n_lenh + " lệnh");
  set("t_um", "User message · " + s.n_lenh);
  set("t_ch", "Chat history · " + s.su_kien + " dòng");
  set("t_wm", (s.mem_recall + s.n_read) + " mục nạp · " + s.n_read + " file đọc");
  set("t_model", s.model);
  set("t_think", s.n_think + " lượt suy nghĩ");
  const t = s.tools_top;
  set("t_tool1", t[0] ? t[0][0] + " × " + t[0][1] : "—");
  set("t_tool2", t[1] ? t[1][0] + " × " + t[1][1] : "");
  set("t_tool3", t[2] ? t[2][0] + " × " + t[2][1] : "");
  set("t_toolx", s.tools_total + " lần gọi · " + s.tools_khac + " tool khác");
  set("t_reply", "× " + s.n_reply);
  set("t_gate", s.mem_recall + " memory · " + s.skills_n + " skill");
  set("t_proc", s.skills_n ? s.skills_n + " skill · " + s.skills : "0 skill kích hoạt");
  set("t_sem", s.mem_recall + " nhắc · " + s.mem_write + " ghi mới");
  set("t_epi", s.n_compact + " compact/summary");
  set("t_db", s.su_kien + " sự kiện · " + s.id8);
  set("t_trace", "luot-viec.jsonl · phiên này: " + (s.viols !== undefined ? "đã ghi vết" : "chưa"));
  set("t_det", s.viols + " vi phạm");
  set("t_obs", s.tokens_out + " tokens ra · " + dur(s.phut) + " · " + s.viols + " vi phạm");
  document.getElementById("sessmeta").textContent =
    s.id8 + " · " + s.n_lenh + " lệnh · " + s.tools_total + " tool call · " + dur(s.phut);
  const p = new URLSearchParams(location.search); p.set("s", s.id);
  history.replaceState(null, "", "?" + p);
}
const sel = document.getElementById("sess");
sel.addEventListener("change", () => bind(byId[sel.value]));
const want = new URLSearchParams(location.search).get("s");
if (want && byId[want]) sel.value = want;
bind(byId[sel.value]);
""".replace("%DATA%", data)

    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PROTOTYPE — bóc log phiên vào sơ đồ QN OS</title><style>{CSS}</style></head>
<body>
<header>
  <h1><span class="hl">qnos-harness</span> — the readable QN OS</h1>
  <p class="tag">Một phiên Claude Code bóc vào từng phần: <b>Harness · Loop · Memory · Eval</b>.</p>
  <div class="legend">
    <b><span class="sw" style="border-color:var(--red)"></span>Harness (máy Giám đốc)</b>
    <b><span class="sw" style="border-color:var(--orange)"></span>The Loop</b>
    <b><span class="sw" style="border-color:var(--blue)"></span>LLM Ops (cải tiến harness)</b>
    <b><span class="sw" style="border-color:var(--hero)"></span>Hero moment</b>
    <span class="protopill">Prototype</span>
  </div>
  <div class="sessrow">
    <label for="sess">Phiên:</label>
    <select id="sess">{options}</select>
    <span class="sessmeta" id="sessmeta"></span>
  </div>
</header>
<div class="frame">{svg_arch()}</div>
<script>{js}</script></body></html>"""


def main() -> None:
    sessions = load_sessions()
    DASHBOARD_DIR.mkdir(exist_ok=True)
    out = DASHBOARD_DIR / "prototype-so-do-qnos.html"
    out.write_text(render(sessions), encoding="utf-8")
    print(f"✓ prototype → {out} ({len(sessions)} phiên trong bộ chọn)")


if __name__ == "__main__":
    main()
