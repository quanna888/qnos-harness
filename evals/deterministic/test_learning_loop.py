"""Bộ đề máy cho vòng học instinct — hai kênh nhập, kho, chọn tiêm, gợi ý cụm."""

import json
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
        assert i["source"] in ("manual", "trace", "transcript") and i["status"] in ("alive", "off", "superseded", "removed")
        assert 0 <= i["confidence"] <= 1 and i["content"] and i["id"]
        # khuôn mới — bản ghi cũ phải được bù mặc định lúc đọc
        assert isinstance(i["cue"], list) and isinstance(i["evidence"], str)
        assert i["verdict"] in learning_loop.VERDICTS


# ---------------------------------------------------------------- khuôn bản ghi theo Harness²
# Ticket «Khuôn bài học có từ khóa kích hoạt và nhãn hiệu quả» (vault, project Harness
# vận hành vault): cue · evidence · verdict thêm vào bản ghi; hai cửa nạp; nhãn do người đặt.

LESSONS_KHUON = """
## 2026-10-20 — Dựng slide theo flex rồi lệch renderer
- **Chuyện xảy ra:** badge số đè lên title khi Giám đốc mở trong trình xem thật.
- **Root cause:** flex tự dàn, mỗi renderer dàn một kiểu.
- **Suy ra (mốc kích hoạt):** vừa định dùng flex cho chỗ có badge lồng trong text thì DỪNG, đổi sang tọa độ tĩnh.
- **Từ khóa kích hoạt:** slide · deck · `báo cáo TGĐ`

## 2026-07-05 — Gạ push trong khi repo không có remote
- **Lỗi:** suốt phiên đề nghị push trong khi repo không có remote.
- **Luật rút ra:** trước khi nhắc push, chạy git remote -v một lần trong phiên.
- **TÁI PHẠM 2026-07-11** ("chưa push gì cả") — bài học nằm ở lớp phải nhớ mới đọc.

## 2026-07-06 — Bài học áp cho mọi việc
- **Lỗi:** tự chế trục chiến lược.
- **Luật rút ra:** trước khi định nghĩa trục chiến lược nào, grep vault tầng chiến lược.
"""


def _kho_khuon():
    return learning_loop.distill_from_lessons(LESSONS_KHUON)


def test_chung_boc_du_bon_truong_cua_khuon():
    slide, push, moi_viec = _kho_khuon()
    assert slide["content"].startswith("vừa định dùng flex"), "nhãn «Suy ra (mốc kích hoạt)» phải chưng được"
    assert slide["cue"] == ["slide", "deck", "báo cáo tgđ"], "từ khóa: chữ thường, bỏ dấu nháy ngược"
    assert slide["evidence"].startswith("badge số đè lên title"), "bằng chứng lấy từ «Chuyện xảy ra»"
    assert slide["verdict"] == learning_loop.VERDICT_DEFAULT, "một ca, chưa có đối chứng → confounded"
    assert push["evidence"].startswith("suốt phiên đề nghị push"), "bằng chứng lấy từ «Lỗi»"
    assert push["verdict"] == "no_effect", "dòng TÁI PHẠM → bài học nạp rồi mà không ăn"
    assert moi_viec["cue"] == [] and moi_viec["verdict"] == learning_loop.VERDICT_DEFAULT


def test_doc_kho_cu_duoc_bu_mac_dinh_khong_sua_ban_vao():
    cu = {"id": "a", "content": "x", "source": "manual", "confidence": 0.9, "status": "alive", "trace": "t"}
    moi = learning_loop.normalize_instinct(cu)
    assert moi["cue"] == [] and moi["evidence"] == "" and moi["verdict"] == "confounded"
    assert "cue" not in cu, "normalize phải trả bản mới, không đụng bản vào"
    assert learning_loop.normalize_instinct({**cu, "cue": "slide · deck"})["cue"] == ["slide", "deck"]
    assert learning_loop.normalize_instinct({**cu, "verdict": "lạ"})["verdict"] == "confounded"


def test_cua_dau_phien_khong_nap_bai_co_tu_khoa_va_bai_bi_loai():
    def i(id_, **k):
        return {"id": id_, "content": "n", "source": "manual", "confidence": 0.9,
                "status": "alive", "trace": "", "cue": [], "verdict": "confounded", **k}
    store = [i("chung"), i("slide", cue=["slide"]), i("hong", verdict="no_effect"),
             i("hai", verdict="hurt"), i("tot", verdict="helped")]
    ids = {x["id"] for x in learning_loop.pick_to_inject(store)}
    assert ids == {"chung", "tot"}, "bài có từ khóa chờ cửa theo lệnh; no_effect/hurt rời mọi cửa"


def test_cua_theo_lenh_khop_tu_khoa_trong_cau_lenh():
    def i(id_, cue, conf=0.9, **k):
        return {"id": id_, "content": f"bài {id_}", "source": "manual", "confidence": conf,
                "status": "alive", "trace": "", "cue": cue, "verdict": "confounded", **k}
    store = [i("s1", ["slide", "deck"]), i("s2", ["báo cáo tgđ"]), i("s3", ["slide"], conf=0.95),
             i("s4", ["slide"], conf=0.8), i("jd", ["tin tuyển"]), i("off", ["slide"], status="off"),
             i("hong", ["slide"], verdict="no_effect"), i("chung", [])]
    picked = learning_loop.pick_for_prompt(store, "Dựng 3 SLIDE báo cáo TGĐ dạng Gantt")
    assert [p["id"] for p in picked] == ["s3", "s1", "s2"], "xếp theo tin cậy, trần 3, bỏ bài tắt/bị loại/không từ khóa"
    assert picked[1]["matched_cue"] == ["slide"], "nói rõ khớp từ nào"
    assert learning_loop.pick_for_prompt(store, "viết tin tuyển AI Platform Engineer")[0]["id"] == "jd"
    assert learning_loop.pick_for_prompt(store, "") == []
    assert learning_loop.pick_for_prompt(store, "chuyện khác hẳn") == []
    lan_hai = learning_loop.pick_for_prompt(store, "thêm slide nữa", exclude={"s3", "s1", "s2"})
    assert [p["id"] for p in lan_hai] == ["s4"], "bài đã nạp trong phiên không nạp lại"


def test_tu_khoa_so_theo_nguyen_tu_khong_so_chuoi_con():
    """«ki» là từ khóa của bài học về Ki nhân viên; so chuỗi con thì nó bắn trúng
    «kiểm», «kiến trúc», «khi» — tức gần như mọi câu lệnh. Chỉ nguyên từ mới tính."""
    assert learning_loop.match_cue(["ki"], "kiểm tra kiến trúc khi cần") == []
    assert learning_loop.match_cue(["ki"], "Ki nhân viên 449505") == ["ki"]
    assert learning_loop.match_cue(["ki"], "xem ki, lương") == ["ki"]
    assert learning_loop.match_cue(["báo cáo tgđ"], "dựng slide báo cáo TGĐ.") == ["báo cáo tgđ"]
    assert learning_loop.match_cue(["jd"], "viết jdx") == []


def test_dat_nhan_hieu_qua_kiem_bo_nhan_va_ly_do_khong_sua_kho_vao():
    from datetime import datetime, timezone

    store = [{"id": "aaaa", "content": "x", "source": "manual", "confidence": 0.9,
              "status": "alive", "trace": "v", "cue": [], "evidence": "", "verdict": "confounded"}]
    with pytest.raises(ValueError):
        learning_loop.set_verdict(store, "aaaa", "nhãn-lạ", "lý do")
    with pytest.raises(ValueError):
        learning_loop.set_verdict(store, "aaaa", "helped", "  ")
    assert store[0]["verdict"] == "confounded", "từ chối thì kho phải nguyên vẹn"
    kho2, n = learning_loop.set_verdict(store, "aaaa", "helped", "ba phiên sau không tái phạm",
                                        now=datetime(2026, 10, 20, 9, 0, tzinfo=timezone.utc))
    assert n == 1 and kho2[0]["verdict"] == "helped"
    assert kho2[0]["verdict_at"] == "2026-10-20T09:00:00+00:00"
    assert kho2[0]["verdict_note"] == "ba phiên sau không tái phạm"
    assert store[0]["verdict"] == "confounded", "set_verdict trả kho mới, không sửa kho vào"
    _, n0 = learning_loop.set_verdict(store, "khong-co", "hurt", "gõ nhầm id")
    assert n0 == 0


def test_may_chung_khong_ghi_de_nhan_nguoi_da_dat_nhung_bo_sung_tu_khoa():
    cu = {"id": "aaaa", "content": "x", "source": "manual", "confidence": 0.9, "status": "alive",
          "trace": "v", "cue": [], "evidence": "", "verdict": "helped",
          "verdict_at": "2026-10-01T00:00:00+00:00", "verdict_note": "người đặt"}
    uv = {"id": "aaaa", "content": "x", "source": "manual", "confidence": 0.9, "status": "alive",
          "trace": "v", "cue": ["slide"], "evidence": "ca thật", "verdict": "no_effect"}
    kho2, added, updated = learning_loop.add_to_store([cu], [uv])
    assert (added, updated) == (0, 0)
    i = kho2[0]
    assert i["verdict"] == "helped", "nhãn người đặt thắng nhãn máy suy từ sổ"
    assert i["cue"] == ["slide"] and i["evidence"] == "ca thật", "từ khóa và bằng chứng theo sổ"
    # chưa có người đặt → nhãn từ sổ được áp, kèm ghi chú nguồn
    cu2 = {**cu}
    cu2.pop("verdict_at"), cu2.pop("verdict_note")
    cu2["verdict"] = "confounded"
    kho3, _, _ = learning_loop.add_to_store([cu2], [uv])
    assert kho3[0]["verdict"] == "no_effect" and "TÁI PHẠM" in kho3[0]["verdict_note"]


def test_co_do_ca_dem_cho_bai_bi_loai_va_do_phu():
    def i(id_, **k):
        return {"id": id_, "content": "nội dung " + id_, "source": "manual", "confidence": 0.9,
                "status": "alive", "trace": "", "cue": [], "evidence": "", "verdict": "confounded", **k}
    store = [i("a"), i("b", verdict="no_effect", verdict_note="tái phạm 11/07"),
             i("c", verdict="hurt"), i("d", cue=["slide"]), i("e", status="off", verdict="hurt")]
    flags = learning_loop.red_flags(store)
    assert len(flags) == 2, "chỉ bài SỐNG mang no_effect/hurt"
    assert any("tái phạm" in f and " b " in f and "tái phạm 11/07" in f for f in flags)
    assert any("gây làm sai" in f and " c " in f for f in flags)
    c = learning_loop.coverage(store)
    assert c == {"alive": 4, "with_cue": 1, "session_start_pool": 1, "session_start": 1,
                 "with_fix_target": 0,
                 "verdicts": {"helped": 0, "hurt": 1, "no_effect": 1, "confounded": 2}}
    assert any("no_effect 1" in line for line in learning_loop.coverage_lines(store))


def test_hook_theo_lenh_im_lang_khi_khong_co_cau_lenh():
    import json as _json
    import os
    import subprocess
    hook = Path(__file__).resolve().parents[2] / "hooks" / "load_instincts_for_prompt.py"
    env = {**os.environ, "QNOS_HOOK_PROFILE": "standard", "QNOS_DISABLED_HOOKS": ""}
    for payload in ({}, {"prompt": "   ", "session_id": "test"}):
        proc = subprocess.run([sys.executable, str(hook)], input=_json.dumps(payload),
                              capture_output=True, text=True, timeout=60, env=env)
        assert proc.returncode == 0 and proc.stdout == ""


def test_manifest_co_dung_mot_hook_theo_lenh_va_cong_tac_biet_no():
    from hooks import hook_switch
    from install.install import HOOK_MANIFEST
    ups = [h for h in HOOK_MANIFEST if h[1] == "UserPromptSubmit"]
    assert len(ups) == 1 and ups[0][3] == "load_instincts_for_prompt.py"
    assert "load-instincts-for-prompt" in hook_switch._MIN_PROFILE


# ------------------------------- cửa đầu phiên xoay vòng (sửa ngày 13/11/2026)
# Trước bản sửa: mọi bài tay cùng điểm 0,9 nên sáu bài vào kho sớm nhất giữ sáu chỗ
# mãi, mười bài không từ khóa khác chưa từng được nạp.

def _bai(id_, at="2026-08-01T00:00:00+00:00", **k):
    return {"id": id_, "content": "n", "source": "manual", "confidence": 0.9,
            "status": "alive", "trace": "", "cue": [], "verdict": "confounded",
            "at": at, **k}


def test_bai_chua_tung_nap_duoc_uu_tien_hon_bai_vua_nap():
    store = [_bai(f"b{k}", at=f"2026-08-0{k + 1}T00:00:00+00:00") for k in range(8)]
    last = {f"b{k}": "2026-11-12T00:00:00+00:00" for k in range(6)}
    ids = [i["id"] for i in learning_loop.pick_to_inject(store, last_injected=last)]
    assert ids[:2] == ["b6", "b7"] and len(ids) == learning_loop.INJECT_CAP


def test_moi_bai_deu_toi_luot_sau_vai_phien(tmp_path):
    """16 bài, 6 chỗ: sau ba phiên mọi bài đã được nạp ít nhất một lần."""
    ledger = tmp_path / "session-injected.json"
    store = [_bai(f"b{k:02d}", at=f"2026-08-{k + 1:02d}T00:00:00+00:00") for k in range(16)]
    seen = set()
    for n in range(3):
        picked = learning_loop.pick_for_session(store, f"s{n}", "startup", ledger,
                                                now=f"2026-11-13T0{n}:00:00+00:00")
        seen |= {i["id"] for i in picked}
    assert seen == {i["id"] for i in store}


def test_bai_co_ich_luon_dung_truoc():
    store = [_bai("cu"), _bai("tot", verdict="helped")]
    last = {"tot": "2026-11-13T00:00:00+00:00"}
    ids = [i["id"] for i in learning_loop.pick_to_inject(store, last_injected=last, cap=1)]
    assert ids == ["tot"], "bài Giám đốc đã chấm có ích giữ chỗ dù vừa được nạp"


def test_mo_lai_phien_cu_giu_dung_bo_bai_cu(tmp_path):
    """Mở lại một phiên đang dở thì nạp lại đúng bộ bài phiên đó đã có, không xoay sang
    bộ mới, để ngữ cảnh của phiên không bị nhồi thêm sáu bài khác."""
    ledger = tmp_path / "session-injected.json"
    store = [_bai(f"b{k:02d}") for k in range(12)]
    first = [i["id"] for i in learning_loop.pick_for_session(
        store, "s1", "startup", ledger, now="2026-11-13T01:00:00+00:00")]
    learning_loop.pick_for_session(store, "s2", "startup", ledger,
                                   now="2026-11-13T02:00:00+00:00")
    again = [i["id"] for i in learning_loop.pick_for_session(
        store, "s1", "resume", ledger, now="2026-11-13T03:00:00+00:00")]
    assert again == first


def test_so_nap_hong_thi_van_chon_duoc(tmp_path):
    ledger = tmp_path / "session-injected.json"
    ledger.write_text("{không phải json", encoding="utf-8")
    picked = learning_loop.pick_for_session([_bai("a")], "s1", "startup", ledger,
                                            now="2026-11-13T01:00:00+00:00")
    assert [i["id"] for i in picked] == ["a"]
    assert json.loads(ledger.read_text(encoding="utf-8"))["last"]["a"]


def test_so_nap_bo_phien_qua_hai_tuan(tmp_path):
    ledger = tmp_path / "session-injected.json"
    store = [_bai("a")]
    learning_loop.pick_for_session(store, "cu", "startup", ledger,
                                   now="2026-10-01T00:00:00+00:00")
    learning_loop.pick_for_session(store, "moi", "startup", ledger,
                                   now="2026-11-13T00:00:00+00:00")
    sessions = json.loads(ledger.read_text(encoding="utf-8"))["sessions"]
    assert set(sessions) == {"moi"}


def test_khong_co_ma_phien_thi_khong_ghi_so(tmp_path):
    """Chạy hook bằng tay hoặc từ bộ đề không có mã phiên: vẫn chọn bài nhưng không
    ghi sổ, để lần chạy thử không làm lệch vòng xoay của phiên thật."""
    ledger = tmp_path / "session-injected.json"
    picked = learning_loop.pick_for_session([_bai("a")], "", "startup", ledger,
                                            now="2026-11-13T01:00:00+00:00")
    assert [i["id"] for i in picked] == ["a"] and not ledger.exists()


# ------------------- nhóm công việc và cấu phần phải sửa (thêm ngày 10/12/2026)
# Vòng học dựng lại theo sáu bước: mỗi bài học phải chỉ ra nó thuộc nhóm công việc
# nào và phải sửa vào cấu phần nào của harness.

_MUC_CO_NOI_SUA = """# Sổ

## 2026-12-09 — Dùng cụm nén làm tên cột
- **Chuyện xảy ra:** tôi dùng cụm "số thay đổi nghiệm thu" làm tên cột.
- **Suy ra:** trước khi gửi bảng số, viết lại mọi tên cột thành lời đời thường.
- **Nhóm công việc:** trả lời và giải thích trong chat
- **Cấu phần phải sửa:** Quan sát — hook `check_reply.py`
"""


def test_chung_boc_nhom_cong_viec_va_cau_phan_phai_sua():
    (bai,) = learning_loop.distill_from_lessons(_MUC_CO_NOI_SUA)
    assert bai["work_group"] == "trả lời và giải thích trong chat"
    assert bai["fix_target"] == "Quan sát — hook `check_reply.py`"


def test_muc_cu_khong_co_hai_dong_thi_de_rong():
    (bai,) = learning_loop.distill_from_lessons(
        "## 2026-08-01 — x\n- **Lỗi:** a\n- **Suy ra:** làm b trước khi gửi bảng.\n")
    assert bai["work_group"] == "" and bai["fix_target"] == ""
    cu = {"id": "a", "content": "x", "source": "manual", "confidence": 0.9, "status": "alive", "trace": "t"}
    moi = learning_loop.normalize_instinct(cu)
    assert moi["work_group"] == "" and moi["fix_target"] == ""


def test_so_ghi_noi_sua_thi_kho_cap_nhat_theo():
    (uv,) = learning_loop.distill_from_lessons(_MUC_CO_NOI_SUA)
    cu = {**uv, "work_group": "", "fix_target": ""}
    kho, _, _ = learning_loop.add_to_store([cu], [uv])
    assert kho[0]["work_group"] == "trả lời và giải thích trong chat"
    assert kho[0]["fix_target"].startswith("Quan sát")


def test_do_phu_dem_bai_da_ghi_cau_phan_phai_sua():
    (co,) = learning_loop.distill_from_lessons(_MUC_CO_NOI_SUA)
    chua = {**co, "id": "khac", "work_group": "", "fix_target": ""}
    c = learning_loop.coverage([co, chua])
    assert c["with_fix_target"] == 1
    assert any("cấu phần phải sửa" in line for line in learning_loop.coverage_lines([co, chua]))


def test_sua_so_thi_ban_cu_cung_muc_roi_kho():
    """Sửa câu Suy ra trong sổ sinh bản mới; bản cũ cùng mục phải rời cửa nạp.

    Ca thật 14/12/2026: sửa hai mục về khuôn, máy thêm bản mới nhưng để bản cũ
    sống, hai lời dặn ngược nhau cùng được nạp.
    """
    vet = "tasks/lessons.md — mục «2026-12-03 — Đề xuất mạch kể»"
    store = [{"id": "cu00", "content": "dựng khuôn trước", "source": "manual",
              "confidence": 0.9, "status": "alive", "trace": vet}]
    kho2, added, _ = learning_loop.add_to_store(
        store, [{"id": "moi0", "content": "đúc khuôn từ văn bản thật", "source": "manual",
                 "confidence": 0.9, "status": "alive", "trace": vet}])
    by_id = {i["id"]: i for i in kho2}
    assert added == 1
    assert by_id["moi0"]["status"] == "alive"
    assert by_id["cu00"]["status"] == "superseded"
    assert by_id["cu00"]["superseded_by"] == "moi0"


def test_ban_bi_thay_the_khong_truyen_trang_thai_tat():
    """Bản cũ rời kho vì sổ được sửa thì lần sửa sau không được tắt lây bản mới."""
    vet = "tasks/lessons.md — mục «2026-12-03 — Đề xuất mạch kể»"
    store = [{"id": "cu00", "content": "v1", "source": "manual", "confidence": 0.9,
              "status": "alive", "trace": vet}]
    store, _, _ = learning_loop.add_to_store(
        store, [{"id": "moi1", "content": "v2", "source": "manual", "confidence": 0.9,
                 "status": "alive", "trace": vet}])
    store, _, _ = learning_loop.add_to_store(
        store, [{"id": "moi2", "content": "v3", "source": "manual", "confidence": 0.9,
                 "status": "alive", "trace": vet}])
    by_id = {i["id"]: i for i in store}
    assert by_id["moi2"]["status"] == "alive"
    assert by_id["moi1"]["status"] == "superseded"


def test_ban_tat_tay_cu_hon_ban_song_thi_khong_truyen():
    """Kho đã có một bản tắt tay và một bản sống cùng mục: bản sống là quyết định
    mới nhất, nên lần sửa sổ kế tiếp không kế thừa trạng thái tắt của bản cũ."""
    vet = "tasks/lessons.md — mục «2026-11-25 — Xếp báo cáo slide»"
    store = [{"id": "cu00", "content": "v1", "source": "manual", "confidence": 0.9,
              "status": "off", "off_reason": "bản cũ", "trace": vet},
             {"id": "moi1", "content": "v2", "source": "manual", "confidence": 0.9,
              "status": "alive", "trace": vet}]
    kho2, _, _ = learning_loop.add_to_store(
        store, [{"id": "moi2", "content": "v3", "source": "manual", "confidence": 0.9,
                 "status": "alive", "trace": vet}])
    by_id = {i["id"]: i for i in kho2}
    assert by_id["moi2"]["status"] == "alive"
    assert by_id["moi1"]["status"] == "superseded"
    assert by_id["cu00"]["status"] == "superseded"


def test_muc_bi_xoa_khoi_so_thi_bai_roi_kho():
    """Giám đốc xóa hẳn một mục khỏi sổ: bài đã chưng từ mục đó không được nạp nữa.

    Bài từ nguồn khác (vết phiên) và bài người đã tắt giữ nguyên.
    """
    con = "tasks/lessons.md — mục «2026-12-01 — Mục còn trong sổ»"
    xoa = "tasks/lessons.md — mục «2026-11-01 — Mục đã xóa khỏi sổ»"
    store = [{"id": "con0", "source": "manual", "status": "alive", "trace": con},
             {"id": "xoa0", "source": "manual", "status": "alive", "trace": xoa},
             {"id": "tat0", "source": "manual", "status": "off", "trace": xoa},
             {"id": "vet0", "source": "transcript", "status": "alive", "trace": "phiên abc"}]
    kho2, n = learning_loop.retire_removed(
        store, [{"id": "con0", "source": "manual", "trace": con}])
    by_id = {i["id"]: i for i in kho2}
    assert n == 1
    assert by_id["xoa0"]["status"] == "removed"
    assert "removed_at" in by_id["xoa0"]
    assert by_id["con0"]["status"] == "alive"
    assert by_id["tat0"]["status"] == "off"
    assert by_id["vet0"]["status"] == "alive"


def test_so_rong_thi_khong_rut_bai_nao():
    """Đọc sổ hỏng hoặc rỗng không được xóa sạch kho."""
    store = [{"id": "a", "source": "manual", "status": "alive",
              "trace": "tasks/lessons.md — mục «x»"}]
    kho2, n = learning_loop.retire_removed(store, [])
    assert n == 0 and kho2[0]["status"] == "alive"


def test_bai_tai_pham_het_co_do_khi_co_phep_kiem_that():
    def i(id_, **k):
        return {"id": id_, "content": "nội dung " + id_, "source": "manual", "confidence": 0.9,
                "status": "alive", "trace": "", "cue": [], "evidence": "", "verdict": "no_effect", **k}
    store = [i("a"), i("b", lesson_check="ma-dung-tro"), i("c", lesson_check="khong-co-that")]
    flags = learning_loop.red_flags(store, known_checks={"ma-dung-tro"})
    assert len(flags) == 2
    assert any(" a " in f and "chưa có phép kiểm" in f for f in flags)
    assert any(" c " in f and "khong-co-that" in f for f in flags)


def test_may_chung_doc_nhan_phep_kiem():
    so = ("## 2026-12-17 — Bài\n- **Chuyện xảy ra:** ca.\n- **Suy ra:** dặn.\n"
          "- **TÁI PHẠM 2026-12-18:** lặp.\n- **Phép kiểm:** ma-dung-tro\n")
    assert learning_loop.distill_from_lessons(so)[0]["lesson_check"] == "ma-dung-tro"
