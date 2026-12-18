"""Bộ gom vết — đọc bản ghi phiên Claude Code, đúc thành vết theo LƯỢT.

Một lượt = một lần Giám đốc gõ lệnh, tới khi Claude dừng lại chờ. Mỗi lượt
thành MỘT dòng trong traces/turn-traces.jsonl, chứa:
  - dữ liệu đổ vào từng ô của sơ đồ (System prompt · Chat history · Tools ·
    Hooks · Result · ba trụ bộ nhớ …) — luật gắn nhãn: theo cơ chế, mỗi sự
    kiện đúng một nhà;
  - luật tra-trước-viết ĐÃ NẠP vào ngữ cảnh tính đến lượt đó (bóc từ chính
    vết — CLAUDE.md đầu phiên + nested_memory), để máy chấm phân biệt
    "vi phạm" với "luật chưa nạp";
  - subagent của lượt nhúng làm bản ghi con (đọc từ <phiên>/subagents/).

Chạy: python3 -m llmops.turn_traces [--days 7]
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import time
from collections import Counter
from pathlib import Path

from llmops import turn_checks, contract, rule_matcher
from llmops.config import (
    DEFAULT_DAYS,
    SKIP_CMDS,
    TRACE_FILE,
    TRACES_DIR,
    TRANSCRIPT_DIRS,
    WRITE_TOOLS,
)

_CMD_RE = re.compile(r"<command-name>/?([^<]+)</command-name>")

# Trần số mục giữ lại mỗi ô (log đầy đủ vẫn nằm trong transcript gốc)
TRUNCATE_CAPS = {"tools": 250, "agent": 90, "sys": 20, "chat": 6, "proc": 20,
       "sem": 30, "epi": 3, "result": 120, "hook_run": 30, "hook_anomaly": 20}


def _script_label(cmd: str) -> str:
    """Nhãn gọn cho script hook: tên file script, hoặc '(inline)' khi code nhét thẳng
    vào lệnh. Ưu tiên token có đuôi file script — token đầu tiên có `/` thường là
    đường dẫn trình thông dịch (python3.14, node), không phải script."""
    c = (cmd or "").strip()
    for inline in ("node -e", "python3 -c", "python -c", "sh -c", "bash -c"):
        if c.startswith(inline):
            return inline + " (inline)"
    tokens = c.replace('"', " ").split()
    for tok in tokens:
        if tok.rsplit(".", 1)[-1] in ("py", "js", "sh", "mjs", "ts"):
            return tok.rsplit("/", 1)[-1]
    for tok in tokens:
        if "/" in tok:
            return tok.rsplit("/", 1)[-1]
    return _t(c, 40)


def _variants(runs: list[dict]) -> list[dict]:
    """Gộp các lần chạy GIỐNG HỆT nhau thành một dòng kèm số lần.

    Một lượt có thể gọi cùng một hook 413 lần, chỉ khác mỗi giờ chạy. Liệt kê
    413 dòng thì không ai đọc, mà cắt bớt thì mất số đếm thật. Nên gộp theo
    (script · tool đích · mã thoát · chữ in ra) và giữ số lần cùng dãy giờ.
    """
    by_key: dict[tuple, dict] = {}
    for h in runs:
        key = (h["script"], h.get("tool", ""), h["exit"], h["err"])
        v = by_key.setdefault(key, {
            "script": h["script"], "tool": h.get("tool", ""), "ev": h.get("ev", ""),
            "exit": h["exit"], "err": h["err"], "kind": h.get("kind", "quiet"),
            "n": 0, "ts": []})
        v["n"] += 1
        if len(v["ts"]) < TRUNCATE_CAPS["hook_run"]:
            v["ts"].append(h["ts"])
    out = sorted(by_key.values(), key=lambda v: (v["kind"] == "quiet", -v["n"]))
    for v in out:
        v["cat"] = max(0, v["n"] - len(v["ts"]))
    return out


def _iter_rows(path: Path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line[0] != "{":
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _t(s, n=300) -> str:
    return " ".join(str(s or "").split())[:n]


def _blocks(row: dict) -> list[dict]:
    c = (row.get("message") or {}).get("content")
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def _is_prompt(row: dict) -> bool:
    """Mốc cắt lượt: một câu Giám đốc thật sự gõ."""
    if row.get("type") != "user" or row.get("isMeta") or row.get("isSidechain"):
        return False
    c = (row.get("message") or {}).get("content")
    if not isinstance(c, str) or not c.strip():
        return False
    return not c.strip().startswith(("<", "Caveat:"))


def _sub_meta(session_path: Path) -> dict:
    """toolUseId → {file, loai, mo_ta} từ <phiên>/subagents/*.meta.json."""
    out = {}
    sub_dir = session_path.parent / session_path.stem / "subagents"
    for mp in glob.glob(str(sub_dir / "*.meta.json")):
        try:
            d = json.load(open(mp, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        out[d.get("toolUseId")] = {
            "file": Path(mp[: -len(".meta.json")] + ".jsonl"),
            "kind": d.get("agentType") or "agent",
            "description": d.get("description") or "",
        }
    return out


class _Scanner:
    """Quét một dãy dòng bản ghi thành dữ liệu lượt (dùng cho cả lượt cha
    lẫn subagent). Giữ reads theo THỨ TỰ để chấm được chữ "trước"."""

    def __init__(self):
        self.o = {k: [] for k in ("sys", "chat", "proc", "sem", "epi",
                                  "tools", "agent", "result")}
        self.hooks = {"pre": 0, "post": 0, "stop": 0}
        self.hook_runs: list[dict] = []
        self.tool_ten: dict = {}       # toolUseID → tên tool (hook trỏ về tool đích)
        self.n_nghi_rong = 0           # bước suy nghĩ transcript không ghi nội dung
        self.tools_dem: Counter = Counter()
        self.model = self.entry = self.ver = self.perm = ""
        self.think = self.tok_in = self.tok_out = self.n_dong = 0
        self.nen = None
        self.reads: list[str] = []               # chuỗi tra cứu, đúng thứ tự
        self.writes: list[tuple[str, int]] = []  # (đường dẫn, số reads lúc ghi)
        self.skills: list[str] = []
        self.events: list[dict] = []             # sự kiện tool cho các phép chấm
        self.replies: list[str] = []             # văn trả lời đầy đủ, cho máy soát văn
        self.rule_texts: list[str] = []          # văn bản chứa khối luật mới nạp
        self.sub_calls: list[str] = []           # toolUseId theo thứ tự gặp

    def add_skill(self, name: str):
        name = (name or "").strip()
        if name and name not in SKIP_CMDS and name not in self.skills:
            self.skills.append(name)

    def scan_line(self, row: dict) -> None:
        self.n_dong += 1
        ts = (row.get("timestamp") or "")[11:19]
        self.entry = self.entry or row.get("entrypoint") or ""
        self.ver = self.ver or row.get("version") or ""
        self.perm = self.perm or row.get("permissionMode") or ""
        if row.get("attributionSkill"):
            self.add_skill(row["attributionSkill"])
            self.o["proc"].append({"ts": ts, "n": "skill " + row["attributionSkill"], "c": ""})

        a = row.get("attachment") or {}
        at = a.get("type")
        if at == "nested_memory":
            content = a.get("content") or {}
            # rawContent = bản gốc trên đĩa. Bản desktop cắt HTML comment khỏi
            # "content" nạp cho model → mất marker tra-truoc-viet, nhưng bảng
            # luật vẫn vào ngữ cảnh — đọc rawContent để nhận đúng khối luật.
            text = ""
            if isinstance(content, dict):
                text = content.get("rawContent") or content.get("content") or ""
            self.o["sys"].append({"ts": ts, "n": "luật nạp vào",
                                  "c": a.get("displayPath") or a.get("path") or ""})
            if isinstance(text, str) and text:
                self.rule_texts.append(text)
        elif at == "hook_additional_context":
            txt = a.get("content")
            txt = " ".join(txt) if isinstance(txt, list) else str(txt or "")
            if "Previous session" in txt:
                self.o["epi"].append({"ts": ts, "n": "tóm tắt phiên trước", "c": _t(txt, 900)})
        elif at == "invoked_skills":
            for s in (a.get("skills") or []):
                self.add_skill(str(s.get("name")))
                self.o["proc"].append({"ts": ts, "n": "skill " + str(s.get("name")), "c": ""})
        elif at == "compact_file_reference":
            self.o["chat"].append({"ts": ts, "n": "file giữ lại qua lần nén",
                                   "c": a.get("displayPath") or ""})
        elif at == "hook_blocking_error":
            # Lần hook CHẶN — Claude Code ghi loại attachment riêng, command + stderr
            # nằm gộp trong chuỗi blockingError dạng: [<lệnh>]: <thông điệp chặn>
            ev = a.get("hookEvent") or ""
            be = a.get("blockingError")
            text = be.get("blockingError") if isinstance(be, dict) else str(be or "")
            cmd_part, _, err_part = text.partition("]:")
            if ev.startswith("PreToolUse"):
                self.hooks["pre"] += 1
            elif ev.startswith("PostToolUse"):
                self.hooks["post"] += 1
            elif ev == "Stop":
                self.hooks["stop"] += 1
            self.hook_runs.append({
                "name": a.get("hookName") or ev, "ev": ev, "ts": ts,
                "ms": 0, "exit": 2, "err": _t(err_part or text, 300),
                "script": _script_label(cmd_part.strip("[ ")),
                "tool": self.tool_ten.get(a.get("toolUseID"), ""),
                "kind": "blocked", "anomaly": True,
            })
        elif at in ("hook_success", "async_hook_response"):
            ev = a.get("hookEvent") or ""
            if ev.startswith("PreToolUse"):
                self.hooks["pre"] += 1
            elif ev.startswith("PostToolUse"):
                self.hooks["post"] += 1
            elif ev in ("Stop", "SessionStart"):
                self.hooks["stop"] += 1
            stderr = _t(a.get("stderr"), 300)
            exit_code = a.get("exitCode")
            # BA mức, không gộp làm một: "blocked" là hook chặn thật (mã thoát khác 0
            # hoặc tool chạy hỏng) · "note" là hook chạy xuôi nhưng có in chữ ra ·
            # "quiet" là chạy xong im lặng. Trước đây mọi dòng chữ in ra đều bị gắn
            # nhãn BẤT THƯỜNG, nên hook chỉ báo "đã nạp xong" cũng hiện đỏ như lỗi.
            blocked = ev == "PostToolUseFailure" or exit_code not in (0, "0", None)
            kind = "blocked" if blocked else ("note" if stderr else "quiet")
            self.hook_runs.append({
                "name": a.get("hookName") or ev, "ev": ev, "ts": ts,
                "ms": a.get("durationMs") or 0, "exit": exit_code,
                "err": stderr, "script": _script_label(a.get("command")),
                "tool": self.tool_ten.get(a.get("toolUseID"), ""),
                "kind": kind, "anomaly": blocked,
            })
            out = a.get("stdout") or ""
            if "[qnos-harness] load-instincts" in out:
                # Instinct từ kho vòng học được tiêm vào ngữ cảnh đầu phiên —
                # ghi vào ô Semantic để dashboard hiện nguồn gốc bài học
                self.o["sem"].append({"ts": ts, "n": "instinct tiêm vào từ kho vòng học",
                                      "c": _t(out, 700)})

        md = row.get("compactMetadata")
        if md:
            self.nen = {"before": md.get("preTokens", 0), "after": md.get("postTokens", 0),
                        "dropped": md.get("cumulativeDroppedTokens", 0), "by": md.get("trigger", "")}
        if row.get("isCompactSummary"):
            c = (row.get("message") or {}).get("content")
            txt = c if isinstance(c, str) else " ".join(b.get("text", "") for b in _blocks(row))
            if txt:
                self.o["chat"].append({"ts": ts, "n": "BẢN TÓM TẮT thay cho ngữ cảnh cũ",
                                       "c": _t(txt, 2500)})

        m = row.get("message") or {}
        c = m.get("content")
        if row.get("type") == "user" and isinstance(c, str) and c.strip().startswith("<"):
            if rule_matcher.MARK_START in c:
                self.rule_texts.append(c)
            if "Recalled memories" in c or "MEMORY.md" in c:
                self.o["sem"].append({"ts": ts, "n": "bộ nhớ nạp vào", "c": _t(c, 700)})
            for cmd in _CMD_RE.findall(c):
                self.add_skill(cmd)
        if row.get("type") == "assistant":
            model = m.get("model") or ""
            if model and "synthetic" not in model:   # dòng máy sinh khi API thử lại — không phải model thật
                self.model = self.model or model
            u = m.get("usage") or {}
            self.tok_in += u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            self.tok_out += u.get("output_tokens", 0)

        for b in _blocks(row):
            bt = b.get("type")
            if bt == "thinking":
                self.think += 1
                nd = (b.get("thinking") or "").strip()
                if nd:
                    self.o["agent"].append({"ts": ts, "n": "suy nghĩ", "c": _t(nd, 700)})
                else:
                    self.n_nghi_rong += 1
            elif bt == "text" and row.get("type") == "assistant":
                nd = (b.get("text") or "").strip()
                if nd:
                    self.o["agent"].append({"ts": ts, "n": "trả lời", "c": _t(nd, 700)})
                    # Bản ĐẦY ĐỦ cho máy soát văn — ô hiển thị trên kia bị cắt 700 ký tự,
                    # soát trên bản cắt sẽ bỏ sót đúng phần cuối câu trả lời.
                    self.replies.append(nd)
            elif bt == "tool_use":
                self.scan_tool(ts, b)

    def scan_tool(self, ts: str, b: dict) -> None:
        name = b.get("name") or ""
        inp = b.get("input") or {}
        self.tools_dem[name] += 1
        self.tool_ten[b.get("id")] = name
        fp = inp.get("file_path") or inp.get("path") or ""
        parts = []
        for key in ("file_path", "path", "pattern", "command", "skill", "prompt"):
            val = inp.get(key)
            if isinstance(val, str) and val:
                parts.append(val)
        text = " | ".join(parts)
        event = {"ts": ts, "tool": name, "text": text}
        if fp:
            event["read_path"] = fp  # tách đường dẫn khỏi mẫu tìm cho máy dò vùng cấm
        if name in WRITE_TOOLS and fp:
            event["file_path"] = fp
        self.events.append(event)
        self.o["tools"].append({"ts": ts, "n": name, "c": _t(fp or text, 200)})
        if name == "Skill":
            self.add_skill(inp.get("skill") or "")
        if name in ("Agent", "Task"):
            self.sub_calls.append(b.get("id"))
        if name in WRITE_TOOLS and fp:
            self.writes.append((fp, len(self.reads)))
            self.o["result"].append({"ts": ts, "n": fp.rsplit("/", 1)[-1], "c": fp,
                                     "old": _t(inp.get("old_string"), 600),
                                     "new": _t(inp.get("new_string") or inp.get("content"), 800)})
            if "/memory/" in fp:
                self.o["sem"].append({"ts": ts, "n": "ghi bộ nhớ", "c": fp.rsplit("/", 1)[-1]})
        elif text:
            self.reads.append(text)

    def result(self) -> dict:
        o = {k: v[:TRUNCATE_CAPS.get(k, 100)] for k, v in self.o.items()}
        group_map: dict[str, list] = {}
        for h in self.hook_runs:
            group_map.setdefault(h["name"], []).append(h)
        group = []
        for item_name, runs in group_map.items():
            ms = [int(h["ms"] or 0) for h in runs]
            group.append({"name": item_name, "n": len(runs), "script": runs[0]["script"],
                         "ev": runs[0].get("ev") or "", "tool": runs[0].get("tool") or "",
                         "scripts": sorted({h["script"] for h in runs if h["script"]}),
                         "ms_avg": round(sum(ms) / len(ms)) if ms else 0,
                         "n_anomaly": sum(1 for h in runs if h["anomaly"]),
                         "n_note": sum(1 for h in runs if h.get("kind") == "note"),
                         "variants": _variants(runs),
                         "runs": runs[:TRUNCATE_CAPS["hook_run"]],
                         "cat": max(0, len(runs) - TRUNCATE_CAPS["hook_run"])})
        group.sort(key=lambda g: (-g["n_anomaly"], -g["n"]))
        hooks = dict(self.hooks)
        hooks["n"] = len(self.hook_runs)
        hooks["group"] = group
        hooks["anomaly"] = [h for h in self.hook_runs
                               if h["anomaly"]][:TRUNCATE_CAPS["hook_anomaly"]]
        hooks["notes"] = [h for h in self.hook_runs
                          if h.get("kind") == "note"][:TRUNCATE_CAPS["hook_anomaly"]]
        return {"o": o, "hooks": hooks, "tool_counts": self.tools_dem.most_common(),
                "model": self.model.replace("claude-", ""), "entry": self.entry,
                "ver": self.ver, "perm": self.perm, "think": self.think,
                "n_idle_gaps": self.n_nghi_rong,
                "tok_in": self.tok_in, "tok_out": self.tok_out,
                "compacted": self.nen, "n_lines": self.n_dong, "skills": self.skills}


def _writes_pairs(q: _Scanner, lookup_first: list[str] | None = None) -> list[tuple[str, str]]:
    """[(file ghi, chuỗi đã-tra tính đến trước lần ghi)] cho máy chấm luật.

    `lookup_first` = tra cứu của các lượt TRƯỚC trong cùng phiên. Phải tính vào:
    file đọc ở lượt 4 vẫn nằm trong ngữ cảnh ở lượt 5, model không phải đọc lại
    — cùng lập luận đã áp cho `rule_texts` ("luật đã vào ngữ cảnh thì còn đó").
    Bỏ qua nó là báo oan; đo trên kho vết thật cho 52,5% vi phạm là oan kiểu này.
    Ngữ cảnh bị nén thì bên gọi đặt lại danh sách này — thứ đọc trước đó mất rồi.
    """
    head = list(lookup_first or [])
    return [(fp, "\n".join(head + q.reads[:idx])) for fp, idx in q.writes]


def extract_sessions(path: Path, lint_cache: dict) -> list[dict]:
    """Một file transcript → danh sách bản ghi lượt (đã chấm)."""
    rows = list(_iter_rows(path))
    idx = [i for i, r in enumerate(rows) if _is_prompt(r)]
    if not idx:
        return []
    metas = _sub_meta(path)
    # Tiêu đề phiên do Claude Code tự đặt (customTitle) — lấy bản mới nhất
    session_title = ""
    for row in rows:
        if row.get("customTitle"):
            session_title = row["customTitle"]
    rule_texts: list[str] = []   # tích lũy cả phiên — luật đã vào ngữ cảnh thì còn đó
    session_lookups: list[str] = []    # tra cứu tích lũy cả phiên, cùng lý do; nén thì đặt lại
    records = []

    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(rows)
        q = _Scanner()
        # Lượt ĐẦU gom cả các dòng trước câu lệnh đầu tiên — hook SessionStart
        # (tiêm instinct, nạp tóm tắt phiên) nằm ở đó, bỏ là mất vết tiêm.
        for row in rows[(0 if k == 0 else i):j]:
            q.scan_line(row)

        # subagent: nhúng bản ghi con + gộp reads/writes/skills/luật vào lượt cha
        subs = []
        for call_id in q.sub_calls:
            m = metas.get(call_id)
            if not m or not m["file"].exists():
                continue
            sq = _Scanner()
            for row in _iter_rows(m["file"]):
                sq.scan_line(row)
            q.reads.extend(sq.reads)
            q.writes.extend((fp, len(q.reads)) for fp, _ in sq.writes)
            for s in sq.skills:
                q.add_skill(s)
            q.events.extend(sq.events)
            q.rule_texts.extend(sq.rule_texts)
            sub_rec = sq.result()
            sub_rec.update({"kind": m["kind"], "description": m["description"],
                            "wrote": [fp.rsplit("/", 1)[-1] for fp, _ in sq.writes]})
            subs.append(sub_rec)

        rule_texts.extend(q.rule_texts)
        rules_ctx = rule_matcher.rules_from_text("\n".join(rule_texts))

        # Ngữ cảnh bị nén ở lượt này → thứ đã đọc trước đó không còn trong đầu
        # model nữa, phải đọc lại mới tính là đã tra.
        if q.nen:
            session_lookups = []
        pairs = _writes_pairs(q, session_lookups)

        seg0 = rows[i]
        rec = q.result()
        rec.update({
            "session": path.stem[:8], "session_full": path.stem, "session_title": session_title,
            "seq": k + 1,
            "ts": seg0.get("timestamp") or "", "hour": (seg0.get("timestamp") or "")[11:16],
            "prompt": _t((seg0.get("message") or {}).get("content"), 1200),
            "wrote": [fp.rsplit("/", 1)[-1] for fp, _ in q.writes],
            "wrote_abs": sorted({fp for fp, _ in q.writes}),
            "n_rules_ctx": len(rules_ctx), "subs": subs,
        })
        rec["gate"] = rule_matcher.score_gate(pairs, q.skills,
                                     rules_ctx, rule_matcher.current_rules())
        turn_checks.annotate_turn(rec, q.events, pairs, rules_ctx, lint_cache,
                                  replies=q.replies)
        rec["contract"] = contract.score(rec)
        rec["contract_summary"] = contract.summarize(rec["contract"])
        records.append(rec)
        session_lookups.extend(q.reads)
    return records


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS)
    args = ap.parse_args()
    cutoff = time.time() - args.days * 86400

    paths = []
    for d in TRANSCRIPT_DIRS:
        paths += [Path(p) for p in glob.glob(str(d / "*.jsonl"))
                  if Path(p).stat().st_mtime >= cutoff]
    paths.sort(key=lambda p: p.stat().st_mtime)

    TRACES_DIR.mkdir(exist_ok=True)
    lint_cache: dict = {}
    n_turns = n_violations = 0
    with open(TRACE_FILE, "w", encoding="utf-8") as f:
        for p in paths:
            for rec in extract_sessions(p, lint_cache):
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n_turns += 1
                n_violations += bool(rec["violations"])
    print(f"{len(paths)} phiên · {n_turns} lượt · {n_violations} lượt có vi phạm → {TRACE_FILE}")


if __name__ == "__main__":
    main()
