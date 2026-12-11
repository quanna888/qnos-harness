#!/usr/bin/env python3
"""
rank_my_groups.py — xếp hạng group Telegram theo số tin CHÍNH USER gửi (read-only).

Dùng cho hotlist của skill track-signals: "20 group tôi chat nhiều nhất" trong lookback,
KHÔNG phải group nhiều tin nhất. Kết quả để skill quét sâu (đọc kể cả tin đã đọc).

Chạy:
    /usr/bin/python3 rank_my_groups.py --days 30 --top 20 --output /tmp/tg_hotlist.json

⛔ READ-ONLY: chỉ iter_dialogs() + iter_messages(from_user='me'). Tái dùng ReadOnlyClient
của telegram-reader — không gửi/sửa/xóa gì.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude/skills/telegram-reader/scripts"))
from _read_only_client import ReadOnlyClient, get_credentials, get_session_path


async def main(args) -> int:
    api_id, api_hash, _ = get_credentials()
    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)

    client = ReadOnlyClient(str(get_session_path()), api_id, api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        print("Chưa đăng nhập — chạy setup của telegram-reader trước.", file=sys.stderr)
        return 1

    rows = []
    scanned = 0
    async for dialog in client.iter_dialogs(limit=None):
        # chỉ group/supergroup — bỏ chat 1-1 và broadcast channel
        if not dialog.is_group:
            continue
        # group không có tin nào trong lookback → khỏi đếm
        last = dialog.date
        if last is None or last.astimezone(timezone.utc) < cutoff:
            continue
        scanned += 1
        my_count = 0
        # đếm tin của chính mình trong lookback (trần per_group để không quét vô hạn)
        async for msg in client.iter_messages(dialog.entity, from_user="me", limit=args.per_group):
            if msg.date.astimezone(timezone.utc) < cutoff:
                break
            my_count += 1
        if my_count > 0:
            rows.append({"chat_id": dialog.id, "chat_name": dialog.name, "my_msgs": my_count})

    await client.disconnect()

    rows.sort(key=lambda r: r["my_msgs"], reverse=True)
    top = rows[: args.top]
    out = {
        "computed_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "lookback_days": args.days,
        "groups_scanned": scanned,
        "groups_i_chat_in": len(rows),
        "hotlist": top,
    }
    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"OK → {args.output}  (quét {scanned} group active, anh có chat trong {len(rows)}, lấy top {len(top)})")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Xếp hạng group theo số tin chính user gửi (read-only)")
    p.add_argument("--days", type=int, default=30, help="Lookback (default 30 ngày)")
    p.add_argument("--top", type=int, default=20, help="Lấy top N group (default 20)")
    p.add_argument("--per-group", type=int, default=200, help="Trần số tin của mình đếm mỗi group")
    p.add_argument("--output", help="File JSON output; thiếu thì in stdout")
    sys.exit(asyncio.get_event_loop().run_until_complete(main(p.parse_args())))
