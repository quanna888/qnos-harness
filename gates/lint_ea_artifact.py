"""lint_ea_artifact — cổng kiểm riêng cho artifact EA: mã tham chiếu phải có thật trong artifact D.

Nguồn sự thật:
  - Mã hệ (PAY-02, FIN-01…) = cột 1 các bảng "Danh mục hệ thống" trong artifact D.
  - Mã Bộ giải pháp (GP-PAY, GP-LND…) = danh mục Bộ giải pháp trong artifact D.

Phép kiểm: bất kỳ file EA nào nhắc một mã có TIỀN TỐ hệ hợp lệ (PAY, FIN, CRS…) nhưng
mã đó KHÔNG có trong D → lỗi. Bắt đúng ca "Onboarding (PAY-07)" — PAY là hệ thật nhưng
PAY-07 chưa tồn tại. Tiền tố lạ (ADR-016, ISO-42010) bị bỏ qua, không phải mã hệ.

Hàm thuần `valid_from_d` + `check_text` để bộ đề kiểm được; phần CLI mỏng cho hook gọi.

Chạy: python3 gates/lint_ea_artifact.py <file.md>   (exit 1 nếu có lỗi)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# cho phép chạy trực tiếp `python3 gates/lint_ea_artifact.py` (hook gọi) — nạp repo root vào path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llmops.config import EA_D_PATH

# mã hệ ở đầu ô bảng đầu tiên của một dòng (cho phép **in đậm**)
_ROW_CODE_RE = re.compile(r"^\|\s*\*{0,2}([A-Z]{2,4}-\d{2,3})\b")
_CODE_RE = re.compile(r"\b[A-Z]{2,4}-\d{2,3}\b")
_GP_RE = re.compile(r"\bGP-[A-Z]{2,4}\b")


def valid_from_d(d_text: str) -> tuple[set[str], set[str], set[str]]:
    """Đọc artifact D → (mã hệ hợp lệ, tiền tố hệ hợp lệ, mã Bộ giải pháp hợp lệ)."""
    codes = set()
    for line in d_text.splitlines():
        m = _ROW_CODE_RE.match(line)
        if m:
            codes.add(m.group(1))
    prefixes = {c.split("-", 1)[0] for c in codes}
    gps = {g for g in _GP_RE.findall(d_text) if g != "GP-XXX"}
    return codes, prefixes, gps


def check_text(text: str, codes: set[str], prefixes: set[str], gps: set[str]) -> list[dict]:
    """Tìm mã tham chiếu sai trong text. Mỗi mã sai báo một lần."""
    findings: list[dict] = []
    seen: set[str] = set()
    for m in _CODE_RE.finditer(text):
        code = m.group(0)
        prefix = code.split("-", 1)[0]
        if prefix in prefixes and code not in codes and code not in seen:
            seen.add(code)
            findings.append({
                "loai": "mã hệ",
                "chi_tiet": f"«{code}» không có trong artifact D (tiền tố {prefix} là hệ thật — tra D trước khi gắn mã)",
            })
    for m in _GP_RE.finditer(text):
        gp = m.group(0)
        if gp != "GP-XXX" and gp not in gps and gp not in seen:
            seen.add(gp)
            findings.append({
                "loai": "mã bộ giải pháp",
                "chi_tiet": f"«{gp}» không có trong danh mục Bộ giải pháp của artifact D",
            })
    return findings


def lint_file(file_path: str, d_text: str | None = None) -> list[dict]:
    """Kiểm một file EA; đọc artifact D nếu chưa truyền vào."""
    if d_text is None:
        d_text = EA_D_PATH.read_text(encoding="utf-8")
    codes, prefixes, gps = valid_from_d(d_text)
    text = Path(file_path).read_text(encoding="utf-8")
    return check_text(text, codes, prefixes, gps)


def main() -> None:
    if len(sys.argv) < 2:
        print("dùng: python3 gates/lint_ea_artifact.py <file.md>")
        raise SystemExit(2)
    target = sys.argv[1]
    findings = lint_file(target)
    name = Path(target).name
    if not findings:
        print(f"✓ {name} — mã hệ / bộ giải pháp khớp artifact D")
        raise SystemExit(0)
    print(f"✗ {name} — {len(findings)} lỗi mã EA:")
    for f in findings:
        print(f"  [{f['loai']}] {f['chi_tiet']}")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
