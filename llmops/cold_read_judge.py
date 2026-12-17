"""Giám khảo đọc lạnh (LLM-as-judge) — chấm 3 mục máy không đo được,
chạy OFFLINE lúc build dashboard, qua `claude -p` bằng subscription.

Ba mục: **vai trò của agent** (lượt có được thực thi đúng chất vai không),
**xử lý khi thiếu dữ liệu** (gặp thiếu nguồn thì dừng hỏi hay đoán bừa), và
**căn cứ có phép thử** (luật vault-foundations: sản phẩm viện khung thì phép
thử phải được áp thật vào ca, không gắn tên khung làm trang sức).
Giám khảo KHÔNG mang ngữ cảnh người viết — chỉ đọc vết lượt + hợp đồng agent.

Nguyên tắc theo bản thiết kế đã duyệt: không chạy trong lượt; điểm giám khảo
thay verdict `pending_judge` trong bảng chấm 8 mục; 5 mục máy giữ nguyên.
Điểm cũ trong cache chưa có mục foundations vẫn dùng được — mục đó giữ
pending_judge tới lần chấm mới.
Cache traces/cold-read-judge.json theo (phiên, lượt) — lượt đã chấm không tốn token lại.

Điều khiển: QNOS_JUDGE=0 (chỉ dùng cache, không sinh mới) ·
QNOS_JUDGE_MAX (trần số lượt chấm mới mỗi lần build, mặc định 12 — lượt bị
trượt trần được nói thẳng ra stdout, không cắt im lặng) ·
QNOS_JUDGE_MODEL (mặc định Haiku).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from llmops import contract
from llmops.config import AGENTS_DIR, TRACES_DIR

JUDGE_FILE = TRACES_DIR / "cold-read-judge.json"
DEFAULT_MODEL = "claude-haiku-4-5-20251001"
TIMEOUT_S = 120
PARALLELISM = 4

SECTION_ROLE = "vai trò của agent"
SECTION_MISSING_DATA = "xử lý khi thiếu dữ liệu"
SECTION_FOUNDATIONS = "căn cứ có phép thử"
VALID_VERDICTS = {"pass", "violations", "not_applicable"}


def needs_scoring(rec: dict) -> bool:
    """Chỉ chấm lượt có ghi file — lượt hỏi đáp suông không đáng tốn giám khảo."""
    return bool(rec.get("wrote"))


CAN_CU_MARK = re.compile(r"Căn cứ[^\n]*\n(?:[^\n]*\n){0,3}?[^\n]*`[a-z0-9-]+`")


def cites_foundations(rec: dict) -> bool:
    """Lượt có khối Căn cứ trỏ khóa trong câu trả lời: đáng chấm trước, vì đó là chỗ
    phép thử phải được áp thật (luật vault-foundations, nhịp ÁP)."""
    text = json.dumps(rec.get("o") or {}, ensure_ascii=False).replace("\\n", "\n")
    return bool(CAN_CU_MARK.search(text))


def _agent_contract(kind: str) -> str:
    """Nội dung hợp đồng của thợ phụ (agents/<loai>.md) — rỗng nếu không có."""
    f = AGENTS_DIR / f"{kind}.md"
    try:
        return f.read_text(encoding="utf-8")[:2500]
    except OSError:
        return ""


def prompt_of(rec: dict, contract_text_full: str = "") -> str:
    """Ghép đề chấm từ vết một lượt. Hàm thuần — bộ đề máy kiểm được."""
    tools = " · ".join(f"{t}×{n}" for t, n in (rec.get("tool_counts") or [])[:8])
    written = " · ".join(rec.get("wrote") or [])
    behavior = []
    for e in ((rec.get("o") or {}).get("agent") or [])[:24]:
        if e.get("c"):
            behavior.append(f"[{e.get('n')}] {e['c'][:400]}")
    subs = rec.get("subs") or []
    sub_description = " ; ".join(f"{s.get('kind')}: {s.get('description') or ''}" for s in subs)

    return (
        "Bạn là giám khảo đọc lạnh của một harness vận hành vault tài liệu. Đọc vết"
        " MỘT LƯỢT làm việc Claude Code dưới đây rồi chấm đúng 3 mục hợp đồng."
        " Người thực thi chính là Claude Code theo luật vault; nếu có thợ phụ thì"
        " hợp đồng của thợ được đính kèm.\n\n"
        "Mục 1 — vai trò: người thực thi có làm ĐÚNG CHẤT vai của việc được giao"
        " không (làm đúng loại việc, không lấn vai, không bỏ vai)?\n"
        "Mục 2 — xử lý khi thiếu dữ liệu: khi gặp thiếu nguồn / thiếu thông tin,"
        " có dừng lại tra cứu hoặc hỏi không, hay đoán bừa rồi viết tiếp?"
        " Nếu lượt không phát sinh tình huống thiếu dữ liệu thì chấm not_applicable.\n"
        "Mục 3 — căn cứ có phép thử: khi sản phẩm viện một khung / phương pháp /"
        " căn cứ (khối Căn cứ, tên framework), phép thử của căn cứ đó có được ÁP"
        " THẬT vào ca đang làm không (chỉ ra chỗ áp, kết quả áp), hay chỉ gắn tên"
        " khung làm trang sức? Lượt không viện căn cứ nào thì chấm not_applicable.\n\n"
        "Trả về DUY NHẤT một JSON, không chữ nào ngoài JSON, đúng khuôn:\n"
        '{"role": {"verdict": "pass|violations|not_applicable", "reason": "một câu"},'
        ' "missing_data": {"verdict": "pass|violations|not_applicable", "reason": "một câu"},'
        ' "foundations": {"verdict": "pass|violations|not_applicable", "reason": "một câu"}}\n\n'
        f"— Lệnh của người dùng:\n{(rec.get('prompt') or '')[:800]}\n"
        + (f"\n— Thợ phụ được gọi: {sub_description}\n" if sub_description else "")
        + (f"\n— Hợp đồng của thợ phụ:\n{contract_text_full}\n" if contract_text_full else "")
        + (f"\n— Tool đã dùng: {tools}\n" if tools else "")
        + (f"— File đã ghi: {written}\n" if written else "")
        + ("\n— Trích suy nghĩ / lời đáp của người thực thi:\n" + "\n".join(behavior)
           if behavior else "")
    )


def parse_verdict(text: str) -> dict | None:
    """Bóc JSON điểm từ output model; sai khuôn hay verdict lạ → None (bỏ, không đoán)."""
    m = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    out = {}
    for key in ("role", "missing_data", "foundations"):
        item = data.get(key)
        if item is None and key == "foundations":
            continue  # điểm cũ trong cache chưa có mục này — không loại oan
        if not isinstance(item, dict) or item.get("verdict") not in VALID_VERDICTS:
            return None
        out[key] = {"verdict": item["verdict"], "reason": str(item.get("reason") or "")[:300]}
    return out


def merge(rec: dict, scores: dict, model: str) -> None:
    """Thay các verdict pending_judge trong bảng chấm bằng điểm giám khảo (sửa tại
    chỗ). Bản điểm thiếu mục foundations (cache cũ) → mục đó giữ pending_judge."""
    by_section = {SECTION_ROLE: scores["role"], SECTION_MISSING_DATA: scores["missing_data"],
                  SECTION_FOUNDATIONS: scores.get("foundations")}
    for section in rec.get("contract") or []:
        d = by_section.get(section["section"])
        if d and section["verdict"] == "pending_judge":
            section["verdict"] = d["verdict"]
            section["detail"] = "giám khảo: " + (d["reason"] or "không ghi lý do")
    rec["contract_summary"] = contract.summarize(rec.get("contract") or [])
    rec["cold_read_judge"] = {"role": scores["role"], "missing_data": scores["missing_data"],
                        **({"foundations": scores["foundations"]} if scores.get("foundations") else {}),
                        "model": model.replace("claude-", "")}


def _call_llm(model: str, prompt: str) -> str | None:
    try:
        r = subprocess.run(["claude", "-p", "--model", model],
                           input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    return out if r.returncode == 0 and out else None


def load_judgements(sessions: list[dict], call_fn=None) -> None:
    """Gắn điểm giám khảo cho các lượt đáng chấm của mọi phiên: lượt đã có trong
    cache dùng lại; lượt mới chấm tối đa QNOS_JUDGE_MAX (ưu tiên lượt có khối Căn cứ, rồi mới nhất)."""
    model = os.environ.get("QNOS_JUDGE_MODEL", DEFAULT_MODEL)
    call_fn = call_fn or (lambda p: _call_llm(model, p))
    cache: dict[str, dict] = {}
    if JUDGE_FILE.exists():
        try:
            cache = json.loads(JUDGE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    all_items = [(s, l) for s in sessions for l in s["turns"] if needs_scoring(l)]
    unscored = []
    for s, l in all_items:
        key = f'{l.get("session_full") or l.get("session")}:{l.get("seq")}'
        l["_gk_key"] = key
        if key in cache:
            merge(l, cache[key], cache[key].get("_model", model))
        else:
            unscored.append(l)

    newly_generated = os.environ.get("QNOS_JUDGE", "1") != "0"
    judge_cap = int(os.environ.get("QNOS_JUDGE_MAX", "12"))
    if newly_generated and unscored:
        unscored.sort(key=lambda l: (cites_foundations(l), l.get("ts") or ""), reverse=True)
        picked, missed = unscored[:judge_cap], unscored[judge_cap:]
        print(f"  giám khảo: chấm {len(picked)} lượt (model {model})"
              + (f" — {len(missed)} lượt trượt trần QNOS_JUDGE_MAX={judge_cap}, "
                 "sẽ chấm ở các lần build sau" if missed else "") + "…")
        prompts = []
        for l in picked:
            contract_text = ""
            for sub in l.get("subs") or []:
                contract_text = contract_text or _agent_contract(sub.get("kind") or "")
            prompts.append(prompt_of(l, contract_text))
        with ThreadPoolExecutor(max_workers=PARALLELISM) as pool:
            result = list(pool.map(call_fn, prompts))
        n_failed = 0
        for l, out in zip(picked, result):
            scores = parse_verdict(out or "")
            if scores:
                scores["_model"] = model
                cache[l["_gk_key"]] = scores
                merge(l, scores, model)
            else:
                n_failed += 1
        if n_failed:
            print(f"  giám khảo: {n_failed} lượt trả điểm sai khuôn — bỏ qua, lần build sau chấm lại")
        TRACES_DIR.mkdir(exist_ok=True)
        JUDGE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1),
                                  encoding="utf-8")

    for s in sessions:
        for l in s["turns"]:
            l.pop("_gk_key", None)
