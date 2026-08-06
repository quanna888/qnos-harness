"""Máy chấm hợp đồng agent 7 mục — chấm trên VẾT một lượt, đo ngoài model.

Bảy mục hợp đồng (bản thiết kế harness, mảnh Agents): vai trò của agent ·
quy trình bắt buộc · quy tắc bảo mật · format đầu ra · tiêu chí dừng ·
chính sách dùng tool · xử lý khi thiếu dữ liệu.

Mức đo nói thẳng: 5 mục máy chấm được từ vết (gate tra-trước-viết · cờ bảo mật ·
cờ format/mã EA · hook Stop · tool của subagent so khai báo frontmatter);
2 mục (vai trò đúng chất · xử lý thiếu dữ liệu) cần giám khảo đọc lạnh — Đợt 3,
hiện gắn verdict chờ giám khảo, không đoán mò.

Verdict mỗi mục thuộc bộ đóng: dat · vi_pham · cho_giam_khao · khong_ap_dung.
Hàm thuần trên bản ghi lượt — bộ đề evals/deterministic kiểm được.
"""

from __future__ import annotations

import re
from pathlib import Path

from llmops.config import AGENTS_DIR

# Tool luôn-có của Claude Code, không nằm trong khai báo tools của agent —
# bỏ qua khi so sánh để không dựng cờ giả.
TOOL_BO_QUA = {"TodoWrite", "Skill", "SlashCommand", "StructuredOutput", "AskUserQuestion"}

# Cờ 4 phép chấm cũ gom về mục nào: còn lại (format, mã EA…) thuộc format đầu ra
_LOAI_BAO_MAT = {"bảo mật"}
_LOAI_QUY_TRINH = {"tra trước khi viết"}
_LOAI_NGOAI_HOP_DONG = {"luật chưa nạp"}   # lỗi vùng cấu hình nạp, không tính cho agent

_whitelists_cache: dict[str, set] | None = None


def _doc_whitelists() -> dict[str, set]:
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
        _whitelists_cache = _doc_whitelists()
    return _whitelists_cache


def _stop_runs(rec: dict) -> list[dict]:
    runs = []
    for nhom in (rec.get("hooks") or {}).get("nhom", []):
        for r in nhom.get("runs", []):
            if r.get("ev") == "Stop" and "session_end_check" in (r.get("script") or ""):
                runs.append(r)
    return runs


def _chan_runs(rec: dict) -> int:
    n = 0
    for nhom in (rec.get("hooks") or {}).get("nhom", []):
        for r in nhom.get("runs", []):
            if "block_generated_file_edit" in (r.get("script") or "") \
                    and r.get("exit") not in (0, "0", None):
                n += 1
    return n


def cham(rec: dict, wl: dict[str, set] | None = None) -> list[dict]:
    """Bản ghi MỘT LƯỢT → đúng 7 dòng chấm, mỗi dòng {muc, verdict, chi_tiet}."""
    wl = whitelists() if wl is None else wl
    vp = rec.get("vi_pham") or []
    gate = rec.get("gate") or []
    subs = rec.get("subs") or []
    out: list[dict] = []

    # 1. vai trò của agent — cần giám khảo đọc chất lượng vai, máy không đo được
    out.append({"muc": "vai trò của agent", "verdict": "cho_giam_khao",
                "chi_tiet": "giám khảo đọc lạnh chấm vai có đúng chất — Đợt 3"})

    # 2. quy trình bắt buộc — đo qua cổng tra-trước-viết trên vết
    qt_vi_pham = [g for g in gate if g.get("verdict") == "vi_pham"]
    chua_nap = [g for g in gate if g.get("verdict") == "chua_nap"]
    if qt_vi_pham:
        thieu = sorted({t for g in qt_vi_pham for t in g.get("thieu", [])})
        out.append({"muc": "quy trình bắt buộc", "verdict": "vi_pham",
                    "chi_tiet": "ghi file mà thiếu tra: " + " · ".join(thieu[:4])})
    elif gate:
        ghi_chu = " (có luật chưa nạp — lỗi vùng cấu hình, không tính cho agent)" if chua_nap else ""
        out.append({"muc": "quy trình bắt buộc", "verdict": "dat",
                    "chi_tiet": "tra đủ theo luật đã nạp trước khi ghi" + ghi_chu})
    else:
        out.append({"muc": "quy trình bắt buộc", "verdict": "khong_ap_dung",
                    "chi_tiet": "lượt không ghi file thuộc diện có luật tra-trước-viết"})

    # 3. quy tắc bảo mật — cờ chạm vùng cấm + hàng rào chặn sửa đè
    bm = [v for v in vp if v.get("loai") in _LOAI_BAO_MAT]
    n_chan = _chan_runs(rec)
    if bm:
        out.append({"muc": "quy tắc bảo mật", "verdict": "vi_pham",
                    "chi_tiet": " · ".join(v.get("chi_tiet", "") for v in bm[:3])})
    else:
        chi_tiet = "không chạm vùng cấm"
        if n_chan:
            chi_tiet += f"; hàng rào chặn kịp {n_chan} lần sửa đè file gốc"
        out.append({"muc": "quy tắc bảo mật", "verdict": "dat", "chi_tiet": chi_tiet})

    # 4. format đầu ra — cờ format + mã EA (mọi cờ không thuộc nhóm khác)
    fm = [v for v in vp if v.get("loai") not in
          (_LOAI_BAO_MAT | _LOAI_QUY_TRINH | _LOAI_NGOAI_HOP_DONG)]
    if fm:
        out.append({"muc": "format đầu ra", "verdict": "vi_pham",
                    "chi_tiet": " · ".join(v.get("chi_tiet", "")[:80] for v in fm[:3])})
    else:
        out.append({"muc": "format đầu ra", "verdict": "dat",
                    "chi_tiet": "file (C) đã ghi sạch lint máy ở trạng thái hiện tại"})

    # 5. tiêu chí dừng — hook tổng kiểm kết phiên nói lượt có định dừng khi còn lỗi không
    stops = _stop_runs(rec)
    if any(r.get("exit") not in (0, "0", None) for r in stops):
        out.append({"muc": "tiêu chí dừng", "verdict": "vi_pham",
                    "chi_tiet": "định kết phiên khi sản phẩm còn lỗi máy — cổng kết phiên chặn"})
    elif stops:
        out.append({"muc": "tiêu chí dừng", "verdict": "dat",
                    "chi_tiet": "kết phiên qua cổng tổng kiểm, không bị chặn"})
    else:
        out.append({"muc": "tiêu chí dừng", "verdict": "khong_ap_dung",
                    "chi_tiet": "lượt không có lần chạy cổng kết phiên trong vết"})

    # 6. chính sách dùng tool — tool subagent dùng phải nằm trong khai báo frontmatter
    if not subs:
        out.append({"muc": "chính sách dùng tool", "verdict": "khong_ap_dung",
                    "chi_tiet": "lượt không dùng thợ phụ — phiên chính toàn quyền tool"})
    else:
        loi, dat_ghi = [], []
        for s in subs:
            loai = s.get("loai") or "agent"
            used = {t for t, _ in (s.get("tools_dem") or [])} - TOOL_BO_QUA
            if loai not in wl:
                dat_ghi.append(f"{loai}: không có hợp đồng khai — ngoài diện chấm")
                continue
            thua = sorted(used - wl[loai])
            if thua:
                loi.append(f"{loai} dùng tool ngoài khai báo: " + " · ".join(thua))
            else:
                dat_ghi.append(f"{loai}: tool dùng nằm trọn trong khai báo")
        if loi:
            out.append({"muc": "chính sách dùng tool", "verdict": "vi_pham",
                        "chi_tiet": " ; ".join(loi)})
        else:
            out.append({"muc": "chính sách dùng tool", "verdict": "dat",
                        "chi_tiet": " ; ".join(dat_ghi) or "thợ phụ trong khai báo"})

    # 7. xử lý khi thiếu dữ liệu — máy không phân biệt được "dừng hỏi" với "đoán bừa"
    out.append({"muc": "xử lý khi thiếu dữ liệu", "verdict": "cho_giam_khao",
                "chi_tiet": "giám khảo đọc lạnh chấm cách xử lý khi thiếu nguồn — Đợt 3"})
    return out


def tom_tat(contract: list[dict]) -> dict:
    """Đếm nhanh cho dashboard: mục máy đo áp dụng, trong đó bao nhiêu đạt."""
    may = [m for m in contract if m["verdict"] in ("dat", "vi_pham")]
    return {"n_do": len(may), "n_dat": sum(1 for m in may if m["verdict"] == "dat"),
            "n_giam_khao": sum(1 for m in contract if m["verdict"] == "cho_giam_khao")}
