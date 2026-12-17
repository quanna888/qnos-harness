"""Bộ đề cho dashboard — hàng rào cho phần JavaScript nhúng.

JS nhúng không có trình biên dịch nào soi, nên lỗi lệch khóa im lặng: đợt đổi
khóa nội bộ sang tiếng Anh (CLAUDE.md điều 8) đổi NAV_SORTS thành new/old/turns
nhưng bỏ sót bảng so sánh vẫn mang khóa moi/cu/luot. Kết quả: list.sort(undefined)
giữ nguyên thứ tự cũ nhất-trước trong khi nút vẫn ghi "mới nhất", nên phiên mới
nằm tận đáy danh sách 35 mục và Giám đốc tưởng vết không được cập nhật.
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from llmops import dashboard_server
from llmops.contract import score
from llmops.dashboard import (DEFINITIONS, JS, SVG, TEMPLATE_LINES, _boxdoc,
                              _load_sessions, step_label)


def _sort_comparator_keys() -> set[str]:
    """Khóa của bảng so sánh truyền vào list.sort(…)[navSt.sort]."""
    block = re.search(r"list\.sort\((\{.*?\})\[navSt\.sort\]\)", JS, re.S)
    assert block, "không tìm thấy bảng so sánh của list.sort"
    return set(re.findall(r"(\w+):\(a,b\)", block.group(1)))


def test_khoa_sap_xep_trung_khoa_trong_nav_sorts():
    declared = set(re.findall(r"\['(\w+)','[^']+'\]", re.search(
        r"const NAV_SORTS=\[(.*?)\];", JS).group(1)))
    assert declared, "không đọc được NAV_SORTS"
    missing = declared - _sort_comparator_keys()
    assert not missing, f"nút sắp xếp không có hàm so sánh: {sorted(missing)}"


def test_moi_khoa_navst_deu_duoc_khai_khi_khoi_tao():
    """navSt.X đọc một khóa chưa khai thì luôn undefined — bộ lọc chết âm thầm."""
    declared = set(re.findall(r"(\w+):", re.search(r"let navSt=\{(.*?)\};", JS).group(1)))
    used = set(re.findall(r"navSt\.(\w+)", JS))
    assert not (used - declared), f"navSt dùng khóa chưa khai: {sorted(used - declared)}"


def test_sap_xep_moi_nhat_tinh_theo_luot_cuoi():
    """Phiên mở hôm kia mà sáng nay gõ tiếp phải lên đầu, nên mốc là lượt CUỐI."""
    assert "ts:lastTs(s)" in JS
    assert "function lastTs(s)" in JS


def test_danh_sach_phien_hien_ngay_hoat_dong_cuoi_khi_khac_ngay_mo():
    assert "ts.slice(0,10)!==s.date" in JS


def test_load_sessions_doc_duoc_vet_that():
    """Điểm vào thật: vết hiện có phải nạp được thành phiên có lượt."""
    sessions = _load_sessions()
    assert all(s["turns"] and s["id8"] for s in sessions)


# --------------------------------- dựng lại mỗi lần tải trang (dashboard_server)
#
# Ca đêm dựng trang lúc 02:17 rồi thôi, nên việc làm trong ngày không vào trang
# cho tới đêm sau. Máy phục vụ dựng lại ngay trên đường tải trang để bịt chỗ đó.


class _KetQua:
    def __init__(self, returncode=0, stdout="ok", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def _bat_subprocess(monkeypatch, returncode=0):
    """Chặn subprocess.run, trả về danh sách (mod_args, env) đã gọi."""
    calls: list[tuple[list[str], dict]] = []

    def fake_run(cmd, **kw):
        calls.append((cmd[2:], kw.get("env") or {}))
        return _KetQua(returncode=returncode, stderr="dòng lỗi cuối")

    monkeypatch.setattr(dashboard_server.subprocess, "run", fake_run)
    monkeypatch.setattr(dashboard_server, "_last_build", 0.0)
    return calls


def test_tai_trang_thi_gom_vet_roi_dung_lai():
    """Thứ tự bắt buộc: gom vết TRƯỚC, dựng HTML SAU — ngược lại thì trang mới
    vẫn đọc vết cũ."""
    assert [m[0] for m in dashboard_server.BUILD_STEPS] == \
        ["llmops.turn_traces", "llmops.dashboard"]


def test_dung_tren_duong_tai_trang_khong_goi_model(monkeypatch):
    """Recap và giám khảo gọi model — cấm nằm trên đường tải trang."""
    calls = _bat_subprocess(monkeypatch)
    assert dashboard_server.rebuild(now=1000.0) == "đã dựng lại"
    assert len(calls) == 2
    for _, env in calls:
        assert env.get("QNOS_RECAP") == "0" and env.get("QNOS_JUDGE") == "0"


def test_tai_lai_don_dap_khong_dung_chong_nhau(monkeypatch):
    calls = _bat_subprocess(monkeypatch)
    dashboard_server.rebuild(now=1000.0)
    dashboard_server.rebuild(now=1000.5)          # bấm F5 lần nữa ngay sau đó
    assert len(calls) == 2, "lần tải thứ hai đã dựng chồng lên lần đầu"


def test_buoc_dung_hong_thi_van_phuc_vu_trang_cu(monkeypatch):
    """Lỗi trả về thành chuỗi cho log, không ném ra ngoài — người xem thà thấy
    trang cũ còn hơn màn hình lỗi."""
    _bat_subprocess(monkeypatch, returncode=1)
    ket_qua = dashboard_server.rebuild(now=2000.0)
    assert ket_qua.startswith("lỗi llmops.turn_traces")


def test_chi_dung_lai_khi_tai_trang_chinh():
    assert dashboard_server.is_page("/") and dashboard_server.is_page("/index.html")
    assert dashboard_server.is_page("/index.html?v=2")
    assert not dashboard_server.is_page("/favicon.ico")


# ------------------------------------------- khuôn bốn dòng + hai dãy số bước
#
# Trước đợt viết lại, mười ô mô tả mỗi ô một giọng, dài từ 64 tới 483 ký tự, và
# sơ đồ không có thứ tự đọc. Ba hàng rào dưới đây giữ cho khuôn không rã ra khi
# thêm ô mới.

LINE_CAP = 180        # trần một dòng khuôn
DEEP_CAP = 500        # trần khối chi tiết cơ chế
DETAIL_CAP = 240      # trần câu lý do trong bảng chấm

ALL_BOXES = [b for _zone, boxes in DEFINITIONS for b in boxes]


def test_moi_o_deu_du_bon_dong_khuon():
    for b in ALL_BOXES:
        for key, nhan in TEMPLATE_LINES:
            assert b.get(key), f'ô {b["name"]} thiếu dòng «{nhan}»'
            assert len(b[key]) <= LINE_CAP, f'ô {b["name"]} · dòng «{nhan}» dài {len(b[key])} ký tự'
        assert b.get("deep") and len(b["deep"]) <= DEEP_CAP, f'ô {b["name"]}: khối chi tiết hỏng'
        assert b.get("source"), f'ô {b["name"]} thiếu dòng nguồn'


def test_hai_day_so_deu_lien_tuc_va_khong_trung():
    """Mỗi dãy phải là 1..n đủ số, không nhảy cóc, không trùng."""
    for series in ("turn", "after"):
        nums = sorted(b["step"][1] for b in ALL_BOXES
                      if b["step"] and b["step"][0] == series)
        assert nums == list(range(1, len(nums) + 1)), f'dãy {series} lỗi: {nums}'


def test_so_buoc_tren_so_do_khop_voi_dinh_nghia():
    """Số vẽ trên sơ đồ phải khớp số trong định nghĩa — lệch thì người đọc đi
    theo thứ tự sai mà không ai báo."""
    ve = SVG + JS
    for b in ALL_BOXES:
        if not b["step"]:
            continue
        nhan = f'{b["step"][1]} · {b["name"].split()[0]}'
        assert nhan in ve, f'sơ đồ không có nhãn «{nhan}»'


def test_o_la_kho_thi_khong_mang_so_buoc():
    kho = [b for b in ALL_BOXES if not b["step"]]
    assert {b["name"] for b in kho} == {"Procedural", "Semantic", "Episodic"}
    for b in kho:
        assert step_label(b["step"]).startswith("kho")


def test_boxdoc_phu_het_o_tren_so_do():
    """JS tra BOXDOC theo mã ô; thiếu mã nào thì ô đó mở ra trống khuôn."""
    doc = _boxdoc()
    assert set(doc) == {b["key"] for b in ALL_BOXES}
    assert len(doc) == 19


# ------------------------------------- bốn nhãn hiển thị + tám dòng câu hỏi

def _js_dict(name: str) -> dict:
    """Bóc một object hằng trong JS thành dict Python để soi khóa."""
    block = re.search(r"const %s=\{(.*?)\};" % name, JS, re.S)
    assert block, f"không tìm thấy {name} trong JS"
    return dict(re.findall(r"'?([^',{]+?)'?:'([^']*)'", block.group(1)))


def _cac_muc_cham() -> list[dict]:
    rec = {"violations": [], "gate": [], "subs": [], "wrote": ["(C) x.md"], "o": {}}
    return score(rec, wl={})


def test_bon_nhan_hien_khop_dung_bon_khoa_may_doc():
    """Nhãn hiển thị đổi sang tiếng Việt dễ hiểu, nhưng khóa máy đọc phải giữ
    nguyên tiếng Anh (CLAUDE.md điều 8) và phải phủ đủ bốn khóa."""
    labels = _js_dict("LABELS")
    assert set(labels) == {"pass", "violations", "pending_judge", "not_applicable"}
    assert labels["pending_judge"] == "CHƯA CHẤM" and labels["not_applicable"] == "KHÔNG XÉT"


def test_moi_muc_cham_deu_co_dong_cau_hoi():
    questions = _js_dict("QUESTIONS")
    for m in _cac_muc_cham():
        assert m["section"] in questions, f'mục «{m["section"]}» thiếu dòng câu hỏi'
        assert questions[m["section"]].endswith("?")


def test_ly_do_trong_bang_cham_khong_dai_qua_tran():
    for m in _cac_muc_cham():
        assert len(m["detail"]) <= DETAIL_CAP, f'{m["section"]}: {len(m["detail"])} ký tự'
        assert m["detail"][0].isupper(), f'{m["section"]}: câu lý do không mở đầu bằng chữ hoa'


def test_khong_con_nhan_cu_trong_ma_nguon():
    from llmops import contract, dashboard
    for mod in (dashboard, contract):
        src = Path(mod.__file__).read_text(encoding="utf-8")
        for cu in ("CHỜ GIÁM KHẢO", "KHÔNG ÁP DỤNG"):
            assert cu not in src, f"{Path(mod.__file__).name} còn nhãn cũ «{cu}»"


# ------------------------------------------------------- ô Hooks đọc được
#
# Ca thật: panel Hooks đổ ra 21 dòng "10:57:18 · Bash · exit 0 · 43ms" giống hệt
# nhau, gắn nhãn script sai (một nhóm nhiều script mà chỉ hiện script đầu), và
# gọi mọi dòng chữ hook in ra là BẤT THƯỜNG kể cả khi mã thoát bằng 0.

def _hook_runs(*runs):
    from llmops.turn_traces import _variants
    return _variants(list(runs))


def _run(script="a.py", tool="Edit", exit_code=0, err="", kind="quiet", ts="10:00:00"):
    return {"script": script, "tool": tool, "ev": "PreToolUse", "exit": exit_code,
            "err": err, "kind": kind, "ts": ts, "ms": 10}


def test_cac_lan_chay_giong_het_nhau_gop_lam_mot_dong():
    """21 lần chạy y hệt phải thành 1 dòng «× 21», giữ đúng số đếm."""
    variants = _hook_runs(*[_run(ts=f"10:00:{i:02d}") for i in range(21)])
    assert len(variants) == 1
    assert variants[0]["n"] == 21 and len(variants[0]["ts"]) == 21


def test_khac_script_thi_khong_gop_chung():
    variants = _hook_runs(_run(script="a.py"), _run(script="b.js"), _run(script="a.py"))
    assert {v["script"]: v["n"] for v in variants} == {"a.py": 2, "b.js": 1}


def test_gop_van_giu_so_that_khi_vuot_tran_gio_chay():
    """Trần chỉ cắt dãy giờ chạy, KHÔNG được cắt số đếm."""
    variants = _hook_runs(*[_run(ts=f"10:{i // 60:02d}:{i % 60:02d}") for i in range(80)])
    v = variants[0]
    assert v["n"] == 80 and len(v["ts"]) == 30 and v["cat"] == 50


def test_in_chu_ra_ma_ma_thoat_0_thi_khong_phai_bat_thuong():
    """Hook báo «đã nạp xong» từng bị hiện đỏ như lỗi."""
    from llmops.turn_traces import _Scanner
    q = _Scanner()
    q.scan_line({"type": "attachment", "timestamp": "2026-01-01T10:00:00Z",
                 "attachment": {"type": "hook_success", "hookEvent": "SessionStart",
                                "hookName": "SessionStart:startup", "exitCode": 0,
                                "stderr": "[SessionStart] Found 11 recent session(s)",
                                "command": "session-start-bootstrap.js"}})
    run = q.hook_runs[0]
    assert run["kind"] == "note" and run["anomaly"] is False


def test_ma_thoat_khac_0_van_la_chan():
    from llmops.turn_traces import _Scanner
    q = _Scanner()
    q.scan_line({"type": "attachment", "timestamp": "2026-01-01T10:00:00Z",
                 "attachment": {"type": "hook_success", "hookEvent": "PreToolUse",
                                "hookName": "PreToolUse:Edit", "exitCode": 2,
                                "stderr": "chặn", "command": "block_generated_file_edit.py"}})
    run = q.hook_runs[0]
    assert run["kind"] == "blocked" and run["anomaly"] is True


def test_nhom_hook_khai_du_moi_script_da_chay():
    """Một nhóm có thể chạy nhiều script khác nhau; hiện mỗi script đầu là nói dối."""
    from llmops.turn_traces import _Scanner
    q = _Scanner()
    for sc in ("auto-tmux-dev.js", "run-with-flags.js", "auto-tmux-dev.js"):
        q.scan_line({"type": "attachment", "timestamp": "2026-01-01T10:00:00Z",
                     "attachment": {"type": "hook_success", "hookEvent": "PreToolUse",
                                    "hookName": "PreToolUse:Bash", "exitCode": 0,
                                    "command": sc}})
    group = q.result()["hooks"]["group"][0]
    assert group["scripts"] == ["auto-tmux-dev.js", "run-with-flags.js"]


def test_moi_hook_cua_repo_deu_khai_no_kiem_gi():
    """Thêm hook vào manifest mà quên viết một câu nó kiểm gì thì bảng nói
    «repo không biết» về chính hook của mình."""
    from llmops.dashboard import HOOK_PURPOSE
    manifest = json.loads((REPO / "manifests" / "hooks.json").read_text(encoding="utf-8"))
    for h in manifest["hooks"]:
        assert h["script"] in HOOK_PURPOSE, f'hook {h["id"]} thiếu câu nói nó kiểm gì'


def test_khong_goi_dong_chu_la_ten_script():
    """Trường lệnh có khi chỉ là một dòng chữ (ca thật: «Loading ponytail mode...»)."""
    assert "function laScript(sc)" in JS
    assert "khai trong settings" in JS


def test_o_hooks_va_o_agent_deu_co_khuon_bon_dong():
    """Hai ô này vẽ panel riêng nên từng bị bỏ quên khi áp khuôn."""
    for k in ("hooks", "agent"):
        assert f"docBlock('{k}')" in JS, f'ô {k} chưa gắn khuôn bốn dòng'
