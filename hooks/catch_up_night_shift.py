"""Hook SessionStart (startup) — lưới chạy bù của ca đêm (Resolution ticket
Cơ chế chạy nhịp tự động: launchd = xương sống giờ cố định, hook này = lưới bù).

Mở phiên Claude mà marker ca đêm không phải hôm nay → kích chạy bù ở tiến trình
NỀN rồi trả quyền ngay (hook phải nhanh, không chặn mở phiên). Chống trùng nằm
trong chính ca đêm: marker ghi trước việc nặng, cùng ngày chạy lại là thoát sớm.
Đây là bản MÁY-SINH cấu hình: sửa ở qnos-harness rồi `make install`, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooks import hook_switch
from llmops.night_shift import MARKER_FILE, STATUS_FILE, should_run
from llmops.config import REPO_ROOT, TRACES_DIR

HOOK_ID = "catch-up-night-shift"
LOG_FILE = TRACES_DIR / "night-shift.log"


def main() -> None:
    if not hook_switch.enabled(HOOK_ID):
        sys.exit(0)

    marker = None
    if MARKER_FILE.exists():
        try:
            marker = json.loads(MARKER_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            marker = None

    if not should_run(datetime.now(), marker):
        # Hôm nay đã chạy: chỉ in một dòng khi ca đêm để lại cờ đỏ hoặc mục chờ Giám đốc.
        try:
            line = json.loads(STATUS_FILE.read_text(encoding="utf-8")).get("line", "")
        except (json.JSONDecodeError, OSError):
            line = ""
        if line:
            print(f"[qnos-harness] {line}")
        sys.exit(0)

    TRACES_DIR.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        subprocess.Popen([sys.executable, "-m", "llmops.night_shift"],
                         cwd=REPO_ROOT, stdout=log, stderr=subprocess.STDOUT,
                         start_new_session=True)
    print(f"[qnos-harness] {HOOK_ID}: ca đêm chưa chạy hôm nay — đã kích chạy bù "
          f"ở tiến trình nền (log: traces/night-shift.log)")
    sys.exit(0)


if __name__ == "__main__":
    main()
