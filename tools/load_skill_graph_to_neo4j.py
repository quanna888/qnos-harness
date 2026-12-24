#!/usr/bin/env python3
"""Chiếu một skill AIP (thân YAML trong SKILL.md) và các lần chạy của nó (traces/skill-runs.jsonl)
vào Neo4j dưới nhãn tiền tố Memory, để xem skill như đồ thị trong Neo4j Browser giống video
"Make Your AI Agents Predictable With Graph Engineering".

Mô hình nhãn (docs/three-graphs.md, mục Đồ thị thực thi):
  (:MemorySkill {name, revision})-[:HAS_NODE]->(:MemorySkillNode {id, name, kind, script})
  (:MemorySkillNode)-[:EDGE {type: 'depends_on' | 'sequence'}]->(:MemorySkillNode)
  (:MemorySkillNode)-[:INPUTS_TO {name, type}]->(:MemorySkillNode)   # output tên X nối tới nút có input tên X
  (:MemoryRun {run_id, skill, ts, end_ts, status})-[:OF_SKILL]->(:MemorySkill)
  (:MemoryRun)-[:FIRST_STEP]->(:MemoryStep {run_id, node, status, ts, took_s, note})
  (:MemoryStep)-[:NEXT]->(:MemoryStep) ; (:MemoryStep)-[:AT_NODE]->(:MemorySkillNode)

Luật ghi: chỉ xóa node mang bốn nhãn trên có load_id cũ; không chạm node bản chiếu; không xóa cả đồ thị.
Chạy bằng Python của vault (có thư viện neo4j), sau khi nạp file giữ mật khẩu Neo4j (nằm ngoài mọi kho):
  set -a && source ~/.config/qnos/neo4j.env && set +a && "<QN OS>/.venv/bin/python" tools/load_skill_graph_to_neo4j.py --skill track-signals
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]
LABELS = ("MemorySkill", "MemorySkillNode", "MemoryRun", "MemoryStep")


def load_body(skill_md: Path) -> tuple[dict, str]:
    text = skill_md.read_text(encoding="utf-8")
    m = re.search(r"```yaml\n(.*?)\n```", text, re.DOTALL)
    if not m:
        raise SystemExit(f"{skill_md}: không thấy khối YAML trong thân")
    import yaml  # nạp trễ: Python của kho này không có PyYAML, chỉ Python của vault có
    return yaml.safe_load(m.group(1)), hashlib.sha1(m.group(1).encode("utf-8")).hexdigest()[:12]


def skill_rows(skill: str, body: dict) -> tuple[list[dict], list[dict], list[dict]]:
    """Trả (nodes, edges, io_edges) tất định từ YAML."""
    steps = body["steps"]
    names = [s["name"] for s in steps]
    nodes = [{"id": f"{skill}/{s['name']}", "name": s["name"], "order": i,
              "kind": "script" if s.get("script") else "judgment",
              "script": s.get("script"), "description": (s.get("description") or "").strip()}
             for i, s in enumerate(steps)]
    edges = []
    for i, s in enumerate(steps):
        deps = list(s.get("depends_on") or [])
        if deps:
            edges += [{"src": f"{skill}/{d}", "dst": f"{skill}/{s['name']}", "type": "depends_on"} for d in deps]
        elif i > 0:
            edges.append({"src": f"{skill}/{names[i - 1]}", "dst": f"{skill}/{s['name']}", "type": "sequence"})
    producers: dict[str, tuple[str, str | None]] = {}
    io_edges = []
    for s in steps:
        for inp in s.get("inputs") or []:
            if inp["name"] in producers:
                src, typ = producers[inp["name"]]
                io_edges.append({"src": src, "dst": f"{skill}/{s['name']}", "name": inp["name"], "type": typ or inp.get("type")})
        for out in s.get("outputs") or []:
            producers[out["name"]] = (f"{skill}/{s['name']}", out.get("type"))
    return nodes, edges, io_edges


def run_rows(runs_file: Path, skill: str) -> list[dict]:
    if not runs_file.exists():
        return []
    rows = [json.loads(l) for l in runs_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_run: dict[str, dict] = {}
    for r in rows:
        rid = r.get("run_id")
        if not rid:
            continue
        if r.get("event") == "start" and r.get("skill") == skill:
            by_run[rid] = {"run_id": rid, "skill": skill, "ts": r["ts"], "session": r.get("session"),
                           "turn": r.get("turn"), "end_ts": None, "status": "running", "steps": [], "_prev": r["ts"]}
        elif rid in by_run and r.get("event") == "step":
            run = by_run[rid]
            took = (datetime.fromisoformat(r["ts"]) - datetime.fromisoformat(run["_prev"])).total_seconds()
            run["steps"].append({"node": r["node"], "status": r.get("status"), "ts": r["ts"],
                                 "took_s": round(took), "note": r.get("note"), "branch": r.get("branch")})
            run["_prev"] = r["ts"]
        elif rid in by_run and r.get("event") == "end":
            by_run[rid]["end_ts"] = r["ts"]
            by_run[rid]["status"] = r.get("status")
    for run in by_run.values():
        run.pop("_prev", None)
    return list(by_run.values())


CYPHER_SKILL = """
MERGE (s:MemorySkill {name: $skill})
SET s.revision = $revision, s.purpose = $purpose, s.load_id = $load_id, s.loaded_at = $loaded_at
WITH s
UNWIND $nodes AS n
MERGE (k:MemorySkillNode {id: n.id})
SET k.name = n.name, k.kind = n.kind, k.script = n.script, k.order = n.order,
    k.description = n.description, k.load_id = $load_id
MERGE (s)-[:HAS_NODE]->(k)
"""
CYPHER_EDGES = """
UNWIND $edges AS e
MATCH (a:MemorySkillNode {id: e.src}), (b:MemorySkillNode {id: e.dst})
MERGE (a)-[r:EDGE {type: e.type}]->(b)
SET r.load_id = $load_id
"""
CYPHER_IO = """
UNWIND $io AS e
MATCH (a:MemorySkillNode {id: e.src}), (b:MemorySkillNode {id: e.dst})
MERGE (a)-[r:INPUTS_TO {name: e.name}]->(b)
SET r.type = e.type, r.load_id = $load_id
"""
CYPHER_RUN = """
MATCH (s:MemorySkill {name: $skill})
MERGE (r:MemoryRun {run_id: $run.run_id})
SET r.skill = $skill, r.ts = $run.ts, r.end_ts = $run.end_ts, r.status = $run.status,
    r.session = $run.session, r.turn = $run.turn, r.load_id = $load_id
MERGE (r)-[:OF_SKILL]->(s)
WITH r
UNWIND range(0, size($run.steps) - 1) AS i
WITH r, i, $run.steps[i] AS st
MERGE (p:MemoryStep {run_id: $run.run_id, seq: i})
SET p.node = st.node, p.status = st.status, p.ts = st.ts, p.took_s = st.took_s,
    p.note = st.note, p.branch = st.branch, p.load_id = $load_id
WITH r, p, i, st
OPTIONAL MATCH (k:MemorySkillNode {id: $skill + '/' + st.node})
FOREACH (_ IN CASE WHEN k IS NULL THEN [] ELSE [1] END | MERGE (p)-[:AT_NODE]->(k))
WITH r, p, i
FOREACH (_ IN CASE WHEN i = 0 THEN [1] ELSE [] END | MERGE (r)-[:FIRST_STEP]->(p))
WITH r, p, i
MATCH (q:MemoryStep {run_id: $run.run_id, seq: i - 1})
MERGE (q)-[:NEXT]->(p)
"""
CYPHER_PRUNE = """
MATCH (n) WHERE any(l IN labels(n) WHERE l IN $labels) AND n.skill_scope = $skill AND n.load_id <> $load_id
DETACH DELETE n RETURN count(n) AS removed
"""
CYPHER_SCOPE = """
MATCH (n) WHERE any(l IN labels(n) WHERE l IN $labels) AND n.load_id = $load_id
SET n.skill_scope = $skill
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skill", default="track-signals")
    ap.add_argument("--skill-md")
    ap.add_argument("--runs", default=str(HARNESS / "traces" / "skill-runs.jsonl"))
    ap.add_argument("--dry-run", action="store_true", help="chỉ in số đếm, không ghi Neo4j")
    args = ap.parse_args(argv)

    skill_md = Path(args.skill_md) if args.skill_md else HARNESS / "skills" / args.skill / "SKILL.md"
    body, revision = load_body(skill_md)
    nodes, edges, io_edges = skill_rows(args.skill, body)
    runs = run_rows(Path(args.runs), args.skill)
    summary = {"skill": args.skill, "revision": revision, "nodes": len(nodes), "edges": len(edges),
               "io_edges": len(io_edges), "runs": len(runs), "steps": sum(len(r["steps"]) for r in runs)}
    if args.dry_run:
        print(json.dumps(summary, ensure_ascii=False))
        return 0

    uri, pw = os.environ.get("NEO4J_URI"), os.environ.get("NEO4J_PASSWORD")
    if not uri or not pw:
        print("thiếu NEO4J_URI / NEO4J_PASSWORD (nạp ~/.config/qnos/neo4j.env trước)", file=sys.stderr)
        return 1
    from neo4j import GraphDatabase  # nạp trễ, cùng lý do với yaml
    load_id = datetime.now().astimezone().isoformat(timespec="seconds")
    with GraphDatabase.driver(uri, auth=(os.environ.get("NEO4J_USER", "neo4j"), pw)) as drv:
        drv.execute_query(CYPHER_SKILL, skill=args.skill, revision=revision, purpose=(body.get("purpose") or "").strip(),
                          nodes=nodes, load_id=load_id, loaded_at=load_id)
        drv.execute_query(CYPHER_EDGES, edges=edges, load_id=load_id)
        drv.execute_query(CYPHER_IO, io=io_edges, load_id=load_id)
        for run in runs:
            drv.execute_query(CYPHER_RUN, skill=args.skill, run=run, load_id=load_id)
        drv.execute_query(CYPHER_SCOPE, labels=list(LABELS), load_id=load_id, skill=args.skill)
        removed, _, _ = drv.execute_query(CYPHER_PRUNE, labels=list(LABELS), skill=args.skill, load_id=load_id)
        summary["removed_stale"] = removed[0]["removed"] if removed else 0
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
