"""Release gate — cổng phát hành: thay đổi luật, skill, agent, hook của harness
chỉ được vật hóa vào vault khi TOÀN BỘ đề máy xanh và Giám đốc xác nhận.

Nghi thức bốn bước, dừng ở bất kỳ bước nào là vault nguyên vẹn:
  1. Chạy toàn bộ đề máy (evals/deterministic) — một ca đỏ là chặn.
  2. Hiện diff vật hóa: file nào trong vault sẽ đổi, hook nào sẽ cài.
  3. Giám đốc xác nhận tại terminal (y/N). Chạy không có terminal → mặc định từ chối;
     cờ --yes chỉ dùng khi Giám đốc ĐÃ duyệt ở kênh khác (ghi rõ trong sổ release).
  4. Vật hóa (đúng bộ install manifest) + ghi sổ traces/release-log.jsonl.

Khuôn chép từ release_gate của qnos (bộ đề chặn trước, sổ chạy ghi lại);
khác một bậc: thêm bước người duyệt — vì đích đến là vault đang vận hành thật.

Chạy: make release   ·   đã duyệt trước: make release YES=1
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from install import install as inst
from llmops.config import TRACES_DIR

REPO = Path(__file__).resolve().parents[1]
SO_RELEASE = TRACES_DIR / "release-log.jsonl"


def chay_bo_de() -> tuple[int, dict]:
    """Chạy bộ đề máy; trả (exit code, {passed, failed}) — đếm từ dòng tóm tắt -q."""
    print("=== bộ đề máy (evals/deterministic) ===")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", str(REPO / "evals" / "deterministic")],
        cwd=REPO, capture_output=True, text=True)
    print(proc.stdout, end="")
    counts = {k: (int(m.group(1)) if (m := re.search(rf"(\d+) {k}", proc.stdout)) else 0)
              for k in ("passed", "failed")}
    return proc.returncode, counts


def file_lac(src: Path, dst: Path) -> list[str]:
    """File nằm trong thư mục đích ở vault mà không có bản nguồn trong harness.
    Vật hóa chỉ copy theo manifest, không dọn, nên file lạc sống lâu mà không ai
    thấy (ca đã trả giá: bộ dựng deck nhiều slide nằm ngoài git một tuần).
    Không tính rác chạy máy (thư mục ẩn, log) và state runtime của skill."""
    if not dst.is_dir():
        return []
    def duoc_tinh(p: Path, goc: Path) -> bool:
        rel = p.relative_to(goc)
        return (p.is_file()
                and not any(seg.startswith(".") for seg in rel.parts)
                and not any(seg in inst.EXCLUDE_DIR_COPY for seg in rel.parts)
                and p.name not in inst.EXCLUDE_FILE_COPY
                and p.suffix != ".log")
    co_nguon = {str(p.relative_to(src)) for p in src.rglob("*") if duoc_tinh(p, src)}
    trong_vault = {str(p.relative_to(dst)) for p in dst.rglob("*") if duoc_tinh(p, dst)}
    return sorted(trong_vault - co_nguon)


def diff_vat_hoa() -> list[str]:
    """Mô tả cái sẽ đổi trong vault nếu vật hóa — so nội dung file nguồn với bản
    đang nằm trong vault; hook luôn cài lại theo manifest (idempotent)."""
    dong = []
    for src, dst in inst.FILES:
        if src.is_dir():
            n = sum(1 for p in src.rglob("*") if p.is_file()
                    and not any(seg in inst.EXCLUDE_DIR_COPY for seg in p.parts)
                    and p.name not in inst.EXCLUDE_FILE_COPY and p.suffix != ".log")
            status = "MỚI     " if not dst.exists() else "ĐỒNG BỘ "
            dong.append(f"{status} {dst}  (thư mục · {n} file)")
            for lac in file_lac(src, dst):
                dong.append(f"LẠC      {dst.name}/{lac}  (có trong vault, không có bản nguồn)")
            continue
        if not dst.exists():
            dong.append(f"MỚI      {dst}")
        elif src.read_bytes() != dst.read_bytes():
            dong.append(f"ĐỔI      {dst}")
        else:
            dong.append(f"giữ nguyên {dst.name}")
    dong.append(f"hook: cài lại {len(inst.HOOK_MANIFEST)} entry theo manifest "
                f"vào {len(inst.SETTINGS_TARGETS)} file settings")
    return dong


def xac_nhan(da_duyet_truoc: bool) -> bool:
    """Bước người duyệt. Không có terminal và không --yes → từ chối."""
    if da_duyet_truoc:
        print("→ xác nhận bằng cờ --yes (Giám đốc đã duyệt ở kênh khác)")
        return True
    if not sys.stdin.isatty():
        print("✗ không có terminal để hỏi xác nhận và không có --yes → TỪ CHỐI")
        return False
    tra_loi = input("Vật hóa bản mới vào vault? (y/N) ").strip().lower()
    return tra_loi == "y"


def vat_hoa() -> None:
    inst._install_hooks(remove=False)
    inst._materialize_files(remove=False)
    inst._write_state(remove=False)


def write_ledger(counts: dict, da_duyet_truoc: bool) -> None:
    TRACES_DIR.mkdir(exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO,
                          capture_output=True, text=True).stdout.strip()
    record = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "commit": head, "test_suite": counts,
              "confirmed": "--yes (duyệt trước)" if da_duyet_truoc else "terminal"}
    with open(SO_RELEASE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"✓ ghi sổ release → {SO_RELEASE}")


def main(argv: list[str] | None = None, bo_de=chay_bo_de, hoi=xac_nhan,
         vat=vat_hoa, so=write_ledger) -> int:
    """Trả exit code: 0 = đã vật hóa · 1 = bộ đề đỏ · 2 = người duyệt từ chối."""
    argv = sys.argv[1:] if argv is None else argv
    da_duyet_truoc = "--yes" in argv

    rc, counts = bo_de()
    if rc != 0 or counts.get("failed"):
        print(f"✗ RELEASE CHẶN — bộ đề đỏ ({counts.get('failed', '?')} ca fail). "
              "Vault nguyên vẹn.")
        return 1
    print(f"✓ bộ đề xanh: {counts.get('passed', 0)} ca\n")

    print("=== diff vật hóa ===")
    for dong in diff_vat_hoa():
        print("  " + dong)

    if not hoi(da_duyet_truoc):
        print("✗ TỪ CHỐI — không vật hóa gì. Vault nguyên vẹn.")
        return 2

    vat()
    so(counts, da_duyet_truoc)
    print("✓ RELEASE XONG — bản mới đã vào vault.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
