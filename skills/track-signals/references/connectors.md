# Connector từng nguồn và schema Signal chung

Đọc file này khi chạy các nút fetch-email, fetch-telegram, fetch-meeting và normalize-signals. Tham số (nguồn bật, trần, đường dẫn) lấy từ JSON của `scripts/compute_window.py`, không đọc lại `config.yaml`.

## Schema Signal chung (bắt buộc)

Mọi connector phải chuẩn hóa output về đúng object này. Các nút sau (carry-over, triage, enrich) không được biết nguồn nào; đó là điều khiến pipeline mở rộng được.

```yaml
id:        "<source>:<native_id>"     # vd "email:1899ab...", "jira:PG-1234", "telegram:<chat_id>:<message_id>"
                                      # PHẢI là native id máy sinh, deterministic; KHÔNG tự chế slug
                                      # (slug mỗi lần một kiểu thì dedup giữa các lần chạy vỡ)
source:    email | telegram | jira | meeting
timestamp: ISO8601                     # khi signal xảy ra
actor:     "<ai gửi / ai liên quan>"
title:     "<1 dòng>"
excerpt:   "<2-4 dòng nội dung gốc, không diễn giải>"
link:      "<URL hoặc path vault để mở nguồn>"
raw_ref:   "<thread_id / ticket_key / file_path để enrich kéo thêm>"
```

Ghi toàn bộ danh sách Signal đã chuẩn hóa vào `~/.config/qnos/track-signals/work/signals.json` (một mảng JSON) để nút carry-over đọc.

## Cửa sổ quét

Mọi nguồn dùng chung một mốc `since` do `compute_window.py` tính: `state.last_run`, chưa có state thì lấy `newer_than` trong config. Lần chạy trước đã lâu thì cửa sổ tự dài ra, không mất tín hiệu trong quãng nghỉ. Đừng để mỗi nguồn một cửa sổ khác nhau.

Một connector lỗi runtime: ghi nhận, tiếp tục các nguồn khác, báo ở cuối brief mục "Nguồn lỗi". Không để một nguồn chết làm hỏng cả brief. Nguồn `enabled: false` thì bỏ qua, không báo lỗi.

## Email (Gmail API qua script, đọc-only, headless, không dùng MCP)

Cần `token.json` đã sinh một lần bởi `scripts/gmail_auth.py` (xem `SETUP-gmail.md`); thiếu token thì ghi "Nguồn lỗi", tiếp tục.

```
"<email.runner>" "<email.fetch_script>" --newer-than <window_days>d --max <email.max> --output /tmp/gmail.json
```

Script tự lật trang (`nextPageToken`) tới khi hết hoặc chạm `--max`, xuất JSON `{threads:[Signal], estimate, fetched}`. Mỗi thread đã map sẵn về Signal: timestamp = tin mới nhất trong cửa sổ, actor = người gửi mới nhất, title = Subject, excerpt = snippet, link = URL thread, raw_ref = thread_id, id = `email:<thread_id>`.

`fetched` nhỏ hơn `estimate` thì ghi rõ ở "Đã quét": "phủ X/Y thread". Không pre-drop gì trong query (kể cả promotions, social, cảnh báo tự động, thư cá nhân): fetch hết, để nút triage phân tier.

Khi chạy headless qua `scripts/run.sh`, file `/tmp/gmail.json` đã được kéo sẵn trước khi gọi Claude; nút fetch-email chỉ đọc file đó.

## Meeting note

`ls` thư mục `meeting.path`, lấy file có mtime lớn hơn `since`. Mỗi file thành một Signal (excerpt = phần action items hoặc quyết định, raw_ref = đường dẫn file). Đọc thêm `03 Projects/Quản lý TTCN/Action Items — All.md` để bắt action quá hạn.

## Telegram (hai lớp, đều động, không hardcode tên group)

Phải chạy bằng `telegram.runner` (`/usr/bin/python3`, bản có telethon); brew python không có telethon.

1. Quét rộng, một lệnh, tin chưa đọc cộng tin nhắc tên anh trong toàn bộ chat:

```
cd <telegram.skill_dir> && <telegram.runner> scripts/fetch_default.py --days <window_days> --output ~/.config/qnos/track-signals/work/tg_default.json
```

Output `chats[]` đã sort theo mức nóng (mention trước, unread sau), bỏ broadcast channel. Chỉ đọc nội dung tối đa `telegram.max_groups` chat đầu.

2. Quét sâu hotlist, top `hotlist_size` group anh chat nhiều nhất (tiêu chí = mức tham gia của chính anh, không phải group nhiều tin nhất): đọc `state.hotlist.groups`. Với mỗi group (trừ `exclude_chats`):

```
cd <telegram.skill_dir> && <telegram.runner> scripts/fetch_messages.py --chat-id <chat_id> --since <window_days>d --output ~/.config/qnos/track-signals/work/tg_<chat_id>.json
```

Kéo tin kể cả đã đọc, để bắt quyết định, nghẽn, deadline anh đã lướt qua nhưng chưa xử lý. Group có ghi chú `limit` riêng trong state thì dùng `--limit` theo ghi chú.

Hotlist cũ (`telegram.hotlist_stale` = true) thì làm mới trước:

```
<telegram.runner> scripts/rank_my_groups.py --days <hotlist_lookback_days> --top <hotlist_size>
```

rồi ghi kết quả vào `state.hotlist` (giữ các group "thêm tay" có trường `note`).

Map tin đáng chú ý thành Signal: actor = `sender_name`, raw_ref = `<chat_id>:<message_id>`, id theo đúng luật native id. Mention là câu hỏi mà trong thread chưa thấy anh trả lời thì đánh dấu `needs_you`, kèm số ngày treo (ví dụ "hỏi 2 ngày liên tiếp, chưa ai nhận"). Loại chat trong `exclude_chats` ở cả hai lớp.

## Jira (tạm tắt)

Khi bật: gọi skill `jira` với `jql` trong config. Mỗi issue thay đổi thành một Signal.
