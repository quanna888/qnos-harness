#!/usr/bin/env python3
"""
Fireflies → Meeting Note (local-only, on-demand)

Usage:
  python3 pull.py https://app.fireflies.ai/view/01KR0ZBPNYTAT31B10ER69XNE6
  python3 pull.py 01KR0ZBPNYTAT31B10ER69XNE6
  python3 pull.py --recent 5    # 5 cuộc họp mới nhất
  python3 pull.py --list 10     # liệt kê 10 cuộc họp gần đây (không tải)

Yêu cầu:
  - API key Fireflies trong ~/.fireflies/api-key  (hoặc env FIREFLIES_API_KEY)
  - Python 3.9+ (chỉ dùng stdlib, không cần pip install)
"""

from __future__ import annotations
import os
import sys
import json
import re
import argparse
import subprocess
from datetime import datetime, timezone
from pathlib import Path

# ─── Config ────────────────────────────────────────────────────────
VAULT_ROOT = Path.home() / "Projects" / "AI Brain" / "QN OS"
MEETING_FOLDER = VAULT_ROOT / "00 Notes" / "Meeting note"
API_URL = "https://api.fireflies.ai/graphql"
API_KEY_FILE = Path.home() / ".fireflies" / "api-key"


# ─── API key ───────────────────────────────────────────────────────
def load_api_key() -> str:
    if "FIREFLIES_API_KEY" in os.environ:
        return os.environ["FIREFLIES_API_KEY"].strip()
    if API_KEY_FILE.exists():
        return API_KEY_FILE.read_text().strip()
    sys.exit(
        f"❌ Cần API key Fireflies.\n"
        f"   Tạo file: {API_KEY_FILE}\n"
        f"   Hoặc set env: export FIREFLIES_API_KEY=...\n"
        f"   Lấy key tại: https://app.fireflies.ai/settings/developer"
    )


# ─── GraphQL (qua curl để tránh SSL bug của Apple Python) ─────────
def _resolve_api_host() -> str | None:
    """Resolve api.fireflies.ai IPv4 via nslookup khi getaddrinfo của curl fail.
    Trả về IP hoặc None nếu không resolve được."""
    try:
        out = subprocess.run(
            ["nslookup", "api.fireflies.ai"],
            capture_output=True, text=True, timeout=10,
        ).stdout
        # Parse: lines after "Name:	api.fireflies.ai" → "Address: x.x.x.x"
        m = re.search(r"Name:\s+api\.fireflies\.ai\s+Address:\s+(\d+\.\d+\.\d+\.\d+)", out)
        return m.group(1) if m else None
    except Exception:
        return None


def graphql(api_key: str, query: str, variables: dict | None = None) -> dict:
    body = json.dumps({"query": query, "variables": variables or {}})
    base_args = [
        "curl", "-sS", "-X", "POST", API_URL,
        "-H", f"Authorization: Bearer {api_key}",
        "-H", "Content-Type: application/json",
        "-d", body,
        "--max-time", "30",
    ]
    try:
        result = subprocess.run(base_args, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as e:
        # Curl exit 6 = "Could not resolve host" — thử fallback với --resolve
        if "Could not resolve host" in (e.stderr or ""):
            ip = _resolve_api_host()
            if ip:
                fallback_args = base_args + ["--resolve", f"api.fireflies.ai:443:{ip}"]
                try:
                    result = subprocess.run(fallback_args, capture_output=True, text=True, check=True)
                except subprocess.CalledProcessError as e2:
                    sys.exit(f"❌ curl failed (sau fallback --resolve): {e2.stderr}")
            else:
                sys.exit(f"❌ curl failed (không resolve được api.fireflies.ai): {e.stderr}")
        else:
            sys.exit(f"❌ curl failed: {e.stderr}")
    except FileNotFoundError:
        sys.exit("❌ Cần `curl` trong PATH (macOS đã có sẵn).")

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        sys.exit(f"❌ Response không phải JSON:\n{result.stdout[:500]}")

    if "errors" in data:
        sys.exit(f"❌ GraphQL errors: {json.dumps(data['errors'], indent=2)}")
    return data["data"]


def fetch_transcript(api_key: str, meeting_id: str) -> dict | None:
    query = """
    query GetTranscript($id: String!) {
      transcript(id: $id) {
        id title date duration
        organizer_email host_email
        participants
        audio_url transcript_url
        summary {
          overview bullet_gist outline
          action_items keywords
        }
      }
    }
    """
    return graphql(api_key, query, {"id": meeting_id}).get("transcript")


def fetch_recent(api_key: str, limit: int = 10) -> list[dict]:
    query = """
    query Recent($limit: Int!) {
      transcripts(limit: $limit) {
        id title date duration
      }
    }
    """
    return graphql(api_key, query, {"limit": limit}).get("transcripts") or []


# ─── Helpers ───────────────────────────────────────────────────────
def extract_meeting_id(arg: str) -> str:
    # Fireflies URLs có 2 dạng:
    #   https://app.fireflies.ai/view/01KR0ZBPNYTAT31B10ER69XNE6
    #   https://app.fireflies.ai/view/<slug-with-dashes>::01KRAY5F08SXX81K6PK1KFWDNE
    # Prefer phần sau "::" nếu có; nếu không, lấy đoạn alphanumeric (≥10 ký tự) sau "view/".
    m = re.search(r"::([A-Z0-9]{10,})", arg, re.IGNORECASE)
    if m:
        return m.group(1)
    m = re.search(r"view/([A-Z0-9]{10,})", arg, re.IGNORECASE)
    if m:
        return m.group(1)
    return arg.strip()


def safe_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "-", name).strip()


def fmt_bullets(s: str | None) -> str:
    if not s:
        return ""
    lines = [l.strip() for l in s.splitlines() if l.strip()]
    return "\n".join(l if l.startswith("-") else f"- {l}" for l in lines)


def fmt_action_items(raw: str | None) -> str:
    """
    Fireflies trả action_items dạng:
      **Tên nhóm/role:**
        - Hành động cụ thể (HH:MM)
    Output format: checkbox + Dataview inline field + Tasks plugin date.
      - [ ] <hành động> [owner:: <tên nhóm>] 📅 YYYY-MM-DD
    """
    if not raw:
        return "- [ ]  [owner:: ] 📅 YYYY-MM-DD"

    items = []
    current_owner = ""
    lines = [l.rstrip() for l in raw.splitlines() if l.strip()]

    for line in lines:
        stripped = line.strip()
        # Header: **Tên nhóm:** hoặc **Tên nhóm**
        m = re.match(r"^\*\*(.+?)\*\*\s*:?\s*$", stripped)
        if m:
            current_owner = m.group(1).rstrip(":").strip()
            continue
        # Action item: - ... hoặc * ...
        action = re.sub(r"^[-*]\s*", "", stripped)
        # Tránh phá inline field syntax — escape dấu ]
        action_clean = action.replace("[", "(").replace("]", ")")
        owner_clean = current_owner.replace("[", "(").replace("]", ")")
        items.append(f"- [ ] {action_clean} [owner:: {owner_clean}] 📅 YYYY-MM-DD")

    if not items:
        return "- [ ]  [owner:: ] 📅 YYYY-MM-DD"
    return "\n".join(items)


def parse_ts(raw) -> datetime:
    """Fireflies date có thể là epoch ms (int/str) hoặc ISO string."""
    if isinstance(raw, (int, float)):
        return datetime.fromtimestamp(raw / 1000, tz=timezone.utc).astimezone()
    if isinstance(raw, str):
        if raw.isdigit():
            return datetime.fromtimestamp(int(raw) / 1000, tz=timezone.utc).astimezone()
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone()
        except ValueError:
            pass
    return datetime.now().astimezone()


# ─── Markdown builder (khớp template (C) Meeting Note.md) ─────────
def build_note(t: dict) -> tuple[Path, str]:
    dt = parse_ts(t.get("date"))
    date_iso = dt.strftime("%Y-%m-%d")
    time_str = dt.strftime("%H:%M")
    title = t.get("title") or "Untitled meeting"
    safe = safe_filename(title)

    participants = t.get("participants") or []
    attendees_block = "\n".join(f"  - {p}" for p in participants) or "  - "

    summary = t.get("summary") or {}
    body = (
        summary.get("bullet_gist")
        or summary.get("outline")
        or summary.get("overview")
        or "_Không có summary từ Fireflies — soát thủ công từ transcript_"
    )
    actions = fmt_action_items(summary.get("action_items"))

    organizer = t.get("organizer_email") or t.get("host_email") or "—"
    duration_min = round((t.get("duration") or 0) / 60)
    audio = t.get("audio_url") or f"https://app.fireflies.ai/view/{t['id']}"

    md = f"""---
type: meeting-note
date: {date_iso}
time: "{time_str}"
title: "{title}"
attendees:
{attendees_block}
project:
tags: [meeting, fireflies]
fireflies_id: {t["id"]}
fireflies_url: https://app.fireflies.ai/view/{t["id"]}
source: fireflies-pull
imported_at: {datetime.now().isoformat(timespec="seconds")}
---

# {title}

> **Ngày:** {date_iso} · **Giờ:** {time_str}
> **Chủ trì:** {organizer}
> **Tham dự:** {", ".join(participants) or "—"}
> **Thời lượng:** {duration_min} phút

---

## 1. Nội dung

### 1.1. Audio record

[🎧 Mở audio gốc trên Fireflies]({audio})

> Embed offline: tải audio về `attachments/`, đổi link thành `![[meeting-audio-{date_iso}.m4a]]`.

### 1.2. Tóm tắt nội dung

{fmt_bullets(body)}

---

## 2. Hành động

> Format chuẩn để Tasks + Dataview gom vào [[00 Notes/Action Items — All]].
> Sửa tay: thêm deadline cụ thể (📅 YYYY-MM-DD), thêm `#project/<tên>` nếu cần filter theo dự án.

{actions}

---

## 3. Phụ lục

- **Fireflies view:** https://app.fireflies.ai/view/{t["id"]}
- **Transcript URL:** {t.get("transcript_url") or "—"}
- **Keywords:** {", ".join(summary.get("keywords") or []) or "—"}
"""

    path = MEETING_FOLDER / f"{date_iso} — {safe}.md"
    return path, md


# ─── Actions ───────────────────────────────────────────────────────
def cmd_pull_one(api_key: str, arg: str, force: bool = False) -> None:
    meeting_id = extract_meeting_id(arg)
    print(f"→ Fetching transcript {meeting_id} ...")
    t = fetch_transcript(api_key, meeting_id)
    if not t:
        sys.exit("❌ Không tìm thấy transcript. Check meeting ID + API key.")

    path, md = build_note(t)
    MEETING_FOLDER.mkdir(parents=True, exist_ok=True)

    if path.exists() and not force:
        ans = input(f"⚠️  File đã tồn tại: {path.name}\n   Ghi đè? [y/N]: ").strip().lower()
        if ans != "y":
            sys.exit("Huỷ.")

    path.write_text(md, encoding="utf-8")
    print(f"✅ Saved: {path.relative_to(VAULT_ROOT)}")


def cmd_recent(api_key: str, limit: int) -> None:
    print(f"→ Pulling {limit} cuộc họp gần nhất ...")
    items = fetch_recent(api_key, limit)
    for it in items:
        cmd_pull_one(api_key, it["id"], force=False)


def cmd_list(api_key: str, limit: int) -> None:
    items = fetch_recent(api_key, limit)
    for it in items:
        dt = parse_ts(it.get("date"))
        print(f"{dt:%Y-%m-%d %H:%M}  {it['id']}  {it.get('title', '')}")


# ─── Main ──────────────────────────────────────────────────────────
def main() -> None:
    p = argparse.ArgumentParser(description="Fireflies → Obsidian meeting note (local).")
    p.add_argument("target", nargs="?", help="URL Fireflies hoặc meeting ID")
    p.add_argument("--recent", type=int, metavar="N", help="Pull N cuộc họp gần nhất")
    p.add_argument("--list", type=int, metavar="N", help="Liệt kê N cuộc họp (không tải)")
    p.add_argument("--force", action="store_true", help="Ghi đè không hỏi")
    args = p.parse_args()

    api_key = load_api_key()

    if args.list:
        cmd_list(api_key, args.list)
    elif args.recent:
        cmd_recent(api_key, args.recent)
    elif args.target:
        cmd_pull_one(api_key, args.target, force=args.force)
    else:
        p.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
