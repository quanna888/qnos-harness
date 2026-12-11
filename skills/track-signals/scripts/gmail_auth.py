#!/usr/bin/env python3
"""Gmail OAuth bootstrap — CHẠY MỘT LẦN trên máy có trình duyệt.

Đọc credentials.json (OAuth client "Desktop app" tải từ Google Cloud Console),
mở trình duyệt cho user consent, rồi lưu token.json (chứa refresh_token).
Sau bước này gmail_fetch.py chạy headless mãi — tự làm mới access token.

Scope: chỉ ĐỌC (gmail.readonly). Không gửi/xoá/sửa được gì.

    $HOME/Projects/AI Brain/QN OS/.venv/bin/python gmail_auth.py
"""
import os
import warnings

warnings.filterwarnings("ignore")  # bỏ cảnh báo Python 3.9 EOL của google-auth

from google_auth_oauthlib.flow import InstalledAppFlow

HERE = os.path.expanduser("~/.config/qnos/track-signals")  # secret ngoài repo
CREDENTIALS = os.path.join(HERE, "credentials.json")
TOKEN = os.path.join(HERE, "token.json")
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def main():
    if not os.path.exists(CREDENTIALS):
        raise SystemExit(
            f"Thiếu {CREDENTIALS}\n"
            "→ Tải OAuth client 'Desktop app' từ Google Cloud Console, "
            "đổi tên thành credentials.json, đặt cạnh script này."
        )
    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS, SCOPES)
    # mở trình duyệt, chờ user consent; port=0 = tự chọn cổng trống
    creds = flow.run_local_server(port=0, prompt="consent")
    with open(TOKEN, "w") as f:
        f.write(creds.to_json())
    print(f"OK → đã lưu {TOKEN}")
    print("refresh_token:", "CÓ" if creds.refresh_token else "THIẾU (chạy lại với prompt=consent)")


if __name__ == "__main__":
    main()
