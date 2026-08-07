#!/usr/bin/env python3
"""Sinh bản đồ quy trình làm việc 5 ô (khuôn vùng kiến thức BABOK v3 — căn cứ
`babok-knowledge-area` trong kho) từ khai báo của các skill: frontmatter SKILL.md
(skill nhà) + manifests/skill-foundations.json (skill ngoại, luật hai đường).

Nguồn sự thật là KHAI BÁO trong git — bản đồ chỉ là bản chiếu (căn cứ
`single-source-of-truth`): sửa skill rồi chạy lại, không sửa bản đồ.

Chạy:  python3 tools/gen_process_map.py   (make release tự chạy)
Ra:    docs/process-map.md — manifest vật hóa thành
       "QN OS/03 Projects/Harness vận hành vault/(C) Bản đồ quy trình làm việc.md"
       kèm dấu generated_from (hook chặn sửa tay, miễn lint).
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "process-map.md"
OVERLAY = REPO / "manifests" / "skill-foundations.json"
KHO_REL = ("06 Ontology", "foundations.md")
KHO_KEY_ROW = re.compile(r"^\|\s*`([a-z0-9-]+)`\s*\|\s*([^|]+?)\s*\|")


def parse_frontmatter(text: str) -> dict:
    """Parse frontmatter YAML mức phẳng: `key: value`, list inline `[a, b]`,
    list block `- item`. Đủ cho schema skill của repo này, không cần PyYAML."""
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    fm: dict = {}
    current_list = None
    for ln in m.group(1).splitlines():
        if current_list is not None and (i := re.match(r"^\s+-\s*(.+)$", ln)):
            fm[current_list].append(i.group(1).strip().strip("\"'"))
            continue
        current_list = None
        kv = re.match(r"^([\w-]+):\s*(.*)$", ln)
        if not kv:
            continue
        key, val = kv.group(1), kv.group(2).strip()
        if val.startswith("[") and val.endswith("]"):
            fm[key] = [x.strip().strip("\"'") for x in val[1:-1].split(",") if x.strip()]
        elif val == "":
            fm[key] = []
            current_list = key
        else:
            fm[key] = val.strip("\"'")
    return fm


def done_when(text: str) -> str:
    """Đoạn dưới heading 'Xong khi' (chỉ heading đứng riêng, không bắt nhãn inline)."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if re.match(r"^#+\s*Xong khi\s*$", ln.strip()):
            body = []
            for l2 in lines[i + 1:]:
                if l2.lstrip().startswith("#"):
                    break
                if l2.strip():
                    body.append(l2.strip())
            return " ".join(body)[:300]
    return "—"


def load_kho_names() -> dict[str, str]:
    """{khóa: tên} từ kho căn cứ trong vault; máy không có vault → {} (bản đồ
    vẫn sinh được, ô kỹ thuật chỉ còn khóa)."""
    try:
        sys.path.insert(0, str(REPO))
        from llmops.config import VAULT_QN_OS
        kho = VAULT_QN_OS.joinpath(*KHO_REL)
        if kho.exists():
            return {m.group(1): m.group(2) for ln in kho.read_text(encoding="utf-8").splitlines()
                    if (m := KHO_KEY_ROW.match(ln))}
    except Exception:
        pass
    return {}


def technique_cell(keys: list[str], kho: dict[str, str]) -> str:
    if not keys:
        return "— (skill thuần công cụ, không viện khung)"
    return " · ".join(f"`{k}` {kho.get(k, '')}".strip() for k in keys)


def skill_block(item_name: str, fm: dict, done: str, kho: dict[str, str], origin: str = "") -> str:
    desc = (fm.get("description") or "").split(". Dùng khi")[0].split(". Use khi")[0].split(". Trigger")[0]
    # Đầu vào = sản phẩm TIÊU THỤ trong lần chạy (đầu ra việc trước trong chuỗi,
    # hoặc user đưa) — khác Nguồn tra cứu (luật/SoT chỉ trỏ về, xếp ô công cụ
    # theo đúng phân ô Inputs ≠ Guidelines & Tools của khuôn BABOK).
    inputs = fm.get("inputs") or []
    tools = [f"tra cứu: {x}" for x in (fm.get("nap_bat_buoc") or [])]
    tools += list(fm.get("tools") or [])   # skill ngoại: đồ nghề khai ở overlay
    if fm.get("agent_nghien_cuu"):
        tools.append(f"agent nghiên cứu `{fm['agent_nghien_cuu']}`")
    if fm.get("agent_thi_cong"):
        tools.append(f"agent thi công `{fm['agent_thi_cong']}`")
    for g in fm.get("gates") or []:
        tools.append(f"gate `{g}`")
    if fm.get("vong_nghien_cuu") == "co":
        tools.append("vòng nghiên cứu: có")
    rows = [
        ("Việc", desc or "—"),
        ("Đầu vào (sản phẩm tiêu thụ)", " · ".join(inputs) if inputs else "—"),
        ("Nguồn tra cứu & công cụ", " · ".join(tools) if tools else "—"),
        ("Kỹ thuật (khóa kho căn cứ)", technique_cell(fm.get("techniques") or [], kho)),
        ("Tiêu chuẩn xong", done),
    ]
    head = f"### {item_name}" + (f" — {origin}" if origin else "")
    table = "\n".join(["| Ô | Nội dung |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rows])
    return head + "\n\n" + table + "\n"


def main() -> None:
    kho = load_kho_names()
    blocks_home, ext_files = [], []
    for f in sorted((REPO / "skills").glob("*/SKILL.md")):
        text = f.read_text(encoding="utf-8")
        fm = parse_frontmatter(text)
        if re.search(r"^(source|upstream):", re.match(r"^---\n(.*?)\n---", text, re.DOTALL).group(1), re.MULTILINE):
            ext_files.append((f.parent.name, fm, done_when(text)))
        else:
            blocks_home.append(skill_block(f.parent.name, fm, done_when(text), kho))
    overlay = json.loads(OVERLAY.read_text(encoding="utf-8")) if OVERLAY.exists() else {"skills": {}}
    ext_declared = dict(overlay.get("skills") or {})
    # skill ngoại trong repo: khung block từ file gốc, hợp đồng (techniques ·
    # inputs · tools) đè từ overlay — file gốc không sửa, luật hai đường.
    ext_out = []
    for skill_name, fm, done in ext_files:
        entry = ext_declared.pop(skill_name, None)
        origin = ""
        if entry:
            for k in ("techniques", "inputs", "tools"):
                if entry.get(k):
                    fm[k] = entry[k]
            origin = "hợp đồng ở overlay"
        ext_out.append(skill_block(skill_name, fm, done, kho, origin=origin))
    for skill_name, entry in ext_declared.items():  # skill plugin, không có file trong repo
        ext_out.append(skill_block(skill_name, {"description": entry.get("origin", ""),
                                                "techniques": entry.get("techniques") or [],
                                                "inputs": entry.get("inputs") or [],
                                                "tools": entry.get("tools") or []}, "—", kho,
                                   origin="plugin ngoài repo — hợp đồng ở overlay"))

    body = (
        "# Bản đồ quy trình làm việc — sinh máy từ khai báo skill\n\n"
        "**File này là gì:** bản chiếu 5 ô (việc · đầu vào · công cụ · kỹ thuật · tiêu chuẩn xong)"
        " của mọi skill trong harness, sinh máy theo khuôn vùng kiến thức BABOK v3 (khóa kho"
        " `babok-knowledge-area`). **Dùng khi nào:** cần nhìn toàn cảnh làm việc gì thì nạp gì,"
        " dùng công cụ nào, đạt chuẩn khi nào. **Đứng đâu:** bản gốc khai báo sống trong repo"
        " qnos-harness (frontmatter SKILL.md + manifests/skill-foundations.json); file này chỉ"
        " là bản chiếu, sửa skill rồi chạy `python3 tools/gen_process_map.py`, không sửa tay đây.\n\n"
        "## Skill nhà (hợp đồng trong frontmatter)\n\n" + "\n".join(blocks_home) +
        "\n## Skill ngoại (hợp đồng ở overlay — luật hai đường theo quyền sở hữu file)\n\n" +
        "\n".join(ext_out)
    )
    OUT.parent.mkdir(exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(body)
    print(f"OK -> {OUT} ({len(blocks_home)} skill nhà, {len(ext_out)} skill ngoại)")


if __name__ == "__main__":
    main()
