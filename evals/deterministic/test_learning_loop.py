"""Bộ đề máy cho vòng học instinct — hai kênh nhập, kho, chọn tiêm, gợi ý cụm."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import learning_loop

LESSONS_MAU = """
## 2026-07-06 — Tự chế trục chiến lược
- **Lỗi:** tự suy thang 3 bước trong khi vault đã có mô hình 4 giai đoạn.
- **Luật rút ra:** trước khi định nghĩa trục chiến lược nào, grep vault tầng chiến lược
  tìm mô hình đã chốt; chỉ tự chế khi chắc chắn chưa tồn tại.

## 2026-07-05 — Mục không có Luật rút ra
- **Lỗi:** mục này thiếu phần luật.
"""


def test_chung_tu_lessons_boc_dung_muc_co_luat():
    ra = learning_loop.distill_from_lessons(LESSONS_MAU)
    assert len(ra) == 1
    assert ra[0]["source"] == "manual" and ra[0]["confidence"] == learning_loop.CONFIDENCE_MANUAL
    assert "grep vault tầng chiến lược" in ra[0]["content"]
    assert "Tự chế trục chiến lược" in ra[0]["trace"]


def test_cat_o_ranh_gioi_cau_khong_cat_giua_tu():
    """Bài học dài hơn ngưỡng phải cắt ở dấu kết câu, không cắt giữa từ.

    Ca hồi quy thật: instinct `a1c28e94` kết thúc bằng «Thin Harness Fat Skil»
    và bản chưng ngày 2026-08-07 mất hai chữ cuối — cả hai do cắt cứng 400 ký tự.
    Instinct cụt câu vẫn được tiêm vào đầu phiên, nên lỗi này làm hỏng lời dặn.
    """
    cau = "Câu này dài vừa đủ để đẩy tổng độ dài vượt ngưỡng cắt của kho. "
    dai = "- **Luật rút ra:** " + cau * 12
    ra = learning_loop.distill_from_lessons("## 2026-01-01 — Bài dài\n" + dai + "\n")
    nd = ra[0]["content"]
    assert len(nd) <= learning_loop.MAX_CONTENT
    assert nd.endswith("."), f"phải kết ở dấu chấm, đang kết bằng: {nd[-20:]!r}"
    assert cau.strip() in nd


def test_khong_co_dau_ket_cau_thi_lui_ve_ranh_gioi_tu():
    """Không có câu nào trong ngưỡng: lùi về khoảng trắng và đánh dấu bị cắt."""
    mot_mach = "- **Luật rút ra:** " + "chuoicucdai " * 60
    ra = learning_loop.distill_from_lessons("## 2026-01-01 — Không dấu câu\n" + mot_mach + "\n")
    nd = ra[0]["content"]
    assert len(nd) <= learning_loop.MAX_CONTENT
    assert nd.endswith("…"), "cắt giữa chừng phải có dấu báo bị cắt"
    assert not nd[:-1].rstrip().endswith("chuoicuc"), "không được cắt giữa từ"


def test_bo_so_thu_tu_cut_o_duoi():
    """«… nội dung. 2.» — số mở mục kế tiếp cũng là dấu chấm, phải bỏ khỏi đuôi."""
    than = "Câu đủ dài để vượt ngưỡng cắt của kho instinct nhà mình. " * 6
    dai = "- **Luật rút ra:** 1. " + than + "2. Ý thứ hai còn dài nữa."
    ra = learning_loop.distill_from_lessons("## 2026-01-01 — Mục đánh số\n" + dai + "\n")
    nd = ra[0]["content"]
    assert not re.search(r"\s\d{1,2}\.$", nd), f"còn số cụt ở đuôi: {nd[-25:]!r}"
    assert nd.endswith(".")


def test_ngan_hon_nguong_thi_giu_nguyen():
    ra = learning_loop.distill_from_lessons(LESSONS_MAU)
    assert not ra[0]["content"].endswith("…")


def test_khong_con_kenh_chung_tu_violations_luat():
    """Vi phạm luật tra-trước-viết KHÔNG được chưng thành instinct nữa.

    Bài học chưng từ cổng đó chỉ chép lại chính dòng luật đang bị vi phạm — dòng
    đó đã có hiệu lực và đã có máy chấm, nên bản chép lại không dạy thêm gì mà
    vẫn chiếm suất nạp đầu phiên. Tín hiệu đi vào cờ đỏ của báo cáo ca đêm.
    """
    assert not hasattr(learning_loop, "chung_tu_vet")


def test_add_to_store_boi_confidence_va_giu_status_tat():
    store = [{"id": "aaaa", "content": "x", "source": "trace", "confidence": 0.4,
            "status": "off", "trace": "cũ"}]
    kho2, added, updated = learning_loop.add_to_store(
        store, [{"id": "aaaa", "content": "x", "source": "trace", "confidence": 0.6,
               "status": "alive", "trace": "mới"},
              {"id": "bbbb", "content": "y", "source": "manual", "confidence": 0.9,
               "status": "alive", "trace": "v"}])
    assert (added, updated) == (1, 1)
    by_id = {i["id"]: i for i in kho2}
    assert by_id["aaaa"]["confidence"] == 0.6
    assert by_id["aaaa"]["status"] == "off"   # người tắt, máy không bật lại
    assert "at" in by_id["bbbb"]


def test_ban_cat_lai_khong_hoi_sinh_bai_da_tat():
    """Sửa chữ trong sổ bài học đổi mã băm — bài Giám đốc đã tắt không được sống lại.

    Ca hồi quy: đổi cách cắt độ dài làm mọi bài dài hơn ngưỡng đổi id. Trạng thái
    tắt bám theo id nên mất, và bài vừa bị thay thế quay lại chiếm suất nạp.
    """
    vet = "tasks/lessons.md — mục «2026-01-01 — Bài đã bị tắt»"
    store = [{"id": "cu00", "content": "bản cũ", "source": "manual", "confidence": 0.9,
              "status": "off", "trace": vet}]
    kho2, added, _ = learning_loop.add_to_store(
        store, [{"id": "moi0", "content": "bản cắt lại", "source": "manual",
                 "confidence": 0.9, "status": "alive", "trace": vet}])
    assert added == 1
    moi = {i["id"]: i for i in kho2}["moi0"]
    assert moi["status"] == "off"


def test_tat_instinct_ghi_ly_do_va_thoi_diem():
    """Tắt một instinct là quyết định của người — phải ghi vì sao và lúc nào.

    Không ghi thì ba tháng sau không ai biết bài này bị tắt vì sai, vì trùng,
    hay vì đã thăng lên file luật vùng.
    """
    from datetime import datetime, timezone

    store = [{"id": "aaaa", "content": "x", "source": "manual", "confidence": 0.9,
              "status": "alive", "trace": "v"}]
    kho2, n = learning_loop.disable(store, "aaaa", "đã thăng lên rules/area/07-ea.md",
                                    now=datetime(2026, 8, 14, 9, 30, tzinfo=timezone.utc))
    assert n == 1
    i = kho2[0]
    assert i["status"] == "off"
    assert i["off_reason"] == "đã thăng lên rules/area/07-ea.md"
    assert i["off_at"] == "2026-08-14T09:30:00+00:00"


def test_tat_instinct_thieu_ly_do_thi_tu_choi():
    store = [{"id": "aaaa", "content": "x", "source": "manual", "confidence": 0.9,
              "status": "alive", "trace": "v"}]
    for thieu in ("", "   ", None):
        with pytest.raises(ValueError):
            learning_loop.disable(store, "aaaa", thieu)
    assert store[0]["status"] == "alive", "từ chối thì kho phải nguyên vẹn"


def test_tat_instinct_id_khong_co_trong_kho_thi_bao_khong():
    store = [{"id": "aaaa", "content": "x", "source": "manual", "confidence": 0.9,
              "status": "alive", "trace": "v"}]
    _, n = learning_loop.disable(store, "khong-co", "gõ nhầm id")
    assert n == 0


def test_ke_thua_trang_thai_tat_mang_theo_ly_do():
    """Bản cắt lại kế thừa trạng thái tắt thì phải kế thừa cả lý do tắt.

    Kế thừa mỗi cờ tắt để lại một dòng «off» không ai giải thích được, đúng
    kiểu mất vết mà đợt này đang sửa.
    """
    vet = "tasks/lessons.md — mục «2026-01-01 — Bài đã bị tắt»"
    store = [{"id": "cu00", "content": "bản cũ", "source": "manual", "confidence": 0.9,
              "status": "off", "trace": vet, "off_at": "2026-08-01T00:00:00+00:00",
              "off_reason": "luật này đã vào CLAUDE.md của vault"}]
    kho2, _, _ = learning_loop.add_to_store(
        store, [{"id": "moi0", "content": "bản cắt lại", "source": "manual",
                 "confidence": 0.9, "status": "alive", "trace": vet}])
    moi = {i["id"]: i for i in kho2}["moi0"]
    assert moi["status"] == "off"
    assert moi["off_reason"] == "luật này đã vào CLAUDE.md của vault"
    assert moi["off_at"] == "2026-08-01T00:00:00+00:00"


def test_pick_to_inject_theo_nguong_va_tran():
    store = [{"id": str(k), "content": "n", "source": "manual", "confidence": 0.6 + k * 0.05,
            "status": "alive", "trace": ""} for k in range(8)]
    store[0]["status"] = "off"
    injected = learning_loop.pick_to_inject(store)
    assert len(injected) <= learning_loop.INJECT_CAP
    assert all(i["confidence"] >= learning_loop.INJECT_THRESHOLD for i in injected)
    assert injected[0]["confidence"] == max(i["confidence"] for i in injected)


def test_goi_y_cum_gom_theo_tu_chung():
    def i(id_, nd):
        return {"id": id_, "content": nd, "source": "manual", "confidence": 0.9,
                "status": "alive", "trace": ""}
    store = [i("a1", "tra artifact danh mục hệ thống trước khi viết"),
           i("a2", "tra artifact danh mục trước khi gắn mã hệ"),
           i("a3", "artifact danh mục là nguồn sự thật, tra trước"),
           i("b1", "chuyện khác hẳn về giọng văn tiếng người")]
    cluster = learning_loop.suggest_clusters(store)
    assert len(cluster) == 1 and {x["id"] for x in cluster[0]} == {"a1", "a2", "a3"}


def test_hook_nap_instinct_im_lang_khi_kho_rong(tmp_path, monkeypatch):
    import json as _json
    import os
    import subprocess
    hook = Path(__file__).resolve().parents[2] / "hooks" / "load_instincts.py"
    env = {**os.environ, "QNOS_HOOK_PROFILE": "standard", "QNOS_DISABLED_HOOKS": ""}
    proc = subprocess.run([sys.executable, str(hook)], input=_json.dumps({}),
                          capture_output=True, text=True, timeout=60, env=env)
    assert proc.returncode == 0


def test_manifest_sessionstart_khong_dung_sao():
    # Ca hồi quy: SessionStart match theo NGUỒN mở phiên (startup/resume/clear),
    # matcher "*" nằm trong settings mà không bao giờ nổ.
    from install.install import HOOK_MANIFEST
    ss = [h for h in HOOK_MANIFEST if h[1] == "SessionStart"]
    assert ss, "manifest phải có hook SessionStart (load-instincts)"
    for h in ss:
        assert h[2] != "*" and "startup" in h[2]


def test_luot_dau_gom_ca_hang_truoc_lenh(tmp_path):
    # Ca hồi quy: hook SessionStart (tiêm instinct) đứng TRƯỚC câu lệnh đầu tiên
    # trong transcript — lượt đầu phải gom từ đầu file, bỏ là mất vết tiêm.
    import json as _json
    from llmops.turn_traces import extract_sessions
    rows = [
        {"type": "attachment", "timestamp": "2026-01-01T08:00:00Z",
         "attachment": {"type": "hook_success", "hookName": "SessionStart:startup",
                        "hookEvent": "SessionStart", "exitCode": 0, "command": "x/load_instincts.py",
                        "stdout": "[qnos-harness] load-instincts: 1 bài học\n- tra nguồn trước khi viết"}},
        {"type": "user", "timestamp": "2026-01-01T08:00:05Z",
         "message": {"role": "user", "content": "câu lệnh đầu tiên"}},
    ]
    tp = tmp_path / "phien.jsonl"
    tp.write_text("\n".join(_json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    recs = extract_sessions(tp, lint_cache={})
    assert len(recs) == 1
    sem = recs[0]["o"]["sem"]
    assert any("instinct" in e["n"] for e in sem), "vết tiêm instinct phải nằm trong lượt đầu"


def test_kho_that_neu_co_thi_dong_nao_cung_du_truong():
    for i in learning_loop.read_store():
        assert i["source"] in ("manual", "trace", "transcript") and i["status"] in ("alive", "off")
        assert 0 <= i["confidence"] <= 1 and i["content"] and i["id"]
