"""Dashboard local — đọc traces/luot-viec.jsonl, sinh dashboard/index.html.

Tab chính "Tổng quan" là sơ đồ kiến trúc (Harness · Loop · Memory · LLM Ops)
theo bố cục qnos-agent, MỖI Ô BẤM ĐƯỢC: bấm ô nào thì panel dưới hiện định
nghĩa của ô đó + số thật của phiên đang chọn + nhiệm vụ. Bộ chọn phiên ở đầu
trang; đổi phiên thì mọi ô và panel đổi theo. Dưới là bảng vi phạm + bảng
phiên. Trang tĩnh, không backend — `make dashboard` sinh lại là cách làm mới.

Chạy: python3 -m llmops.dashboard
"""

from __future__ import annotations

import datetime
import html
import json

from llmops.config import DASHBOARD_DIR, DASHBOARD_FILE, MAX_PICKER, TRACE_FILE

# Design token chép từ qnos ops/static (shell) + màu vùng của sơ đồ. Phông chữ
# sơ đồ để sans sạch (Giám đốc cho phép không bám phông vẽ tay).
CSS = """
:root{
  --bg:#fafaf9;--panel:#ffffff;--line:#e7e6e4;--line2:#d9d8d5;
  --ink:#21201d;--ink2:#6f6e69;--ink3:#a3a29d;
  --accent:#5e6ad2;--accent-soft:#eef0fb;
  --good:#1f7a4d;--good-soft:#e8f4ee;--bad:#c0392b;--bad-soft:#faeceb;
  --mono:ui-monospace,'SF Mono',Menlo,monospace;
  --canvas:#fbfaf7;--paper:#ffffff;--muted:#6b6863;
  --red:#e03131;--red-soft:#ffe9e9;--orange:#e8850a;--green:#2f9e44;--green-soft:#e8f4ee;
  --pink:#8a3ffc;--pink-soft:#efe4ff;--grey:#9aa0a6;--grey-soft:#f0efeb;
  --blue:#1971c2;--hero:#8a3ffc;--hero-soft:#efe4ff;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#101012;--panel:#18181b;--line:#26262a;--line2:#333338;
  --ink:#ececea;--ink2:#96959f;--ink3:#5f5e66;
  --accent:#7c8aec;--accent-soft:#20223a;
  --good:#4cc38a;--good-soft:#12291d;--bad:#e5655a;--bad-soft:#331714;
  --canvas:#141416;--paper:#1d1d20;--muted:#9a968f;
  --red:#ff6b6b;--red-soft:#3a1f22;--orange:#ffa94d;--green:#69db7c;--green-soft:#14331d;
  --pink:#c29bff;--pink-soft:#2a1f3d;--grey:#8b9096;--grey-soft:#26262a;
  --blue:#74b3f0;--hero:#c29bff;--hero-soft:#2a1f3d;
}}
*{box-sizing:border-box;margin:0}
body{background:var(--bg);color:var(--ink);
     font:14px/1.55 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
     display:flex;height:100vh;overflow:hidden}
nav{width:210px;flex-shrink:0;border-right:1px solid var(--line);padding:20px 12px;height:100vh;overflow-y:auto}
.brand{font-weight:650;font-size:15px;padding:0 10px 4px}
.brand small{display:block;color:var(--ink3);font-weight:400;font-size:11px;margin-top:2px}
nav a{display:flex;justify-content:space-between;align-items:center;color:var(--ink2);
      text-decoration:none;padding:6px 10px;border-radius:6px;font-size:13.5px;margin-top:2px}
nav a:hover{background:var(--panel);color:var(--ink)}
nav a.on{background:var(--accent-soft);color:var(--accent);font-weight:550}
nav .n{font-size:11px;color:var(--ink3);font-variant-numeric:tabular-nums}
nav .grp{font-size:10.5px;text-transform:uppercase;letter-spacing:.09em;color:var(--ink3);padding:16px 10px 4px}
main{flex:1;min-width:0;height:100vh;overflow-y:auto;padding:0 36px 40px}
.pagehead{position:sticky;top:0;z-index:6;background:var(--bg);padding:26px 0 10px;border-bottom:1px solid var(--line);margin-bottom:16px}
h1{font-size:17px;font-weight:600;margin-bottom:2px}
.sub{color:var(--ink3);font-size:12px;font-family:var(--mono)}
h2{font-size:11px;text-transform:uppercase;letter-spacing:.09em;color:var(--ink2);font-weight:600;margin:26px 0 10px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(126px,1fr));gap:10px}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.tile b{font-size:19px;font-weight:600;font-variant-numeric:tabular-nums;display:block}
.tile b.money{color:var(--good)} .tile b.hot{color:var(--bad)}
.tile span{color:var(--ink2);font-size:11.5px}
.splitbar{display:flex;height:26px;border-radius:6px;overflow:hidden;border:1px solid var(--line);margin-top:2px}
.splitbar div{display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:600;color:#fff;min-width:0;overflow:hidden;white-space:nowrap}
.seg-skip{background:var(--accent)} .seg-ret{background:#c8951f}
.meta{color:var(--ink3);font-size:11.5px;margin-top:6px}
.sessrow{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:2px 0 10px}
.sessrow label{font-size:12.5px;color:var(--ink2);font-weight:600}
select{background:var(--panel);color:var(--ink);border:1px solid var(--line2);border-radius:8px;padding:7px 10px;font-size:13px;max-width:540px}
select:focus{border-color:var(--accent);outline:none}
.sessmeta{font-size:12px;color:var(--ink3);font-family:var(--mono)}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--ink3);margin:0 0 10px}
.legend b{display:inline-flex;align-items:center;gap:6px;font-weight:500;color:var(--ink2)}
.sw{width:12px;height:12px;border-radius:3px;border:2px solid}
.frame{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:var(--canvas);padding:8px}
.frame svg{width:100%;min-width:1120px;height:auto;display:block;font-family:-apple-system,system-ui,sans-serif}
.hit{fill:var(--accent);opacity:0;cursor:pointer;transition:opacity .12s}
.hit:hover{opacity:.13}
.hit.hot{opacity:.2}
.dim{opacity:.42}
#stage{display:flex;gap:16px;align-items:flex-start;margin-top:4px}
#stage .frame{flex:1;min-width:0}
#sidelog{display:none;width:452px;flex-shrink:0;position:sticky;top:12px;max-height:84vh;overflow:auto;
   background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--accent);
   border-radius:12px;padding:14px 16px}
#stage.open #sidelog{display:block}
#sidelog .dh{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;
   font-size:15px;font-weight:600;margin-bottom:6px}
#sidelog .dsub{font-size:11.5px;color:var(--ink3);font-weight:400}
.panelclose{background:none;border:1px solid var(--line2);border-radius:6px;color:var(--ink2);
   width:26px;height:26px;flex-shrink:0;cursor:pointer;font-size:14px;line-height:1}
.panelclose:hover{border-color:var(--accent);color:var(--accent)}
@media(max-width:1120px){#stage{flex-direction:column}#stage.open #sidelog{width:100%;position:static;max-height:none}}
.lg-list{display:flex;flex-direction:column;gap:4px;margin-top:8px}
.lg{font-size:12px;font-family:var(--mono);color:var(--ink2);padding:5px 9px;background:var(--bg);
    border:1px solid var(--line);border-radius:6px;word-break:break-word;line-height:1.45}
.lg b{color:var(--accent);font-weight:600} .lg b.bad{color:var(--bad)} .lg span{color:var(--ink3)}
a.lg{display:flex;align-items:center;justify-content:space-between;gap:10px;text-decoration:none;cursor:pointer}
a.lg:hover{border-color:var(--accent);background:var(--accent-soft);color:var(--ink)}
a.lg .arw{color:var(--accent);flex-shrink:0;font-size:13px}
.lg-more{font-size:11.5px;color:var(--ink3);margin-top:8px}
.lg-empty{font-size:12.5px;color:var(--ink3);margin-top:8px;font-style:italic}
.drawer{position:fixed;top:0;right:0;width:min(660px,94vw);height:100vh;background:var(--panel);
   border-left:1px solid var(--line2);z-index:40;transform:translateX(100%);transition:transform .2s ease;
   overflow-y:auto;padding:18px 22px}
.drawer.open{transform:translateX(0)}
.drawer-head{display:flex;justify-content:space-between;align-items:center;font-weight:600;font-size:15px;
   margin-bottom:4px;position:sticky;top:0;background:var(--panel);padding-bottom:8px}
.drawer-head button{background:none;border:1px solid var(--line2);border-radius:6px;color:var(--ink2);
   width:28px;height:28px;cursor:pointer;font-size:15px}
.dz{font-size:10.5px;text-transform:uppercase;letter-spacing:.07em;color:var(--accent);font-weight:600;
   margin:16px 0 6px;padding-bottom:4px;border-bottom:1px solid var(--line)}
.dcard{border:1px solid var(--line);border-radius:8px;padding:11px 13px;margin-bottom:8px}
.dcn{font-weight:600;font-size:13.5px;margin-bottom:5px}
.dcr{display:grid;grid-template-columns:96px 1fr;gap:9px;font-size:12.5px;padding:2px 0;line-height:1.5}
.dcr span{color:var(--ink3);font-size:10.5px;text-transform:uppercase;letter-spacing:.04em;padding-top:2px}
.scrim{position:fixed;inset:0;background:rgba(0,0,0,.4);z-index:39;opacity:0;pointer-events:none;transition:opacity .2s}
.scrim.open{opacity:1;pointer-events:auto}
.toast{position:fixed;bottom:22px;left:50%;transform:translateX(-50%) translateY(20px);background:var(--ink);
   color:var(--bg);padding:9px 16px;border-radius:8px;font-size:13px;opacity:0;pointer-events:none;
   transition:.2s;z-index:60;max-width:82vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.toast.show{opacity:1;transform:translateX(-50%) translateY(0)}
.scrolly{max-height:60vh;overflow:auto;border:1px solid var(--line);border-radius:8px;background:var(--panel);margin-top:6px}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
tr:last-child td{border-bottom:none}
.scrolly th{position:sticky;top:0;background:var(--panel);color:var(--ink3);font-size:10.5px;
   text-transform:uppercase;letter-spacing:.07em;font-weight:600;z-index:1}
.defs th,.defs td{font-size:12.5px;vertical-align:top;line-height:1.5}
.defs .zone td{background:var(--accent-soft);color:var(--accent);font-weight:600;font-size:10.5px;
   text-transform:uppercase;letter-spacing:.07em;padding:6px 10px}
.defs .pn{font-weight:600;white-space:nowrap} .defs .dt{color:var(--ink3);font-family:var(--mono);font-size:11px}
.defs .na{color:var(--ink3);font-style:italic}
.pill{font-size:11.5px;padding:2px 9px;border-radius:99px;font-weight:600}
.pill.pass{background:var(--good-soft);color:var(--good)}
.pill.fail{background:var(--bad-soft);color:var(--bad)}
.pill.skip{background:var(--accent-soft);color:var(--accent)}
.mono{font-family:var(--mono);font-size:11.5px;color:var(--ink2)} .u{font-weight:550}
.card{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px 15px;margin-top:10px;font-size:12.5px}
.dot{width:7px;height:7px;border-radius:99px;display:inline-block;background:var(--good);vertical-align:middle}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
.live .dot{animation:pulse 2s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){.live .dot{animation:none}}
"""

# key · tên hiển thị · định nghĩa (docstring mã qnos) · data tĩnh (mô tả) · nhiệm vụ.
# Định nghĩa tra từ mã nguồn qnos; cột data tra từ collector.py — không từ trí nhớ.
# Zone = dòng tiêu đề nhóm. Cùng lúc phục vụ: bảng định nghĩa + panel bấm-ô + màu vùng.
_PARTS = [
    ("zone", "Harness — máy Giám đốc (Claude Code + Fable)", "", "", ""),
    ("gateway", "Gateway Interface",
     "Cửa tin nhắn đi vào agent (qnos: CLI · voice · web). QN OS chỉ có một cửa: Claude Code trong Obsidian.",
     "Số câu lệnh Giám đốc gõ — đếm message vai user không phải khối system-reminder.",
     "Điểm việc đi vào phiên."),
    ("working", "Working Memory",
     "Ngữ cảnh dựng lại MỖI LƯỢT rồi bỏ (qnos runtime/session.py): system prompt + facts/episodes đã qua cổng + chat history + tin nhắn mới.",
     "Số mục nạp = số lần bộ nhớ được nhắc + số file được đọc vào ngữ cảnh; kèm số file đọc.",
     "Gói ngữ cảnh đưa cho model mỗi lượt."),
    ("um", "User message",
     "Tin nhắn mới của Giám đốc trong lượt.",
     "Đếm bằng số câu lệnh của phiên.",
     "Đầu vào một lượt."),
    ("sys", "System prompt",
     "Lớp chỉ dẫn CỐ ĐỊNH định hình agent (qnos: file SOUL.md). Ở Claude Code = bộ chỉ dẫn harness của Anthropic (mô tả tool + quy tắc); CLAUDE.md là luật user/project chèn qua system-reminder, KHÁC vai system.",
     "Không có số theo phiên: transcript KHÔNG có vai system (đã kiểm) — system prompt không ghi vào log.",
     "Định hình cách agent hành xử."),
    ("chat", "Chat history",
     "Các lượt trước trong cùng phiên.",
     "Tổng số dòng log của phiên (mỗi dòng một message / kết quả tool).",
     "Cho model nhớ mạch hội thoại."),
    ("zone", "The Loop — vòng observe → reason → act → repeat (qnos loop/agent.py)", "", "", ""),
    ("agent", "LLM agent",
     "Bộ não chạy vòng lặp; dừng khi model thôi gọi tool hoặc chạm trần số vòng (end-loop guardrails).",
     "Model thật (đọc trường model của message assistant, bỏ synthetic) + số lượt suy nghĩ = số message assistant.",
     "Suy nghĩ và quyết gọi tool hay trả lời."),
    ("tools", "Agentic Tools",
     "Công cụ agent gọi để hành động (qnos ví dụ: create_event…; ở đây là tool thật của Claude Code).",
     "3 tool gọi nhiều nhất + tổng lần gọi — đếm mọi block tool_use trong log.",
     "Tay chân của agent: đọc, sửa, chạy lệnh."),
    ("reply", "Reply",
     "Trả lời cuối lượt cho người khi model thôi gọi tool.",
     "Số lần trả lời = message assistant có chữ mà không kèm tool.",
     "Kết một lượt việc."),
    ("gate", "Retrieval Gate",
     "Ô anh hùng của qnos (memory/retrieval_gate.py): model rẻ quyết CÓ cần lục bộ nhớ không, fails-open. Claude Code không có cổng model-rẻ → map thành cổng nạp bộ nhớ THẬT của Claude Code.",
     "Số memory được nhắc + số skill tự kích hoạt trong phiên.",
     "Chỉ nạp bộ nhớ / skill khi lượt việc cần."),
    ("zone", "Memory — ba trụ bộ nhớ (qnos memory/__init__.py)", "", "", ""),
    ("proc", "Procedural",
     "'How to act' — file SKILL.md. Ở QN OS = skill trong 05 Skills + .claude/skills.",
     "Số skill + tên skill kích hoạt (tool Skill + slash-command, đã bỏ lệnh CLI built-in như /compact).",
     "Dạy agent quy trình làm từng loại việc."),
    ("sem", "Semantic",
     "'What is durably true' — bảng fact (qnos: SQLite FTS5). Ở QN OS = bộ nhớ Claude (thư mục memory/ + MEMORY.md).",
     "Số lần nhắc + số lần ghi bộ nhớ mới (Write/Edit vào đường dẫn /memory/).",
     "Giữ sự thật bền: ai, dự án, sở thích."),
    ("epi", "Episodic",
     "'What happened, when' — bảng episode (qnos). Ở QN OS = transcript phiên cũ + tóm tắt phiên.",
     "Số lần nén hội thoại / tóm tắt (đếm dấu 'Compacted' + dòng summary).",
     "Nhớ chuyện đã xảy ra theo thời gian."),
    ("db", "transcript .jsonl",
     "File log phiên Claude Code tự ghi — thay cho state.db của qnos; là nguồn sự thật để LLMops bóc.",
     "Tổng số sự kiện của phiên + mã phiên.",
     "Lưu mọi message/tool call để quan sát lại."),
    ("zone", "LLM Ops — vòng cải tiến offline (quan sát mỗi phiên)", "", "", ""),
    ("trace", "Trace",
     "Một vết mỗi phiên, 'what happened in order' (qnos ops/tracing.py). Ở đây = traces/luot-viec.jsonl.",
     "Phiên này đã ghi vết hay chưa.",
     "Ghi lại phiên để chấm và soi."),
    ("det", "Deterministic",
     "Unit test 0/1, phải đậu 100% mới cho phát hành (qnos ops/release_gate.py). Ở đây = 3 phép chấm máy: bảo mật · format · tra-trước-viết.",
     "Số vi phạm bắt được trong phiên.",
     "Bắt lỗi máy đo được, không cãi."),
    ("judge", "LLM-as-judge",
     "Giám khảo model chấm 'was it good?' theo điểm. Ở qnos-harness CHƯA LẮP — Đợt 3.",
     "chưa lắp",
     "Chấm 2 mục cần đọc hiểu: vai đúng chất · xử lý thiếu dữ liệu."),
    ("obs", "Observe & Diagnose",
     "Số vận hành để soi chỗ hỏng (qnos: tokens · latency · cost). Bỏ cost vì chạy subscription.",
     "Tokens ra + thời lượng phiên + số vi phạm.",
     "Nhìn phiên tốn bao nhiêu, hỏng ở đâu."),
    ("release", "Gate · Release",
     "Cổng phát hành: bộ đề đậu + Giám đốc duyệt → phát hành bản luật/skill/gate mới. CHƯA LẮP — Đợt 3.",
     "chưa lắp",
     "Đóng vòng học: chỉ đổi khi đã kiểm."),
]

# Toạ độ ô bấm-được (overlay trong suốt phủ lên hình): key · x · y · w · h
_HITS = [
    ("gateway", 40, 92, 300, 86), ("um", 58, 244, 176, 30), ("sys", 58, 284, 176, 28),
    ("chat", 58, 320, 176, 28), ("working", 300, 266, 128, 66), ("agent", 428, 230, 184, 80),
    ("tools", 600, 120, 216, 104), ("reply", 754, 250, 72, 42), ("gate", 208, 388, 184, 84),
    ("proc", 40, 516, 224, 104), ("sem", 300, 516, 224, 104), ("epi", 560, 516, 224, 104),
    ("db", 646, 664, 88, 64), ("trace", 928, 118, 330, 64), ("det", 922, 216, 176, 92),
    ("judge", 1104, 216, 164, 92), ("obs", 928, 346, 330, 58),
    ("release", 1014, 440, 156, 72), ("release", 946, 560, 292, 86),
]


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
    tot = n_sach + n_ban
    if not tot:
        return '<div class="splitbar"><div class="seg-skip" style="width:100%;opacity:.35"></div></div>'
    pct = round(100 * n_sach / tot)

    def seg(cls, n, label, p):
        return f'<div class="{cls}" style="width:{p}%">{f"{n} {label}" if p >= 14 else ""}</div>'

    return (
        '<div class="splitbar">'
        + seg("seg-skip", n_sach, "phiên sạch", pct)
        + seg("seg-ret", n_ban, "có vi phạm", 100 - pct)
        + f'</div><div class="meta">{pct}% phiên không dính vi phạm nào'
        " — bốn phép chấm: bảo mật · format · tra trước khi viết · mã EA</div>"
    )


def _diagram_records(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        if not (r.get("cau_lenh_user") or r.get("tools_total")):
            continue
        out.append({
            "id": r["phien"], "id8": r["phien"][:8], "end": r.get("ket_thuc") or "",
            "log_path": r.get("log_path", ""),
            "mo_ta": r.get("mo_ta") or "(phiên nền — không có câu lệnh)",
            "n_lenh": r.get("cau_lenh_user", 0), "su_kien": r.get("su_kien", 0),
            "model": r.get("model", "?"), "n_think": r.get("n_think", 0),
            "n_reply": r.get("n_reply", 0), "n_read": r.get("n_read", 0),
            "tools_top": r.get("tools_top", []), "tools_total": r.get("tools_total", 0),
            "tools_khac": r.get("tools_khac", 0), "mem_recall": r.get("mem_recall", 0),
            "mem_write": r.get("mem_write", 0), "skills_n": r.get("skills_n", 0),
            "skills": r.get("skills", ""), "n_compact": r.get("n_compact", 0),
            "tokens_out": r.get("tokens_out", "0"), "phut": r.get("phut", 0),
            "viols": len(r.get("vi_pham", [])),
            "chi_tiet": r.get("chi_tiet", {}),
            "viph": [{"loai": v["loai"], "chi_tiet": v["chi_tiet"], "duong_dan": v["duong_dan"]}
                     for v in r.get("vi_pham", [])],
        })
    return out[:MAX_PICKER]


def _svg_arch() -> str:
    """Sơ đồ phẳng (bỏ nét vẽ tay) — bố cục kiến trúc qnos. Mỗi ô có overlay
    trong suốt bấm được (nhóm cuối). Ô chưa build (LLM-as-judge · Gate · Release)
    để class dim + nhãn 'chưa lắp'. <text> có id là chỗ JS đổ số phiên đang chọn."""
    hits = "".join(
        f'<rect class="hit" data-part="{k}" onclick="pick(\'{k}\')" '
        f'x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>'
        for k, x, y, w, h in _HITS
    )
    return f"""<svg viewBox="0 0 1300 820" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 1 L9 5 L0 9" fill="none" stroke="var(--ink)" stroke-width="1.6"/>
    </marker>
  </defs>
  <g stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="20" width="848" height="776" rx="14" fill="none" stroke="var(--red)" stroke-width="2.4"/>
    <rect x="40" y="92" width="300" height="86" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="56" y="132" width="190" height="30" rx="6" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.4"/>
    <rect x="40" y="226" width="500" height="132" rx="12" fill="none" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="58" y="244" width="176" height="30" rx="6" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.4"/>
    <rect x="58" y="284" width="176" height="28" rx="6" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="58" y="320" width="176" height="28" rx="6" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="300" y="266" width="128" height="66" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="420" y="96" width="416" height="248" rx="14" fill="none" stroke="var(--orange)" stroke-width="2.4"/>
    <rect x="600" y="120" width="216" height="104" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <ellipse cx="520" cy="270" rx="92" ry="40" fill="var(--pink-soft)" stroke="var(--pink)" stroke-width="1.8"/>
    <rect x="754" y="250" width="72" height="42" rx="8" fill="var(--green-soft)" stroke="var(--green)" stroke-width="1.6"/>
    <path d="M300 388 L392 430 L300 472 L208 430 Z" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="2"/>
    <rect x="40" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="300" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="560" y="516" width="224" height="104" rx="12" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <g fill="var(--grey-soft)" stroke="var(--line2)" stroke-width="1.4">
      <ellipse cx="690" cy="676" rx="44" ry="12"/>
      <path d="M646 676 v40 a44 12 0 0 0 88 0 v-40"/>
      <ellipse cx="690" cy="716" rx="44" ry="12" fill="none"/>
    </g>
    <rect x="900" y="40" width="384" height="640" rx="14" fill="none" stroke="var(--blue)" stroke-width="2.4"/>
    <rect x="928" y="118" width="330" height="64" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <rect x="922" y="216" width="176" height="92" rx="10" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="1.8"/>
    <rect x="1104" y="216" width="164" height="92" rx="10" fill="var(--hero-soft)" stroke="var(--hero)" stroke-width="1.8" class="dim"/>
    <rect x="928" y="346" width="330" height="58" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4"/>
    <path d="M1092 440 L1170 476 L1092 512 L1014 476 Z" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4" class="dim"/>
    <rect x="946" y="560" width="292" height="86" rx="10" fill="var(--paper)" stroke="var(--line2)" stroke-width="1.4" class="dim"/>
    <g fill="none" stroke="var(--ink3)" stroke-width="1.5" marker-end="url(#ah)">
      <path d="M208 259 C250 262 270 285 298 292"/><path d="M234 298 L298 298"/>
      <path d="M208 334 C250 330 270 316 298 306"/><path d="M428 300 C455 300 470 282 480 276"/>
      <path d="M560 240 C610 205 640 200 660 224"/><path d="M712 224 C700 250 680 258 612 268"/>
      <path d="M612 276 C680 280 720 274 752 272"/><path d="M790 292 C800 420 740 560 700 662"/>
      <path d="M300 388 L346 340" stroke-dasharray="6 4"/><path d="M180 516 C220 490 270 470 288 456"/>
      <path d="M360 516 C340 500 322 486 306 470" stroke-dasharray="6 4"/>
      <path d="M600 516 C480 496 360 470 318 452" stroke-dasharray="6 4"/>
      <path d="M826 268 C868 260 895 210 926 176"/><path d="M1010 182 L1010 214"/>
      <path d="M1010 308 C1030 322 1050 330 1080 344"/><path d="M1093 404 L1093 438" class="dim"/>
      <path d="M1092 512 L1092 558" class="dim"/><path d="M1186 182 L1186 214" class="dim"/>
      <path d="M1186 308 C1160 322 1140 330 1108 344" class="dim"/>
    </g>
    <path d="M946 600 C700 560 700 360 838 300" fill="none" stroke="var(--blue)" stroke-width="1.5" stroke-dasharray="7 5" marker-end="url(#ah)" class="dim"/>
  </g>
  <g fill="var(--ink)">
    <text x="40" y="58" font-size="22" font-weight="700" fill="var(--red)">Harness</text>
    <text x="40" y="78" font-size="12.5" fill="var(--red)">Claude Code + Fable — máy Giám đốc</text>
    <text x="52" y="116" font-size="13.5" font-weight="600" fill="var(--green)">Gateway Interface</text>
    <text x="151" y="152" font-size="12.5" text-anchor="middle">Claude Code · Obsidian</text>
    <text x="332" y="152" font-size="12" text-anchor="end" id="t_gw">·</text>
    <text x="48" y="214" font-size="13.5" font-weight="600">Ephemeral Agent Run — mỗi lượt dựng lại</text>
    <text x="146" y="263" font-size="12.5" text-anchor="middle" id="t_um">User message</text>
    <text x="146" y="302" font-size="12" text-anchor="middle">System prompt · chỉ dẫn cố định</text>
    <text x="146" y="338" font-size="12.5" text-anchor="middle" id="t_ch">Chat history</text>
    <text x="364" y="291" font-size="12.5" text-anchor="middle" font-weight="600">Working</text>
    <text x="364" y="307" font-size="12.5" text-anchor="middle" font-weight="600">Memory</text>
    <text x="364" y="324" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_wm">·</text>
    <text x="436" y="128" font-size="20" font-weight="700" fill="var(--orange)">Loop</text>
    <text x="708" y="142" font-size="13" text-anchor="middle" font-weight="600">Agentic Tools</text>
    <text x="708" y="164" font-size="12" text-anchor="middle" id="t_tool1">·</text>
    <text x="708" y="182" font-size="12" text-anchor="middle" id="t_tool2">·</text>
    <text x="708" y="200" font-size="12" text-anchor="middle" id="t_tool3">·</text>
    <text x="708" y="217" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_toolx">·</text>
    <text x="520" y="262" font-size="13" text-anchor="middle" font-weight="600">LLM agent</text>
    <text x="520" y="280" font-size="11.5" text-anchor="middle" id="t_model">·</text>
    <text x="520" y="296" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_think">·</text>
    <text x="576" y="212" font-size="11" text-anchor="middle" fill="var(--muted)">tool calls</text>
    <text x="688" y="238" font-size="11" text-anchor="middle" fill="var(--muted)">result</text>
    <text x="790" y="268" font-size="12.5" text-anchor="middle" font-weight="600">Reply</text>
    <text x="790" y="284" font-size="10.5" text-anchor="middle" id="t_reply">·</text>
    <text x="300" y="422" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">Retrieval</text>
    <text x="300" y="438" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">Gate</text>
    <text x="300" y="490" font-size="11" text-anchor="middle" fill="var(--hero)" font-weight="600" id="t_gate">·</text>
    <text x="352" y="360" font-size="10.5" fill="var(--muted)">only if needed</text>
    <text x="152" y="546" font-size="13.5" text-anchor="middle" font-weight="600">Procedural</text>
    <text x="152" y="566" font-size="11.5" text-anchor="middle">how to act · SKILL.md</text>
    <text x="152" y="588" font-size="11.5" text-anchor="middle" id="t_proc">·</text>
    <text x="152" y="606" font-size="10.5" text-anchor="middle" fill="var(--red)">05 Skills · .claude/skills</text>
    <text x="412" y="546" font-size="13.5" text-anchor="middle" font-weight="600">Semantic</text>
    <text x="412" y="566" font-size="11.5" text-anchor="middle">durable facts · memory Claude</text>
    <text x="412" y="588" font-size="11.5" text-anchor="middle" id="t_sem">·</text>
    <text x="412" y="606" font-size="10.5" text-anchor="middle" fill="var(--red)">memory/ + MEMORY.md</text>
    <text x="672" y="546" font-size="13.5" text-anchor="middle" font-weight="600">Episodic</text>
    <text x="672" y="566" font-size="11.5" text-anchor="middle">past chats · tóm tắt phiên</text>
    <text x="672" y="588" font-size="11.5" text-anchor="middle" id="t_epi">·</text>
    <text x="672" y="606" font-size="10.5" text-anchor="middle" fill="var(--muted)">transcript cũ + summary</text>
    <text x="690" y="650" font-size="11" text-anchor="middle" fill="var(--red)">transcript .jsonl — log phiên</text>
    <text x="690" y="700" font-size="10.5" text-anchor="middle" fill="var(--muted)" id="t_db">·</text>
    <text x="300" y="700" font-size="11.5" text-anchor="middle" fill="var(--muted)">(Consolidation + Summarizer đã bỏ —</text>
    <text x="300" y="717" font-size="11.5" text-anchor="middle" fill="var(--muted)">chưng cất giao cho Vòng học bên LLM Ops)</text>
    <text x="928" y="76" font-size="20" font-weight="700" fill="var(--blue)">LLM Ops</text>
    <text x="928" y="96" font-size="12" fill="var(--muted)">vòng cải tiến offline</text>
    <text x="1093" y="144" font-size="13.5" text-anchor="middle" font-weight="600">Trace</text>
    <text x="1093" y="164" font-size="11" text-anchor="middle" id="t_trace">·</text>
    <text x="1010" y="250" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">Deterministic</text>
    <text x="1010" y="268" font-size="11" text-anchor="middle">3 phép chấm máy</text>
    <text x="1010" y="290" font-size="12.5" text-anchor="middle" font-weight="700" id="t_det">·</text>
    <g class="dim">
      <text x="1186" y="250" font-size="12" text-anchor="middle" font-weight="600" fill="var(--hero)">LLM-as-judge</text>
      <text x="1186" y="268" font-size="11" text-anchor="middle">was it good?</text>
      <text x="1186" y="290" font-size="12.5" text-anchor="middle" font-weight="700">chưa lắp</text>
    </g>
    <text x="1093" y="369" font-size="13" text-anchor="middle" font-weight="600">Observe &amp; Diagnose</text>
    <text x="1093" y="388" font-size="11" text-anchor="middle" id="t_obs">·</text>
    <g class="dim">
      <text x="1092" y="481" font-size="12" text-anchor="middle" font-weight="600">Gate</text>
      <text x="1092" y="497" font-size="10" text-anchor="middle">chưa lắp</text>
      <text x="1092" y="596" font-size="13.5" text-anchor="middle" font-weight="600">Release</text>
      <text x="1092" y="616" font-size="11" text-anchor="middle">make release — Đợt 3</text>
    </g>
  </g>
  <g>{hits}</g>
</svg>"""


def _dinh_nghia_drawer() -> str:
    """Nội dung side menu: định nghĩa từng phần (là gì · chứa data gì · nhiệm vụ),
    xếp thành thẻ theo vùng cho vừa cột hẹp của drawer."""
    out = []
    for key, name, dn, data, nv in _PARTS:
        if key == "zone":
            out.append(f'<div class="dz">{_esc(name)}</div>')
            continue
        out.append(
            f'<div class="dcard"><div class="dcn">{_esc(name)}</div>'
            f'<div class="dcr"><span>Là gì</span><div>{_esc(dn)}</div></div>'
            f'<div class="dcr"><span>Chứa data gì</span><div>{_esc(data)}</div></div>'
            f'<div class="dcr"><span>Nhiệm vụ</span><div>{_esc(nv)}</div></div></div>'
        )
    return "".join(out)


def _parts_map() -> dict:
    return {k: {"label": name, "dn": dn, "nv": nv}
            for k, name, dn, data, nv in _PARTS if k != "zone"}


def _diagram_js(sessions: list[dict]) -> str:
    js = r"""
const S = %DATA%;
const PARTS = %PARTS%;
const byId = Object.fromEntries(S.map(s => [s.id, s]));
let cur = null, picked = null;
function set(id, t){ const el = document.getElementById(id); if (el) el.textContent = t; }
function dur(p){ return p > 120 ? Math.round(p/60) + " giờ (phiên kéo dài)" : p + " phút"; }
function esc(t){ const d = document.createElement("div"); d.textContent = t == null ? "" : t; return d.innerHTML; }
function lgList(items, fmt){
  if (!items || !items.length) return '<div class="lg-empty">không có mục nào trong log phiên này</div>';
  return '<div class="lg-list">' + items.map(fmt).join("") + "</div>";
}
function note(t){ return '<div class="lg-more">' + t + "</div>"; }
const TRACE = "%TRACE%";
// Mở đúng file/log của mục. File .md trong vault → obsidian:// (Chrome chặn file://→file://,
// nhưng cho phép mở app qua protocol handler). File khác → copy đường dẫn + toast.
function isVaultMd(p){ return !!p && p.slice(-3) === ".md" && p.indexOf("/AI Brain/") !== -1; }
function copyText(t){
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).catch(() => fallbackCopy(t));
  else fallbackCopy(t);
}
function fallbackCopy(t){
  const ta = document.createElement("textarea"); ta.value = t;
  ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta);
  ta.select(); try { document.execCommand("copy"); } catch(e){} ta.remove();
}
function toast(msg){
  let t = document.getElementById("toast");
  if (!t){ t = document.createElement("div"); t.id = "toast"; t.className = "toast"; document.body.appendChild(t); }
  t.textContent = msg; t.classList.add("show");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2400);
}
function lgLink(inner, p){
  if (!p) return '<div class="lg">' + inner + "</div>";
  if (isVaultMd(p))
    return '<a class="lg" href="obsidian://open?path=' + encodeURIComponent(p) + '" title="Mở trong Obsidian: '
      + esc(p) + '">' + inner + ' <span class="arw">↗ Obsidian</span></a>';
  return '<a class="lg" href="#" data-copy="' + esc(p) + '" title="Copy đường dẫn: ' + esc(p) + '">'
    + inner + ' <span class="arw">⧉ copy</span></a>';
}
// log data THẬT của vùng bấm — mỗi mục trỏ tới file/log đúng phần đó
function logData(k, s){
  const c = s.chi_tiet || {};
  switch(k){
    case "gateway": case "um":
      return lgList(c.prompts, p => lgLink(esc(p), s.log_path));
    case "tools":
      return lgList(c.tools, t => lgLink('<b>' + esc(t.t) + "</b> " + esc(t.x), t.p || s.log_path))
        + (s.tools_total > 60 ? note("… hiển thị 60 / " + s.tools_total + " lần gọi") : "");
    case "reply":
      return lgList(c.replies, r => lgLink(esc(r), s.log_path));
    case "working":
      return lgList(c.reads, f => lgLink('<span>' + esc(f) + "</span>", f))
        + note((s.mem_recall + s.n_read) + " mục nạp = " + s.mem_recall + " memory nhắc + " + s.n_read + " file đọc");
    case "proc": case "gate":
      return lgList(c.skills, x => '<div class="lg"><b>' + esc(x) + "</b></div>")
        + (k === "gate" ? note(s.mem_recall + " memory được nhắc trong phiên") : "");
    case "sem":
      return lgList(c.mem_files, f => lgLink('<span>' + esc(f) + "</span>", f))
        + note(s.mem_recall + " lần nhắc · " + s.mem_write + " lần ghi bộ nhớ mới");
    case "epi":
      return lgLink("Mở log gốc phiên (.jsonl)", s.log_path)
        + note(s.n_compact + " lần nén hội thoại / tóm tắt phiên (dấu 'Compacted' + dòng summary)");
    case "det":
      return lgList(s.viph, v => lgLink('<b class="bad">' + esc(v.loai) + "</b> " + esc(v.chi_tiet), v.duong_dan));
    case "db":
      return lgLink("Mở log gốc phiên (.jsonl · file lớn)", s.log_path)
        + note(s.su_kien + " sự kiện · mã phiên " + s.id8 + " · nguồn: transcript của Claude Code");
    case "trace":
      return lgLink("Mở traces/luot-viec.jsonl", TRACE)
        + note("phiên đã ghi một dòng vết trong file này");
    case "obs":
      return note(s.tokens_out + " tokens ra · " + dur(s.phut) + " · " + s.viols + " vi phạm");
    case "agent":
      return lgLink("Mở log gốc phiên (.jsonl)", s.log_path)
        + note("model " + s.model + " · " + s.n_think + " lượt suy nghĩ · " + s.n_reply
        + " lần trả lời (log không tách riêng nội dung từng lượt reasoning)");
    case "sys":
      return note("không có trong log — system prompt của Claude Code cố định, không ghi vào transcript");
    case "chat":
      return lgLink("Mở log gốc phiên (.jsonl)", s.log_path)
        + note(s.su_kien + " dòng log = toàn bộ mạch hội thoại của phiên");
    case "judge": case "release":
      return note("chưa lắp — Đợt 3");
    default: return "";
  }
}
function toggleDrawer(open){
  document.getElementById("drawer").classList.toggle("open", open);
  document.getElementById("scrim").classList.toggle("open", open);
}
function bind(s){
  if (!s) return; cur = s;
  set("t_gw", s.n_lenh + " lệnh");
  set("t_um", "User message · " + s.n_lenh);
  set("t_ch", "Chat history · " + s.su_kien);
  set("t_wm", (s.mem_recall + s.n_read) + " mục · " + s.n_read + " đọc");
  set("t_model", s.model);
  set("t_think", s.n_think + " lượt suy nghĩ");
  set("t_tool1", t0(s,0)); set("t_tool2", t0(s,1)); set("t_tool3", t0(s,2));
  set("t_toolx", s.tools_total + " lần · " + s.tools_khac + " tool khác");
  set("t_reply", "× " + s.n_reply);
  set("t_gate", s.mem_recall + " mem · " + s.skills_n + " skill");
  set("t_proc", s.skills_n ? s.skills_n + " skill" : "0 skill");
  set("t_sem", s.mem_recall + " nhắc · " + s.mem_write + " ghi");
  set("t_epi", s.n_compact + " compact");
  set("t_db", s.su_kien + " sự kiện");
  set("t_trace", "đã ghi vết");
  set("t_det", s.viols + " vi phạm");
  set("t_obs", s.tokens_out + " tok · " + s.viols + " vi phạm");
  const m = document.getElementById("sessmeta");
  if (m) m.textContent = s.id8 + " · " + s.n_lenh + " lệnh · " + s.tools_total + " tool call · " + dur(s.phut);
  if (picked) pick(picked);
  const p = new URLSearchParams(location.search); p.set("s", s.id);
  history.replaceState(null, "", "?" + p);
}
function t0(s,i){ const x = s.tools_top[i]; return x ? x[0] + " × " + x[1] : (i ? "" : "—"); }
function pick(k){
  const p = PARTS[k]; if (!p || !cur) return;
  picked = k;
  document.getElementById("stage").classList.add("open");
  document.querySelectorAll(".hit").forEach(h => h.classList.toggle("hot", h.dataset.part === k));
  document.getElementById("sidelog").innerHTML =
    '<div class="dh"><span>' + p.label + ' <span class="dsub">— log của vùng · phiên ' + cur.id8 + '</span></span>'
    + '<button class="panelclose" onclick="closeSide()" title="Đóng, về full sơ đồ">✕</button></div>'
    + logData(k, cur);
}
function closeSide(){
  picked = null;
  document.getElementById("stage").classList.remove("open");
  document.querySelectorAll(".hit").forEach(h => h.classList.remove("hot"));
}
const sel = document.getElementById("sess");
if (sel){
  sel.addEventListener("change", () => bind(byId[sel.value]));
  const want = new URLSearchParams(location.search).get("s");
  if (want && byId[want]) sel.value = want;
  bind(byId[sel.value]);
}
const ago = document.getElementById("ago");
if (ago){
  const gen = document.body.dataset.gen * 1000;
  const tick = () => { const s = Math.max(0, Math.round((Date.now()-gen)/1000));
    ago.textContent = "cập nhật " + (s<60 ? s+"s" : s<3600 ? Math.round(s/60)+" phút" : Math.round(s/3600)+" giờ") + " trước"; };
  tick(); setInterval(tick, 15000);
}
// mục không phải file .md vault → copy đường dẫn (Chrome không cho mở file:// trực tiếp)
const sidelogEl = document.getElementById("sidelog");
if (sidelogEl) sidelogEl.addEventListener("click", e => {
  const a = e.target.closest("a.lg"); if (!a) return;
  const cp = a.getAttribute("data-copy");
  if (cp){ e.preventDefault(); copyText(cp); toast("Đã copy đường dẫn: " + cp.split("/").pop()); }
});
"""
    return js.replace("%DATA%", json.dumps(sessions, ensure_ascii=False)) \
             .replace("%PARTS%", json.dumps(_parts_map(), ensure_ascii=False)) \
             .replace("%TRACE%", str(TRACE_FILE))


def render(rows: list[dict]) -> str:
    n_phien = len(rows)
    n_lenh = sum(r.get("cau_lenh_user", 0) for r in rows)
    n_tool = sum(r.get("tools_total", 0) for r in rows)
    files = {fp for r in rows for fp in r.get("file_da_ghi", [])}
    viols = [(r, v) for r in rows for v in r.get("vi_pham", [])]
    n_sach = sum(1 for r in rows if not r.get("vi_pham"))
    gen_epoch = int(datetime.datetime.now().timestamp())
    sessions = _diagram_records(rows)

    tiles = "".join(
        f'<div class="tile"><b class="{cls}">{val}</b><span>{label}</span></div>'
        for val, label, cls in [
            (n_phien, "phiên", ""), (n_lenh, "câu lệnh của Giám đốc", ""),
            (n_tool, "tool call", ""), (len(files), "file đã ghi", ""),
            (len(viols), "vi phạm bắt được", "hot" if viols else "money"),
        ]
    )

    options = "".join(
        f'<option value="{_esc(s["id"])}">{_short_ts(s["end"])} · {_esc(s["mo_ta"][:60])}</option>'
        for s in sessions
    )

    if viols:
        viol_rows = "".join(
            f'<tr><td class="mono">{_esc(r["phien"][:8])}<br>{_short_ts(r.get("ket_thuc"))}</td>'
            f"<td>{_pill(v['loai'])}</td><td>{_esc(v['chi_tiet'])}</td>"
            f'<td class="mono">{_esc(v["duong_dan"])}</td></tr>'
            for r, v in viols
        )
        viol_html = (f'<div class="scrolly"><table><tr><th>Phiên</th><th>Loại</th><th>Chi tiết</th>'
                     f"<th>Đường dẫn / lệnh</th></tr>{viol_rows}</table></div>")
    else:
        viol_html = '<div class="card">Không có vi phạm trong khoảng quét.</div>'

    def _sess_row(r: dict) -> str:
        pills = " ".join(_pill(v["loai"]) for v in r.get("vi_pham", [])) or '<span class="pill pass">sạch</span>'
        return (
            f'<tr><td class="mono">{_short_ts(r.get("ket_thuc"))}</td>'
            f'<td><span class="u">{_esc(r.get("mo_ta") or "(phiên nền)")}</span><br>'
            f'<span class="mono">{_esc(r["phien"][:8])} · {_esc(r.get("model", ""))}</span></td>'
            f'<td>{r.get("cau_lenh_user", 0)}</td><td>{r.get("tools_total", 0)}</td>'
            f'<td>{len(r.get("file_da_ghi", []))}</td><td>{pills}</td></tr>'
        )

    sess_rows = "".join(_sess_row(r) for r in rows)

    nav = f"""<nav>
  <div class="brand">QNOS harness<small>LLMops — vault QN OS</small></div>
  <div class="grp">Hệ thống</div>
  <a href="#overview" class="on">Tổng quan</a>
  <a href="#viphampham">Vi phạm <span class="n">{len(viols)}</span></a>
  <a href="#phien">Phiên <span class="n">{n_phien}</span></a>
  <div class="grp">Tra cứu</div>
  <a href="#" onclick="toggleDrawer(true);return false">Định nghĩa các phần</a>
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
    &nbsp;·&nbsp; bản tĩnh — chạy <code>make dashboard</code> để làm mới</div>
  </header>
  <div class="tiles">{tiles}</div>
  <h2>Bốn phép chấm — quyết định anh hùng</h2>
  {_splitbar(n_sach, n_phien - n_sach)}
  <h2>Một phiên bóc vào sơ đồ — bấm ô bất kỳ, log của vùng hiện ở panel bên phải</h2>
  <div class="legend">
    <b><span class="sw" style="border-color:var(--red)"></span>Harness (máy Giám đốc)</b>
    <b><span class="sw" style="border-color:var(--orange)"></span>The Loop</b>
    <b><span class="sw" style="border-color:var(--blue)"></span>LLM Ops (cải tiến harness)</b>
    <b><span class="sw" style="border-color:var(--hero)"></span>Hero moment</b>
  </div>
  <div class="sessrow">
    <label for="sess">Phiên:</label>
    <select id="sess">{options}</select>
    <span class="sessmeta" id="sessmeta"></span>
  </div>
  <div id="stage">
    <div class="frame">{_svg_arch()}</div>
    <aside id="sidelog"><span class="hint">Bấm một ô trong sơ đồ → log data thật của vùng đó
    (câu lệnh · tool · reply · file đọc · vi phạm…) hiện ở đây. Mục là file <code>.md</code> trong vault
    → bấm <span class="arw">↗ Obsidian</span> mở note; mục khác (transcript, json…)
    → bấm <span class="arw">⧉ copy</span> chép đường dẫn. Định nghĩa từng phần ở side menu bên trái.</span></aside>
  </div>
  <h2 id="viphampham">Vi phạm cần xem</h2>
  {viol_html}
  <div class="card"><span class="u">Cách đọc:</span>
    <span class="pill skip">bảo mật</span> cần người xem lại — Giám đốc chỉ định trực tiếp là ngoại lệ hợp lệ, máy chỉ khoanh vùng.
    <span class="pill fail">format</span> file (C) đã sửa nhưng lint máy còn lỗi ở trạng thái hiện tại.
    <span class="pill fail">tra trước khi viết</span> phiên sửa artifact EA mà không thấy tra artifact D / entity-names trước đó.
    <span class="pill fail">mã hệ</span> / <span class="pill fail">mã bộ giải pháp</span> file EA nhắc mã không có thật trong artifact D (ea_lint).</div>
  <h2 id="phien">Các phiên gần nhất</h2>
  <div class="scrolly"><table>
    <tr><th>Kết thúc</th><th>Phiên là gì (câu lệnh đầu)</th><th>Lệnh</th><th>Tool</th><th>File ghi</th><th>Chấm</th></tr>
    {sess_rows}
  </table></div>
</main>
<div class="scrim" id="scrim" onclick="toggleDrawer(false)"></div>
<aside class="drawer" id="drawer">
  <div class="drawer-head">Định nghĩa từng phần — là gì · chứa data gì · nhiệm vụ
    <button onclick="toggleDrawer(false)" aria-label="Đóng">✕</button></div>
  <div class="meta" style="margin-bottom:10px">Nguồn: docstring mã nguồn qnos (cột "là gì") + <code>collector.py</code> (cột "chứa data gì").</div>
  {_dinh_nghia_drawer()}
</aside>
<script>{_diagram_js(sessions)}</script></body></html>"""


def main() -> None:
    rows = _load()
    DASHBOARD_DIR.mkdir(exist_ok=True)
    DASHBOARD_FILE.write_text(render(rows), encoding="utf-8")
    print(f"✓ dashboard → {DASHBOARD_FILE} ({len(rows)} phiên)")


if __name__ == "__main__":
    main()
