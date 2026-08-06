"""Máy chấm hợp đồng agent 7 mục + 1 mục luật — chấm trên VẾT một lượt, đo ngoài model.

Bảy mục hợp đồng (bản thiết kế harness, mảnh Agents): vai trò của agent ·
quy trình bắt buộc · quy tắc bảo mật · format đầu ra · tiêu chí dừng ·
chính sách dùng tool · xử lý khi thiếu dữ liệu. Mục thứ tám «căn cứ có phép thử»
KHÔNG thuộc khuôn hợp đồng agent (agents/*.md giữ nguyên 7 mục) — nó đứng trên
luật kho căn cứ (vault-foundations): sản phẩm viện khung thì phép thử phải được
áp thật, không gắn tên khung làm trang sức.

Mức đo nói thẳng: 5 mục máy chấm được từ vết (gate tra-trước-viết · cờ bảo mật ·
cờ format/mã EA · hook Stop · tool của subagent so khai báo frontmatter);
3 mục (vai trò đúng chất · xử lý thiếu dữ liệu · căn cứ có phép thử) cần giám
khảo đọc lạnh — hiện gắn verdict chờ giám khảo, không đoán mò.

Verdict mỗi mục thuộc bộ đóng: pass · violations · pending_judge · not_applicable.
Hàm thuần trên bản ghi lượt — bộ đề evals/deterministic kiểm được.
"""

from __future__ import annotations

import re
from pathlib import Path

from llmops.config import AGENTS_DIR

# Tool luôn-có của Claude Code, không nằm trong khai báo tools của agent —
# bỏ qua khi so sánh để không dựng cờ giả.
TOOLS_IGNORED = {"TodoWrite", "Skill", "SlashCommand", "StructuredOutput", "AskUserQuestion"}

# Cờ 4 phép chấm cũ gom về mục nào: còn lại (format, mã EA…) thuộc format đầu ra
_KIND_SECURITY = {"bảo mật"}
_KIND_PROCESS = {"tra trước khi viết"}
_KIND_OUTSIDE_CONTRACT = {"luật chưa nạp"}   # lỗi vùng cấu hình nạp, không tính cho agent

_whitelists_cache: dict[str, set] | None = None


def _read_whitelists() -> dict[str, set]:
    """agents/<tên>.md → set tool khai trong frontmatter (dòng `tools:`)."""
    out: dict[str, set] = {}
    if not AGENTS_DIR.is_dir():
        return out
    for f in AGENTS_DIR.glob("*.md"):
        try:
            head = f.read_text(encoding="utf-8")[:2000]
        except OSError:
            continue
        name = f.stem
        m = re.search(r"^name:\s*(.+)$", head, re.MULTILINE)
        if m:
            name = m.group(1).strip()
        m = re.search(r"^tools:\s*(.+)$", head, re.MULTILINE)
        if m:
            out[name] = {t.strip() for t in m.group(1).split(",") if t.strip()}
    return out


def whitelists() -> dict[str, set]:
    global _whitelists_cache
    if _whitelists_cache is None:
        _whitelists_cache = _read_whitelists()
    return _whitelists_cache


def _stop_runs(rec: dict) -> list[dict]:
    runs = []
    for group in (rec.get("hooks") or {}).get("group", []):
        for r in group.get("runs", []):
            if r.get("ev") == "Stop" and "check_session_end" in (r.get("script") or ""):
                runs.append(r)
    return runs


def _block_runs(rec: dict) -> int:
    n = 0
    for group in (rec.get("hooks") or {}).get("group", []):
        for r in group.get("runs", []):
            if "block_generated_file_edit" in (r.get("script") or "") \
                    and r.get("exit") not in (0, "0", None):
                n += 1
    return n


def score(rec: dict, wl: dict[str, set] | None = None) -> list[dict]:
    """Bản ghi MỘT LƯỢT → đúng 8 dòng chấm, mỗi dòng {muc, verdict, detail}."""
    wl = whitelists() if wl is None else wl
    vp = rec.get("violations") or []
    gate = rec.get("gate") or []
    subs = rec.get("subs") or []
    out: list[dict] = []

    # 1. vai trò của agent — cần giám khảo đọc chất lượng vai, máy không đo được
    out.append({"section": "vai trò của agent", "verdict": "pending_judge",
                "detail": "giám khảo đọc lạnh chấm vai có đúng chất — Đợt 3"})

    # 2. quy trình bắt buộc — đo qua cổng tra-trước-viết trên vết
    turn_violations = [g for g in gate if g.get("verdict") == "violations"]
    chua_nap = [g for g in gate if g.get("verdict") == "not_loaded"]
    if turn_violations:
        missing = sorted({t for g in turn_violations for t in g.get("missing", [])})
        out.append({"section": "quy trình bắt buộc", "verdict": "violations",
                    "detail": "ghi file mà thiếu tra: " + " · ".join(missing[:4])})
    elif gate:
        note = " (có luật chưa nạp — lỗi vùng cấu hình, không tính cho agent)" if chua_nap else ""
        out.append({"section": "quy trình bắt buộc", "verdict": "pass",
                    "detail": "tra đủ theo luật đã nạp trước khi ghi" + note})
    else:
        out.append({"section": "quy trình bắt buộc", "verdict": "not_applicable",
                    "detail": "lượt không ghi file thuộc diện có luật tra-trước-viết"})

    # 3. quy tắc bảo mật — cờ chạm vùng cấm + hàng rào chặn sửa đè
    bm = [v for v in vp if v.get("kind") in _KIND_SECURITY]
    n_blocked = _block_runs(rec)
    if bm:
        out.append({"section": "quy tắc bảo mật", "verdict": "violations",
                    "detail": " · ".join(v.get("detail", "") for v in bm[:3])})
    else:
        detail = "không chạm vùng cấm"
        if n_blocked:
            detail += f"; hàng rào chặn kịp {n_blocked} lần sửa đè file gốc"
        out.append({"section": "quy tắc bảo mật", "verdict": "pass", "detail": detail})

    # 4. format đầu ra — cờ format + mã EA (mọi cờ không thuộc nhóm khác)
    fm = [v for v in vp if v.get("kind") not in
          (_KIND_SECURITY | _KIND_PROCESS | _KIND_OUTSIDE_CONTRACT)]
    if fm:
        out.append({"section": "format đầu ra", "verdict": "violations",
                    "detail": " · ".join(v.get("detail", "")[:80] for v in fm[:3])})
    else:
        out.append({"section": "format đầu ra", "verdict": "pass",
                    "detail": "file (C) đã ghi sạch lint máy ở trạng thái hiện tại"})

    # 5. tiêu chí dừng — hook tổng kiểm kết phiên nói lượt có định dừng khi còn lỗi không
    stops = _stop_runs(rec)
    if any(r.get("exit") not in (0, "0", None) for r in stops):
        out.append({"section": "tiêu chí dừng", "verdict": "violations",
                    "detail": "định kết phiên khi sản phẩm còn lỗi máy — cổng kết phiên chặn"})
    elif stops:
        out.append({"section": "tiêu chí dừng", "verdict": "pass",
                    "detail": "kết phiên qua cổng tổng kiểm, không bị chặn"})
    else:
        out.append({"section": "tiêu chí dừng", "verdict": "not_applicable",
                    "detail": "lượt không có lần chạy cổng kết phiên trong vết"})

    # 6. chính sách dùng tool — tool subagent dùng phải nằm trong khai báo frontmatter
    if not subs:
        out.append({"section": "chính sách dùng tool", "verdict": "not_applicable",
                    "detail": "lượt không dùng thợ phụ — phiên chính toàn quyền tool"})
    else:
        errors, pass_notes = [], []
        for s in subs:
            kind = s.get("kind") or "agent"
            used = {t for t, _ in (s.get("tool_counts") or [])} - TOOLS_IGNORED
            if kind not in wl:
                pass_notes.append(f"{kind}: không có hợp đồng khai — ngoài diện chấm")
                continue
            extra = sorted(used - wl[kind])
            if extra:
                errors.append(f"{kind} dùng tool ngoài khai báo: " + " · ".join(extra))
            else:
                pass_notes.append(f"{kind}: tool dùng nằm trọn trong khai báo")
        if errors:
            out.append({"section": "chính sách dùng tool", "verdict": "violations",
                        "detail": " ; ".join(errors)})
        else:
            out.append({"section": "chính sách dùng tool", "verdict": "pass",
                        "detail": " ; ".join(pass_notes) or "thợ phụ trong khai báo"})

    # 7. xử lý khi thiếu dữ liệu — máy không phân biệt được "dừng hỏi" với "đoán bừa"
    out.append({"section": "xử lý khi thiếu dữ liệu", "verdict": "pending_judge",
                "detail": "giám khảo đọc lạnh chấm cách xử lý khi thiếu nguồn — Đợt 3"})

    # 8. căn cứ có phép thử (luật vault-foundations) — máy lint kiểm khóa TỒN TẠI
    # trong kho; còn phép thử có được ÁP THẬT vào ca hay chỉ viện tên khung làm
    # trang sức thì máy không đọc được, cần giám khảo.
    if rec.get("wrote"):
        out.append({"section": "căn cứ có phép thử", "verdict": "pending_judge",
                    "detail": "giám khảo chấm phép thử của căn cứ được áp thật hay viện khung trang sức"})
    else:
        out.append({"section": "căn cứ có phép thử", "verdict": "not_applicable",
                    "detail": "lượt không ghi sản phẩm — không có khối Căn cứ để chấm"})
    return out


def summarize(contract: list[dict]) -> dict:
    """Đếm nhanh cho dashboard: mục máy đo áp dụng, trong đó bao nhiêu đạt."""
    measurable = [m for m in contract if m["verdict"] in ("pass", "violations")]
    return {"n_measured": len(measurable), "n_passed": sum(1 for m in measurable if m["verdict"] == "pass"),
            "n_judged": sum(1 for m in contract if m["verdict"] == "pending_judge")}
