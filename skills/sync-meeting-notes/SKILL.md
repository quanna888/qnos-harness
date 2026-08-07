---
name: sync-meeting-notes
description: Trích nội dung từ link Fireflies (transcript + summary + action items) và điền vào Meeting Note template trong vault. Local-only, không cloud, không git.
type: integration
status: ready
inputs:
  - "link Fireflies user đưa"
nap_bat_buoc:
  - "QN OS/99 Templates/(C) Meeting Note.md (schema đích)"
---

# Fireflies Sync — Local-only

Lấy 1 link Fireflies bất kỳ → gọi GraphQL API → tạo file meeting note đã điền sẵn nội dung trong `00 Notes/Meeting note/`.

**Không** webhook. **Không** Cloudflare. **Không** push vault lên GitHub. Tất cả chạy local trên máy Mac.

## Kiến trúc

```
Link Fireflies
     │
     ▼
python3 scripts/pull.py <link>           ← chạy thủ công khi cần
     │
     ▼
Fireflies GraphQL API            ← cần API key, lưu trong ~/.fireflies/api-key
(transcript + summary + action_items)
     │
     ▼
Markdown đúng schema template
     │
     ▼
00 Notes/Meeting note/YYYY-MM-DD — <title>.md
```

## Yêu cầu

- [x] Python 3.9+ (macOS đã có sẵn)
- [ ] **Fireflies API key** — lấy tại `https://app.fireflies.ai/settings/developer`
- [ ] Tài khoản Fireflies có thể gọi API (Pro plan trở lên)

Không cần cài thêm package — script chỉ dùng stdlib.

## Setup (1 lần)

### 1. Lấy API key Fireflies

`https://app.fireflies.ai/settings/developer` → **Get API key** → copy.

### 2. Lưu API key local (KHÔNG đặt trong vault)

```bash
mkdir -p ~/.fireflies
chmod 700 ~/.fireflies
echo "PASTE_API_KEY_VAO_DAY" > ~/.fireflies/api-key
chmod 600 ~/.fireflies/api-key
```

> Ghi `~/.fireflies/api-key` ngoài vault, ngoài git, `chmod 600` chỉ owner đọc được.

### 3. Test kết nối

```bash
cd "$HOME/Projects/qnos-harness/skills/sync-meeting-notes"
python3 scripts/pull.py --list 5
```

Phải in ra 5 dòng cuộc họp gần nhất. Nếu lỗi:
- `❌ HTTP 401` → API key sai
- `❌ HTTP 403` → tài khoản không có quyền API (cần upgrade plan)
- `❌ Network` → check internet

## Cách dùng

### Pull 1 cuộc họp từ link

```bash
python3 scripts/pull.py https://app.fireflies.ai/view/01KR0ZBPNYTAT31B10ER69XNE6
```

Hoặc chỉ ID:
```bash
python3 scripts/pull.py 01KR0ZBPNYTAT31B10ER69XNE6
```

→ File mới xuất hiện tại `00 Notes/Meeting note/<date> — <title>.md`.

### Pull N cuộc họp mới nhất

```bash
python3 scripts/pull.py --recent 5
```

### Liệt kê (không tải)

```bash
python3 scripts/pull.py --list 10
```

In ra danh sách 10 cuộc họp gần đây + ID + title — pick cái nào cần thì pull.

### Ghi đè không hỏi

```bash
python3 scripts/pull.py <link> --force
```

## Worker auto-fill được gì

| Mục template | Nguồn từ Fireflies | Auto |
|---|---|---|
| Frontmatter `date`, `time`, `title` | `transcript.date`, `transcript.title` | ✅ |
| Frontmatter `attendees` | `transcript.participants` | ✅ |
| Frontmatter `fireflies_id`, `fireflies_url` | — | ✅ |
| Mục **1.1 Audio** (link, không embed) | `transcript.audio_url` | ✅ |
| Mục **1.2 Tóm tắt** | `summary.bullet_gist` → `outline` → `overview` | ✅ |
| Mục **2. Hành động** | `summary.action_items` | ✅ (cấu trúc bảng) |
| Mục **3. Phụ lục** keywords | `summary.keywords` | ✅ |

## Phải tự điền

| Mục | Lý do |
|---|---|
| Frontmatter `project:` | Fireflies không biết meeting thuộc dự án nào trong vault |
| **1.3 Quyết định đã chốt** | Fireflies không tách field này |
| **1.4 Parking lot** | — |
| Action items: cột **người chịu trách nhiệm** + **deadline** | Fireflies chỉ biết "ai nói câu đó", không biết "ai phải làm" |

## Trade-off

| | Local (file này) | Webhook (đã bỏ) |
|---|---|---|
| Realtime | ❌ phải chạy tay (hoặc cron) | ✅ tự động ngay khi transcribe xong |
| Privacy | ✅ vault không rời máy | ⚠️ phải push vault lên GitHub private |
| Phụ thuộc | Chỉ Python + API key | Cloudflare + GitHub + Obsidian Git plugin |
| Maintenance | Khi Fireflies đổi schema → sửa 1 file | Sửa worker + redeploy |
| Bảo mật | API key trong `~/.fireflies/`, chmod 600 | Secrets ở Cloudflare + PAT GitHub |

**Lý do chọn local:** vault có Chess Moves chiến lược + roadmap Q2 sản phẩm wallet → không nên rời máy.

## Auto-pull (optional, khi muốn upgrade)

Nếu muốn tự động pull mọi cuộc họp mới mỗi 30 phút mà không phải gõ tay, thêm launchd plist:

```xml
<!-- ~/Library/LaunchAgents/com.qnos.fireflies-pull.plist -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.qnos.fireflies-pull</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>__REPO__/skills/sync-meeting-notes/scripts/pull.py</string>
    <string>--recent</string>
    <string>3</string>
  </array>
  <key>StartInterval</key>
  <integer>1800</integer>
  <key>StandardOutPath</key>
  <string>/tmp/fireflies-pull.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/fireflies-pull.err</string>
</dict>
</plist>
```

Load:
```bash
launchctl load ~/Library/LaunchAgents/com.qnos.fireflies-pull.plist
```

→ mỗi 30 phút Mac tự pull 3 cuộc họp gần nhất. File mới xuất hiện trong vault. Trùng file cũ thì skip (script hỏi confirm — với `--force` thì ghi đè).

> ⚠️ Khi bật auto-pull: thêm `--force` vào ProgramArguments, hoặc script sẽ treo chờ input.

## File trong skill này

- `scripts/pull.py` — Python script chính, chỉ stdlib
- `SKILL.md` — file này

## Bảo trì

- Khi Fireflies đổi tên field GraphQL → check error message khi chạy → update query trong `scripts/pull.py` (function `fetch_transcript`)
- Khi đổi cấu trúc folder vault → sửa hằng `MEETING_FOLDER` đầu file `pull.py`
- Khi muốn thay đổi schema markdown → sửa function `build_note` (giữ trùng schema với template `99 Templates/(C) Meeting Note.md`)

## Test ngay với link cuộc họp đã có

```bash
cd "$HOME/Projects/qnos-harness/skills/sync-meeting-notes"
python3 scripts/pull.py https://app.fireflies.ai/view/01KR0ZBPNYTAT31B10ER69XNE6
```

→ Nếu API key hợp lệ + tài khoản có quyền → file `2026-XX-XX — Tăng Trưởng Sáng Kiến 2023.md` xuất hiện trong `00 Notes/Meeting note/`.
