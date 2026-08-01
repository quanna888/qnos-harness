"""Bộ đề máy cho vòng học instinct — hai kênh nhập, kho, chọn tiêm, gợi ý cụm."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import vong_hoc

LESSONS_MAU = """
## 2026-07-06 — Tự chế trục chiến lược
- **Lỗi:** tự suy thang 3 bước trong khi vault đã có mô hình 4 giai đoạn.
- **Luật rút ra:** trước khi định nghĩa trục chiến lược nào, grep vault tầng chiến lược
  tìm mô hình đã chốt; chỉ tự chế khi chắc chắn chưa tồn tại.

## 2026-07-05 — Mục không có Luật rút ra
- **Lỗi:** mục này thiếu phần luật.
"""


def test_chung_tu_lessons_boc_dung_muc_co_luat():
    ra = vong_hoc.chung_tu_lessons(LESSONS_MAU)
    assert len(ra) == 1
    assert ra[0]["nguon"] == "tay" and ra[0]["tin_cay"] == vong_hoc.TIN_CAY_TAY
    assert "grep vault tầng chiến lược" in ra[0]["noi_dung"]
    assert "Tự chế trục chiến lược" in ra[0]["vet"]


def _luot_gate(target, thieu, phien="p1", stt=1):
    return {"phien": phien, "stt": stt,
            "gate": [{"verdict": "vi_pham", "target": target, "thieu": [thieu]}]}


def test_chung_tu_vet_can_lap_tu_2_luot():
    mot_lan = vong_hoc.chung_tu_vet([_luot_gate("ea", "`(C) D — Applications Map.md`")])
    assert mot_lan == []
    lap = vong_hoc.chung_tu_vet([_luot_gate("ea", "X", stt=1), _luot_gate("ea", "X", stt=2),
                                 _luot_gate("ea", "X", stt=3)])
    assert len(lap) == 1
    assert lap[0]["nguon"] == "vet"
    assert lap[0]["tin_cay"] == round(vong_hoc.TIN_CAY_VET_GOC + 3 * vong_hoc.TIN_CAY_VET_BOI, 2)


def test_nhap_kho_boi_tin_cay_va_giu_trang_thai_tat():
    kho = [{"id": "aaaa", "noi_dung": "x", "nguon": "vet", "tin_cay": 0.4,
            "trang_thai": "tat", "vet": "cũ"}]
    kho2, them, cap_nhat = vong_hoc.nhap_kho(
        kho, [{"id": "aaaa", "noi_dung": "x", "nguon": "vet", "tin_cay": 0.6,
               "trang_thai": "song", "vet": "mới"},
              {"id": "bbbb", "noi_dung": "y", "nguon": "tay", "tin_cay": 0.9,
               "trang_thai": "song", "vet": "v"}])
    assert (them, cap_nhat) == (1, 1)
    theo_id = {i["id"]: i for i in kho2}
    assert theo_id["aaaa"]["tin_cay"] == 0.6
    assert theo_id["aaaa"]["trang_thai"] == "tat"   # người tắt, máy không bật lại
    assert "luc" in theo_id["bbbb"]


def test_chon_tiem_theo_nguong_va_tran():
    kho = [{"id": str(k), "noi_dung": "n", "nguon": "tay", "tin_cay": 0.6 + k * 0.05,
            "trang_thai": "song", "vet": ""} for k in range(8)]
    kho[0]["trang_thai"] = "tat"
    tiem = vong_hoc.chon_tiem(kho)
    assert len(tiem) <= vong_hoc.TRAN_TIEM
    assert all(i["tin_cay"] >= vong_hoc.NGUONG_TIEM for i in tiem)
    assert tiem[0]["tin_cay"] == max(i["tin_cay"] for i in tiem)


def test_goi_y_cum_gom_theo_tu_chung():
    def i(id_, nd):
        return {"id": id_, "noi_dung": nd, "nguon": "tay", "tin_cay": 0.9,
                "trang_thai": "song", "vet": ""}
    kho = [i("a1", "tra artifact danh mục hệ thống trước khi viết"),
           i("a2", "tra artifact danh mục trước khi gắn mã hệ"),
           i("a3", "artifact danh mục là nguồn sự thật, tra trước"),
           i("b1", "chuyện khác hẳn về giọng văn tiếng người")]
    cum = vong_hoc.goi_y_cum(kho)
    assert len(cum) == 1 and {x["id"] for x in cum[0]} == {"a1", "a2", "a3"}


def test_hook_nap_instinct_im_lang_khi_kho_rong(tmp_path, monkeypatch):
    import json as _json
    import os
    import subprocess
    hook = Path(__file__).resolve().parents[2] / "hooks" / "nap_instinct.py"
    env = {**os.environ, "QNOS_HOOK_PROFILE": "standard", "QNOS_DISABLED_HOOKS": ""}
    proc = subprocess.run([sys.executable, str(hook)], input=_json.dumps({}),
                          capture_output=True, text=True, timeout=60, env=env)
    assert proc.returncode == 0


def test_manifest_sessionstart_khong_dung_sao():
    # Ca hồi quy: SessionStart match theo NGUỒN mở phiên (startup/resume/clear),
    # matcher "*" nằm trong settings mà không bao giờ nổ.
    from install.install import HOOK_MANIFEST
    ss = [h for h in HOOK_MANIFEST if h[1] == "SessionStart"]
    assert ss, "manifest phải có hook SessionStart (nap-instinct)"
    for h in ss:
        assert h[2] != "*" and "startup" in h[2]


def test_luot_dau_gom_ca_hang_truoc_lenh(tmp_path):
    # Ca hồi quy: hook SessionStart (tiêm instinct) đứng TRƯỚC câu lệnh đầu tiên
    # trong transcript — lượt đầu phải gom từ đầu file, bỏ là mất vết tiêm.
    import json as _json
    from llmops.collector import boc_phien
    rows = [
        {"type": "attachment", "timestamp": "2026-01-01T08:00:00Z",
         "attachment": {"type": "hook_success", "hookName": "SessionStart:startup",
                        "hookEvent": "SessionStart", "exitCode": 0, "command": "x/nap_instinct.py",
                        "stdout": "[qnos-harness] nap-instinct: 1 bài học\n- tra nguồn trước khi viết"}},
        {"type": "user", "timestamp": "2026-01-01T08:00:05Z",
         "message": {"role": "user", "content": "câu lệnh đầu tiên"}},
    ]
    tp = tmp_path / "phien.jsonl"
    tp.write_text("\n".join(_json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    recs = boc_phien(tp, lint_cache={})
    assert len(recs) == 1
    sem = recs[0]["o"]["sem"]
    assert any("instinct" in e["n"] for e in sem), "vết tiêm instinct phải nằm trong lượt đầu"


def test_kho_that_neu_co_thi_dong_nao_cung_du_truong():
    for i in vong_hoc.doc_kho():
        assert i["nguon"] in ("tay", "vet", "transcript") and i["trang_thai"] in ("song", "tat")
        assert 0 <= i["tin_cay"] <= 1 and i["noi_dung"] and i["id"]
