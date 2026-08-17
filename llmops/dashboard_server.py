"""Phục vụ dashboard/ với header cấm cache — trình duyệt luôn lấy bản mới nhất.

Mỗi lần trình duyệt tải trang, máy gom vết rồi dựng lại HTML TRƯỚC khi trả về,
nên mở trang lúc nào cũng thấy vết tới lượt vừa xong. Đây là chỗ bịt lỗ hổng
"trong ngày trang đứng im": ca đêm dựng lúc 02:17 rồi thôi, việc làm từ sáng
không vào trang cho tới đêm sau.

Hai pha gọi model KHÔNG chạy ở đây (QNOS_RECAP=0 · QNOS_JUDGE=0): recap phiên và
giám khảo đọc lạnh tốn token và tốn giây, không được nằm trên đường tải trang.
Điểm giám khảo và recap đã có trong cache vẫn hiện; bản mới sinh trong ca đêm
hoặc khi gõ `make dashboard`.

Chạy: python3 -m llmops.dashboard_server [cổng]   (hoặc `make serve`)
"""
import os
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from llmops.config import DASHBOARD_DIR, REPO_ROOT

# Đường dẫn tính là "tải trang" — chỉ hai đường này mới dựng lại
PAGE_PATHS = ("/", "/index.html")
# Bấm tải lại dồn dập không được dựng chồng nhau
MIN_REBUILD_GAP_S = 3.0
BUILD_TIMEOUT_S = 300
BUILD_STEPS = (["llmops.turn_traces", "--days", "7"], ["llmops.dashboard"])

_build_lock = threading.Lock()
_last_build = 0.0


def is_page(path: str) -> bool:
    """Đường dẫn có phải trang chính không — bỏ query string trước khi so."""
    return path.split("?")[0] in PAGE_PATHS


def rebuild(now: float | None = None) -> str:
    """Gom vết rồi dựng lại HTML; trả về một dòng trạng thái cho log.

    Không bao giờ ném lỗi ra ngoài: bước dựng hỏng thì trang cũ vẫn được phục vụ,
    còn hơn trả về màn hình lỗi trắng.
    """
    global _last_build
    now = time.time() if now is None else now
    with _build_lock:
        if now - _last_build < MIN_REBUILD_GAP_S:
            return "bỏ qua — vừa dựng xong"
        env = {**os.environ, "QNOS_RECAP": "0", "QNOS_JUDGE": "0"}
        for mod_args in BUILD_STEPS:
            try:
                r = subprocess.run([sys.executable, "-m", *mod_args], cwd=REPO_ROOT,
                                   env=env, capture_output=True, text=True,
                                   timeout=BUILD_TIMEOUT_S)
            except (OSError, subprocess.TimeoutExpired) as e:
                return f"lỗi {mod_args[0]}: {type(e).__name__}"
            if r.returncode != 0:
                cuoi = (r.stderr or r.stdout or "").strip().splitlines()
                return f"lỗi {mod_args[0]}: {cuoi[-1][:120] if cuoi else 'không output'}"
        _last_build = time.time()
        return "đã dựng lại"


class NoCacheHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if is_page(self.path):
            print(f"  ↻ {rebuild()}", flush=True)
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def log_message(self, *a):  # im lặng
        pass


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9831
    handler = partial(NoCacheHandler, directory=str(DASHBOARD_DIR))
    print(f"→ http://localhost:{port} (no-cache · mỗi lần tải trang dựng lại vết)")
    ThreadingHTTPServer(("", port), handler).serve_forever()


if __name__ == "__main__":
    main()
