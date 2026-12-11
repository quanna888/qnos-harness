---
name: sync-action-items
description: Sync 2 chiều giữa state của track-signals (.state.json open_items) và block ⚡ trong "03 Projects/Quản lý TTCN/Action Items — All.md". Chiều xuống - render open_items thành checkbox Tasks; chiều lên - user tick ✅ thì đánh resolved trong state. Trigger khi user nói "sync action items", hoặc chạy như step 2 của workflow signal-daily (sau track-signals).
type: sync
status: ready
inputs:
  - "open_items trong .state.json của track-signals — đầu ra step 1 workflow signal-daily"
  - "03 Projects/Quản lý TTCN/Action Items — All.md (block đích hai chiều)"
---

# Action Items Sync

> Skill đơn nhiệm: **chỉ sync**, không quét nguồn, không sinh brief, không phân tier.
> Nguồn sự thật trạng thái = `.claude/skills/track-signals/.state.json` (`open_items`).
> Đích render = block giữa `<!-- SIGNAL-BRIEF:START -->` và `<!-- SIGNAL-BRIEF:END -->`
> trong `03 Projects/Quản lý TTCN/Action Items — All.md`. Ngoài block này KHÔNG đụng chữ nào.

## Bước 1 — CHIỀU LÊN (đọc tick của Giám đốc)

1. Đọc block ⚡ hiện tại. Mỗi dòng task mang id máy-đọc dạng Obsidian comment `%%<id>%%`
   (vd `%%email:19f45c4154c2f292%%`) — invisible ở chế độ đọc, đừng bỏ khi regenerate.
2. Dòng nào `- [x]` → tìm id đó trong `state.open_items` → đổi `status: open` → `resolved`
   (+ `last_seen` = hôm nay). Đây là kênh Giám đốc xác nhận "đã xử lý" mà không cần chat.
3. Dòng tick nhưng KHÔNG tìm thấy id trong state (block bị sửa tay / id lệch) → báo lại user,
   đừng đoán.

## Bước 2 — CHIỀU XUỐNG (regenerate block)

Từ `state.open_items` sau Bước 1, lấy **chỉ item `status: open`**, render lại toàn bộ block:

- Nhóm 2 mục: `### 🔴 Cần đích thân — có deadline / đang cháy` (tier `action_required`)
  và `### 🟡 Cần anh quyết hướng / duyệt` (tier `decision_needed`).
- Format mỗi dòng:
  `- [ ] {⏫ nếu 🔴 | 🔼 nếu 🟡} {title} {📅 YYYY-MM-DD nếu có deadline thật} · [[(C) {first_seen} — Signal Brief]] %%{id}%%`
  - Deadline: chỉ gắn 📅 khi item có mốc thật (từ title/brief) — đừng bịa due date cho đủ.
  - Wikilink brief theo `first_seen` (brief đầu tiên nêu item — nơi có ngữ cảnh đầy đủ nhất).
- Dòng header block: `> Sync lần cuối: **{YYYY-MM-DD}** (brief [[...]]) — {N} việc mở.`
  + dòng nhắc tick. Giữ 2 marker HTML comment nguyên vẹn.
- Item vừa `resolved` ở Bước 1: biến mất khỏi block (state giữ 1 chu kỳ rồi xoá — luật của track-signals).

## Bước 3 — Báo lại

1 dòng: bao nhiêu việc đóng do tick · bao nhiêu việc mở còn lại (🔴/🟡) · việc nào có deadline
hôm nay/ngày mai. Nếu không có gì đổi: "Không có tick mới, block đã khớp state."

## Ranh giới (giữ skill đơn nhiệm)

- KHÔNG thêm/bớt item vào `open_items` — đó là việc của track-signals (Stage 2/6).
- KHÔNG sửa các section Tasks/Dataview của meeting note trong cùng file.
- KHÔNG sinh nội dung brief. Cần brief mới → chạy skill `track-signals` (hoặc workflow `signal-daily`).
