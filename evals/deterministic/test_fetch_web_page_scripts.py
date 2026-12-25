"""Bộ đề cho skill fetch-web-page: link vào, file Markdown ra.

Trang thử chạy trên máy chủ cục bộ dựng ngay trong bộ đề, không gọi ra mạng.
Hai ca cần Chrome được bỏ qua khi máy không có node, defuddle, playwright hoặc Chrome.
"""

import json
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "fetch-web-page" / "scripts" / "fetch_page.js"
CAU = "Thư viện mở cửa từ tám giờ sáng và cho mượn sách trong hai tuần. "
BAI = f"<h1>Nội quy thư viện</h1><p>{CAU * 8}</p><p>Xem <a href='/lich'>lịch mở cửa</a>.</p>"

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="máy không có node")


def _node(code: str):
    r = subprocess.run(["node", "-e", f"const m=require({json.dumps(str(SCRIPT))});{code}"],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _html(than: str, title: str = "Nội quy") -> str:
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head>"
            f"<body><article>{than}</article></body></html>")


TRANG = {
    "/tinh": (200, "text/html; charset=utf-8", _html(BAI)),
    "/js": (200, "text/html; charset=utf-8",
            "<!doctype html><html><head><meta charset='utf-8'><title>Nội quy</title></head><body>"
            "<div id='a'></div><script>setTimeout(()=>{document.getElementById('a').innerHTML="
            + json.dumps(f"<article>{BAI}</article>") + "},300)</script></body></html>"),
    "/cam": (403, "text/html; charset=utf-8", _html("<p>Access Denied</p>", "Access Denied")),
    "/rong.txt": (200, "text/plain", ""),
    "/treo": (200, "text/html; charset=utf-8", _html("<script>setTimeout(()=>{for(;;){}},200)</script>")),
    "/pdf": (200, "application/pdf", "%PDF-1.4"),
    "/ghi-chu.md": (200, "text/markdown; charset=utf-8", "# Ghi chú\n\n" + CAU),
}


@pytest.fixture(scope="module")
def may_chu():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            ma, loai, than = TRANG.get(self.path, (404, "text/html", "khong co"))
            if self.path == "/cam" and "Chrome" in self.headers.get("User-Agent", ""):
                ma, loai, than = TRANG["/tinh"]   # chỉ cấm máy đọc, mở cho trình duyệt
            b = than.encode("utf-8")
            self.send_response(ma)
            self.send_header("Content-Type", loai)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *_):
            pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()


def _chay(url: str, out: Path, *co: str):
    r = subprocess.run(["node", str(SCRIPT), url, "-o", str(out), *co],
                       capture_output=True, text=True, timeout=90)
    kq = json.loads(r.stdout) if r.stdout.strip() else {}
    if kq.get("status") == "missing_tool":
        pytest.skip(kq["reason"])
    return r.returncode, kq


# --- Phép phán đoán thuần, không cần mạng ---

def test_nhan_ra_trang_chan_dang_nhap_va_doi_xac_minh():
    ca = [
        ({"httpStatus": 403, "title": "", "text": ""}, "forbidden"),
        ({"httpStatus": 401, "title": "", "text": ""}, "login"),
        ({"httpStatus": 429, "title": "", "text": ""}, "rate_limited"),
        ({"httpStatus": 200, "title": "Just a moment...", "text": "Checking your browser"}, "challenge"),
        ({"httpStatus": 503, "title": "Just a moment...", "text": ""}, "challenge"),
        ({"httpStatus": 200, "title": "Sign in", "text": "Email Password", "hasPassword": True}, "login"),
        ({"httpStatus": 200, "title": "x", "text": "x", "url": "https://a.vn/bai",
          "finalUrl": "https://a.vn/login?next=/bai"}, "login"),
        ({"httpStatus": 200, "title": "Truy cập bị từ chối", "text": "Mã lỗi 15"}, "forbidden"),
        ({"httpStatus": 200, "title": "Nội quy", "text": CAU * 8}, None),
        # Trang ngắn thật có dòng chân trang nhắc reCAPTCHA, và bài viết nằm ở địa chỉ có chữ sso.
        ({"httpStatus": 200, "title": "Liên hệ", "text": CAU * 8 + "This site is protected by reCAPTCHA."}, None),
        ({"httpStatus": 200, "title": "SSO overview", "text": CAU * 20, "url": "https://a.vn/auth",
          "finalUrl": "https://a.vn/docs/sso/overview"}, None),
    ]
    kq = _node(f"console.log(JSON.stringify({json.dumps([c for c, _ in ca])}.map(m.detectBlock)))")
    assert kq == [k for _, k in ca]


def test_bai_viet_dai_noi_ve_captcha_khong_bi_coi_la_trang_chan():
    trang = {"httpStatus": 200, "title": "How CAPTCHA works", "text": "captcha verify you are human " * 100,
             "hasPassword": True}
    assert _node(f"console.log(JSON.stringify(m.detectBlock({json.dumps(trang)})))") is None


def test_dem_tu_ca_tieng_viet_va_chu_khong_co_dau_cach():
    assert _node("console.log(JSON.stringify([m.countWords('Thư viện mở cửa'),m.countWords('図書館'),m.countWords(' ')]))") \
        == [4, 3, 0]


def test_dau_trang_giu_gia_tri_co_ky_tu_dac_biet():
    ra = _node("console.log(JSON.stringify(m.frontmatter({title:'A: \"B\"\\nsource: x',author:''})))")
    assert ra.splitlines()[1] == r'title: "A: \"B\"\nsource: x"' and "author" not in ra


def test_canh_bao_khi_file_thieu_nhieu_chu_so_voi_trang():
    ra = _node("console.log(JSON.stringify([[215,484],[100,900],[20,25]].map(([w,v])=>m.warningsFor({words:w},v).length)))")
    assert ra == [0, 1, 1]


# --- Chạy thật trên máy chủ cục bộ ---

def test_link_khong_phai_http_bi_tu_choi(tmp_path):
    for url in ("file:///etc/hosts", "javascript:alert(1)", "khong-phai-link"):
        ma, kq = _chay(url, tmp_path / "a.md")
        assert ma == 2 and kq["status"] == "bad_input"


def test_trang_tinh_ra_markdown_kem_dia_chi_goc(may_chu, tmp_path):
    out = tmp_path / "a.md"
    ma, kq = _chay(may_chu + "/tinh", out)
    assert (ma, kq["status"], kq["method"]) == (0, "ok", "plain")
    md = out.read_text(encoding="utf-8")
    assert f'source: "{may_chu}/tinh"' in md and "fetched:" in md and "cho mượn sách" in md
    assert f"({may_chu}/lich)" in md, "đường link trong bài phải thành địa chỉ đầy đủ"


def test_khong_ghi_de_file_da_co(may_chu, tmp_path):
    out = tmp_path / "a.md"
    out.write_text("bản cũ", encoding="utf-8")
    ma, kq = _chay(may_chu + "/tinh", out)
    assert ma == 2 and kq["status"] == "bad_input" and out.read_text(encoding="utf-8") == "bản cũ"


def test_link_tai_file_thi_dung_va_noi_ro(may_chu, tmp_path):
    ma, kq = _chay(may_chu + "/pdf", tmp_path / "a.md")
    assert ma == 4 and kq["status"] == "not_a_page" and "application/pdf" in kq["reason"]
    assert not (tmp_path / "a.md").exists()


def test_link_markdown_san_thi_luu_nguyen_van(may_chu, tmp_path):
    ma, _ = _chay(may_chu + "/ghi-chu.md", tmp_path / "a.md")
    assert ma == 0 and "# Ghi chú" in (tmp_path / "a.md").read_text(encoding="utf-8")


def test_trang_dung_bang_javascript_tu_chuyen_sang_chrome(may_chu, tmp_path):
    ma, kq = _chay(may_chu + "/js", tmp_path / "a.md")
    assert (ma, kq.get("method")) == (0, "chrome"), kq
    assert "cho mượn sách" in (tmp_path / "a.md").read_text(encoding="utf-8")


def test_file_chu_rong_khong_duoc_coi_la_lay_xong(may_chu, tmp_path):
    ma, kq = _chay(may_chu + "/rong.txt", tmp_path / "a.md")
    assert ma == 4 and kq["status"] == "empty" and not (tmp_path / "a.md").exists()


def test_trang_treo_thi_dung_dung_han(may_chu, tmp_path, monkeypatch):
    monkeypatch.setenv("FETCH_PAGE_DEADLINE_MS", "2500")
    ma, kq = _chay(may_chu + "/treo", tmp_path / "a.md", "--render")
    assert ma == 4 and kq["status"] == "timeout"


def test_trang_cam_may_doc_thi_dung_khong_thu_lai_bang_chrome(may_chu, tmp_path):
    ma, kq = _chay(may_chu + "/cam", tmp_path / "a.md")
    assert (ma, kq["status"], kq["block"]) == (3, "blocked", "forbidden")
    assert not (tmp_path / "a.md").exists()
