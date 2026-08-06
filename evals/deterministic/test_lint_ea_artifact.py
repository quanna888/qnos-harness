"""Bộ đề máy cho lint_ea_artifact — chạy: python3 -m pytest evals/deterministic -q"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gates import lint_ea_artifact

# D mẫu: 2 hệ (PAY-02, FIN-01) + 2 bộ giải pháp (GP-PAY, GP-LND) + token mẫu GP-XXX
D_SAMPLE = """
## 2. Danh mục hệ thống
| PAY-02 | **Core Payment** | NTTT | GP-PAY | Build | 🟢 |
| FIN-01 | **Lending** | NTTC | GP-LND | Build | 🟨 |
## 3. Danh mục Bộ giải pháp (mã `GP-XXX`)
| GP-PAY | Thanh toán |
| GP-LND | Tín dụng |
"""


def _valid():
    return lint_ea_artifact.valid_from_d(D_SAMPLE)


def test_valid_from_d_tach_dung():
    codes, prefixes, gps = _valid()
    assert codes == {"PAY-02", "FIN-01"}
    assert prefixes == {"PAY", "FIN"}
    assert gps == {"GP-PAY", "GP-LND"}
    assert "GP-XXX" not in gps  # token mẫu, không phải mã thật


def test_bat_ma_he_sai():
    codes, prefixes, gps = _valid()
    f = lint_ea_artifact.check_text("Onboarding (PAY-07)", codes, prefixes, gps)
    assert len(f) == 1 and f[0]["loai"] == "mã hệ"


def test_ma_he_dung_khong_bao():
    codes, prefixes, gps = _valid()
    assert lint_ea_artifact.check_text("dùng PAY-02 và FIN-01 hợp lệ", codes, prefixes, gps) == []


def test_tien_to_la_bo_qua():
    codes, prefixes, gps = _valid()
    # tiền tố không phải hệ (ADR/ISO/R) → không bắt
    assert lint_ea_artifact.check_text("ADR-016 · ISO-42010 · R2-R7", codes, prefixes, gps) == []


def test_gp_sai_bi_bat():
    codes, prefixes, gps = _valid()
    f = lint_ea_artifact.check_text("gắn vào GP-FAKE", codes, prefixes, gps)
    assert len(f) == 1 and f[0]["loai"] == "mã bộ giải pháp"


def test_moi_ma_sai_bao_mot_lan():
    codes, prefixes, gps = _valid()
    f = lint_ea_artifact.check_text("PAY-07 rồi lại PAY-07 nữa", codes, prefixes, gps)
    assert len(f) == 1
