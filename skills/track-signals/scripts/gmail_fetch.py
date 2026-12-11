#!/usr/bin/env python3
"""Gmail connector cho Signal Brief — headless, đọc-only.

Đọc token.json (đã sinh bởi gmail_auth.py), tự làm mới access token, gọi Gmail API.
Không cần đăng nhập lại. KHÔNG dùng MCP.

HAI CHẾ ĐỘ:
  1) LIST (mặc định) — quét thread khớp query → JSON hình Signal (cho Stage 1 FETCH):
       gmail_fetch.py --newer-than 2d --max 150 --output /tmp/gmail.json
       gmail_fetch.py --query "newer_than:2d -in:chats" --output /tmp/gmail.json
  2) THREAD — kéo full 1 thread (cho Stage 4 ENRICH, thay get_thread):
       gmail_fetch.py --thread <thread_id>

Output LIST = list[] các object:
  {id:"email:<thread_id>", source:"email", timestamp, actor, title, excerpt, link, raw_ref}
"""
import argparse
import base64
import json
import os
import socket
import sys
import time
import warnings
from datetime import datetime, timezone

warnings.filterwarnings("ignore")  # bỏ cảnh báo Python 3.9 EOL của google-auth
socket.setdefaulttimeout(30)       # fail-fast từng call, không treo vô hạn

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


def _exec(req, tries=3):
    """Gọi API có retry + backoff — 1 cú timeout mạng KHÔNG làm chết cả mẻ."""
    for i in range(tries):
        try:
            return req.execute()
        except Exception as e:  # noqa: BLE001 — timeout/5xx/transient
            if i == tries - 1:
                raise
            time.sleep(2 ** i)  # 1s, 2s
    return None

HERE = os.path.expanduser("~/.config/qnos/track-signals")  # secret ngoài repo
TOKEN = os.path.join(HERE, "token.json")
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
LINK = "https://mail.google.com/mail/u/0/#all/{tid}"


def service():
    if not os.path.exists(TOKEN):
        raise SystemExit(f"Thiếu {TOKEN} — chạy gmail_auth.py một lần trước đã.")
    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(TOKEN, "w") as f:      # lưu lại access token vừa refresh
                f.write(creds.to_json())
        else:
            raise SystemExit("token.json hết hạn và không refresh được — chạy lại gmail_auth.py.")
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def header(msg, name, default=""):
    for h in msg.get("payload", {}).get("headers", []):
        if h.get("name", "").lower() == name.lower():
            return h.get("value", default)
    return default


def latest_msg(thread):
    msgs = thread.get("messages", [])
    if not msgs:
        return None
    return max(msgs, key=lambda m: int(m.get("internalDate", 0)))


def to_iso(internal_date_ms):
    return datetime.fromtimestamp(int(internal_date_ms) / 1000, tz=timezone.utc).isoformat()


def list_threads(svc, query, max_n):
    out, token, seen, skipped = [], None, 0, 0
    while seen < max_n:
        resp = _exec(svc.users().threads().list(
            userId="me", q=query, maxResults=min(100, max_n - seen), pageToken=token
        ))
        for t in resp.get("threads", []):
            seen += 1
            try:
                th = _exec(svc.users().threads().get(
                    userId="me", id=t["id"], format="metadata",
                    metadataHeaders=["Subject", "From", "Date"],
                ))
            except Exception as e:  # noqa: BLE001 — 1 thread lỗi thì bỏ qua, đừng chết cả mẻ
                skipped += 1
                print(f"[skip] thread {t['id']}: {e}", file=sys.stderr)
                continue
            m = latest_msg(th)
            if not m:
                continue
            out.append({
                "id": f"email:{t['id']}",
                "source": "email",
                "timestamp": to_iso(m.get("internalDate", 0)),
                "actor": header(m, "From"),
                "title": header(m, "Subject", "(no subject)"),
                "excerpt": (th.get("snippet") or t.get("snippet") or "").strip(),
                "link": LINK.format(tid=t["id"]),
                "raw_ref": t["id"],
            })
        token = resp.get("nextPageToken")
        if not token:
            break
    return {"threads": out, "estimate": resp.get("resultSizeEstimate", len(out)),
            "fetched": len(out), "skipped": skipped}


def _decode(data):
    if not data:
        return ""
    return base64.urlsafe_b64decode(data.encode()).decode("utf-8", errors="replace")


def _body(payload):
    if payload.get("mimeType", "").startswith("text/plain"):
        return _decode(payload.get("body", {}).get("data"))
    for p in payload.get("parts", []) or []:
        b = _body(p)
        if b:
            return b
    return ""


def get_thread(svc, tid):
    th = _exec(svc.users().threads().get(userId="me", id=tid, format="full"))
    msgs = []
    for m in th.get("messages", []):
        msgs.append({
            "from": header(m, "From"),
            "to": header(m, "To"),
            "date": header(m, "Date"),
            "subject": header(m, "Subject"),
            "body": _body(m.get("payload", {})).strip(),
        })
    return {"id": f"email:{tid}", "messages": msgs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", help="Gmail query đầy đủ (ưu tiên hơn --newer-than)")
    ap.add_argument("--newer-than", default="2d", help="vd 2d, 7d — dùng khi không có --query")
    ap.add_argument("--max", type=int, default=150)
    ap.add_argument("--thread", help="thread_id → kéo full thread (ENRICH mode)")
    ap.add_argument("--output", help="ghi ra file JSON; thiếu thì in stdout")
    args = ap.parse_args()

    svc = service()
    if args.thread:
        result = get_thread(svc, args.thread)
    else:
        q = args.query or f"newer_than:{args.newer_than}"
        result = list_threads(svc, q, args.max)

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w") as f:
            f.write(text)
        n = result.get("fetched", "?") if not args.thread else len(result["messages"])
        print(f"OK → {args.output} ({n} mục)", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
