"""Phục vụ dashboard/ với header cấm cache — trình duyệt luôn lấy bản mới nhất."""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from llmops.config import DASHBOARD_DIR


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def log_message(self, *a):  # im lặng
        pass


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9831
    handler = partial(NoCacheHandler, directory=str(DASHBOARD_DIR))
    print(f"→ http://localhost:{port} (no-cache)")
    ThreadingHTTPServer(("", port), handler).serve_forever()


if __name__ == "__main__":
    main()
