---
name: track-signals
description: Port pipeline Horizon (Fetch → Dedup → Score → Enrich → Summarize → Output) cho Giám đốc TTCN. Quét Email/Telegram/Jira/Meeting note → chỉ nổi cái cần Giám đốc → ghi brief markdown vào vault. Skill này CHỈ sinh brief + cập nhật state; sync Action Items là skill sync-action-items. Thường chạy như step 1 của workflow signal-daily (trigger "signal brief", "quét signal", "brief hôm nay" — xem run-workflow), hoặc theo lịch.
type: pipeline
status: ready
inputs:
  - "nguồn sống: Email · Telegram · Jira · meeting note trong vault"
  - ".state.json của skill (dedup + open_items kỳ trước)"
nap_bat_buoc:
  - "scripts + cấu hình nguồn trong skill (pipeline Fetch → Dedup → Score → Enrich → Summarize → Output)"
---

# Signal Brief

> Cá nhân hoá radar tín hiệu cho **Giám đốc TTCN**. Không phải news aggregator —
> mục tiêu là: trong đống email/chat/jira/meeting, chỉ surface cái **cần anh quyết / hành động**,
> mỗi dòng link ngược về nguồn. Drop mọi thứ còn lại.

Đọc `config.yaml` cùng folder trước khi chạy. Mọi tham số (nguồn nào bật, ngưỡng, model,
đường ra) nằm trong đó — SKILL.md chỉ là logic pipeline, không hardcode.

---

## Schema Signal chung (CRITICAL)

Mọi connector phải chuẩn hoá output về đúng object này. Dedup/Score/Enrich
**không được biết** nguồn nào — đó là điều khiến pipeline mở rộng được.

```yaml
id:        "<source>:<native_id>"     # vd "email:1899ab...", "jira:PG-1234", "telegram:<chat_id>:<message_id>"
                                      # PHẢI là native id máy sinh, deterministic — KHÔNG tự chế slug
                                      # (slug mỗi lần một kiểu → cross-run dedup ở Stage 2 vỡ)
source:    email | telegram | jira | meeting
timestamp: ISO8601                     # khi signal xảy ra
actor:     "<ai gửi / ai liên quan>"
title:     "<1 dòng>"
excerpt:   "<2-4 dòng nội dung gốc, không diễn giải>"
link:      "<URL hoặc path vault để mở nguồn>"
raw_ref:   "<thread_id / ticket_key / file_path để enrich kéo thêm>"
```

---

## Stage 1 — FETCH

Với mỗi source `enabled: true` trong config, gọi connector, map về schema Signal.
Bỏ qua source `enabled: false` (đừng báo lỗi — đó là cấu hình cố ý).

**Cửa sổ quét (MỌI nguồn dùng CHUNG một mốc):** `since = state.last_run`;
chưa có state → dùng `since` trong config. Nếu lần chạy trước đã lâu (> since config),
lấy `last_run` — để không mất tín hiệu trong quãng nghỉ. Email đổi `newer_than:` theo đúng mốc này.
Đừng để mỗi nguồn một cửa sổ khác nhau (nguồn quét 2 ngày, nguồn quét cả tháng → brief lệch).

- **email** — Gmail API qua script Python (đọc-only, headless; KHÔNG dùng MCP). Cần `token.json`
  đã sinh 1 lần bởi `gmail_auth.py` (xem `SETUP-gmail.md`); thiếu token → ghi "Nguồn lỗi", tiếp tục.
  Chạy (đường dẫn từ config `email.runner` + `email.fetch_script`):
  `"<runner>" "~/Projects/qnos-harness/skills/track-signals/scripts/gmail_fetch.py" --newer-than <số ngày cửa sổ, làm tròn lên>d --max <max_per_day × số ngày, không quá max_cap> --output /tmp/gmail.json`
  Script tự **lật trang** (`nextPageToken`) tới khi hết hoặc chạm `--max`, xuất JSON `{threads:[Signal], estimate, fetched}`.
  Mỗi thread đã map sẵn về Signal: **timestamp = tin MỚI NHẤT trong cửa sổ**, actor = người gửi mới nhất,
  title = Subject, excerpt = snippet, link = URL thread, raw_ref = thread_id, id = `email:<thread_id>`.
  **`fetched` < `estimate` → ghi rõ ở "Đã quét": "phủ X/Y thread"** — đừng đọc như đã phủ hết.
  KHÔNG pre-drop gì trong query (kể cả promotions/social, cảnh báo tự động, thư cá nhân) —
  fetch hết, để Stage 3 phân tier: alert nghiêm trọng có thể là 🔴, newsletter/thư cá nhân
  xuống Tham khảo hoặc skip.
- **meeting**: `ls` folder `sources.meeting.path`, lấy file có mtime > `state.last_run`.
  Mỗi file → 1 Signal (excerpt = phần action items / quyết định, raw_ref = file path).
  Đọc thêm `03 Projects/Quản lý TTCN/Action Items — All.md` để bắt action quá hạn.
- **telegram** — hai lớp, đều động (không hardcode tên group):
  1. *Quét rộng — unread + mentions toàn bộ chat* (1 call):
     `cd ~/.claude/skills/telegram-reader && /usr/bin/python3 scripts/fetch_default.py --days <số ngày cửa sổ, làm tròn lên> --output /tmp/tg_default.json`
     → tự duyệt TOÀN BỘ dialog: tin **chưa đọc** trong cửa sổ + tin **mention anh** (kể cả đã đọc),
     bỏ broadcast channel. Output `chats[]` đã sort theo mức nóng — chỉ đọc nội dung tối đa
     `max_groups` chat đầu.
  2. *Quét sâu HOTLIST — top `hotlist.size` group ANH CHAT NHIỀU NHẤT* (tiêu chí = mức tham gia
     của chính anh, KHÔNG phải group nhiều tin nhất): đọc `state.hotlist.groups`.
     Với mỗi group hotlist (trừ `exclude_chats`):
     `fetch_messages.py --chat-id <chat_id> --since <window>` — kéo tin **KỂ CẢ ĐÃ ĐỌC**,
     để bắt quyết định/nghẽn/deadline anh đã lướt qua nhưng chưa xử lý (lớp 1 không thấy vì anh đọc kịp).
     **Làm mới hotlist:** `state.hotlist.computed_at` quá `hotlist.refresh_days` → chạy lại
     `/usr/bin/python3 "~/Projects/qnos-harness/skills/track-signals/scripts/rank_my_groups.py" --days <hotlist.lookback_days> --top <hotlist.size>`
     rồi ghi kết quả vào `state.hotlist`.
  Map tin đáng chú ý → Signal (actor=`sender_name`, raw_ref=`<chat_id>:<message_id>`,
  id THEO ĐÚNG luật native id). Mention là câu hỏi mà trong thread chưa thấy anh trả lời →
  đánh dấu `needs_you`, kèm số ngày treo (vd "hỏi 2 ngày liên tiếp, chưa ai nhận").
  Loại chat trong `exclude_chats` ở cả 2 lớp. **Phải dùng `/usr/bin/python3`** — brew python KHÔNG có telethon.
- **jira**: (tạm tắt) gọi skill `jira` với `jql`. Mỗi issue thay đổi → 1 Signal.

> Nếu một connector lỗi runtime: ghi nhận, tiếp tục các nguồn khác, báo ở cuối brief
> phần "⚠️ Nguồn lỗi". KHÔNG để 1 nguồn chết làm hỏng cả brief.

---

## Stage 2 — DEDUPLICATE + CARRY-OVER

1. **Trong cùng lần chạy:** gộp signal cùng chủ đề/thực thể (vd email + jira cùng ticket PG-1234,
   hoặc meeting note + telegram cùng 1 quyết định) → 1 Signal, ghi rõ `[2 nguồn]`.
2. **Cảnh báo lặp → trend, không phải sự kiện mới:** alert cùng chữ ký (cùng crash signature /
   cùng hệ thống + cùng loại) xuất hiện nhiều lần trong cửa sổ HOẶC đã có trong `open_items`
   → gộp 1 Signal, ghi rõ tuổi: *"trending từ {first_seen} (~N tuần), chưa thấy fix"*.
   Tuổi lấy từ `open_items.first_seen` — đây là thứ biến "một cảnh báo" thành "vấn đề tồn đọng".
3. **Cross-run — luật carry-over (thay luật "bỏ cái đã đưa"):** load `state.file`.
   - Signal `id` đã lên brief trước + tier cũ là `fyi`/`skip` → bỏ (đừng lặp cái đã biết).
   - Signal đã lên brief trước với tier `action_required`/`decision_needed` (đang nằm trong
     `open_items`, status `open`): KHÔNG đưa lại như item mới, cũng KHÔNG im lặng bỏ —
     chuyển xuống mục **"Carry-over còn treo"** kèm tuổi, cho đến khi:
     (a) tín hiệu mới cho thấy đã xử lý (có reply/quyết định/deadline qua + done) → `resolved`, hoặc
     (b) quá `carry_over.max_age_days` → đưa 1 lần cuối gắn nhãn "quá hạn theo dõi — xử lý hay bỏ?"
         rồi `expired` (đừng nuôi zombie list vô hạn).
   - Signal cũ nhưng có cập nhật đáng kể (tier tăng, deadline mới) → đưa lại như item mới, ghi rõ diễn biến.

---

## Stage 3 — FILTER (đa trục, bám ontology)

> Đây là chỗ Claude > tool generic. KHÔNG chấm 0-10 chung chung. Chấm theo các **trục**,
> tier là hệ quả. Mặc định **DROP mạnh tay** — đa số tín hiệu phải rớt.
> **Vocabulary bám `06 Ontology/` — ĐỌC enum, KHÔNG hardcode nhãn.** Brief phải nói cùng
> ngôn ngữ với pipeline `monthly-report` (NV3 ở brief = NV3 ở dashboard).

Với mỗi Signal, xác định:

1. **Thread** — luồng nào? Hai nhóm:
   - **Bound ontology**: code `Initiative` (2027: nhiệm vụ trọng tâm NVTT-2027-n, nhiệm vụ thường xuyên NV-2027-n; 2026: NV1…, LV) đọc từ **file danh mục**
     `03 Projects/Quản lý TTCN/08 System/(C) Danh mục tham chiếu — Đơn vị & Nhiệm vụ.md`
     (binding `RefSource.OrgTaskCatalog` trong `06 Ontology/bindings.md` — object-type chỉ giữ schema,
     giá trị KHÔNG hardcode trong ontology). Dùng đúng **code** — đừng tự chế nhãn.
   - **Concern** (skill-local, CHƯA lên ontology vì chưa có consumer thứ 2):
     `Man-month nghiệm thu/thanh toán` · `Nhân sự` · `Spin-off/capability` · `Điều hành/Đảng/hành chính`.
   - **Từ viết tắt nhiều nghĩa → phân giải TRƯỚC khi gán thread** theo `06 Ontology/entity-names.md`
     mục "Cặp DỄ NHẦM". Điển hình: **"MM" = man-month (nghiệm thu/hợp đồng/Jira/±20%)
     ≠ Mobile Money (kinh doanh/thuê bao/doanh thu dịch vụ)** — gán nhầm sẽ kéo enrich
     nối sai project (đã xảy ra ở brief 2026-06-05). Không đủ ngữ cảnh → nêu cả hai, đừng đoán.
   - `none` → nếu `none` **và** không cần đích danh anh → **drop**.
   *(Concern nào sau này có consumer thứ 2 dùng → mới promote lên ontology, KHÔNG trước.)*
2. **Đơn vị liên quan** — normalize text → code `Department` theo cột **"Text nguồn nhận dạng"**
   trong cùng file danh mục trên (NTTT/NTTC/NTUD/CNL/TTS/KTDV). Vd group "Teamlead - Vay" → NTTC.
3. **Needs-you** — cần *đích thân* Giám đốc (ký/quyết/góp ý), hay delegable/chỉ-cần-biết?
4. **Urgency** — deadline cứng / đang phân rã theo thời gian / không.
5. **Risk (RAG)** — canonical ở `06 Ontology/value-types.md > RAGStatus`
   (🟢 On Track · 🟡 At Risk · 🔴 Blocked · ✅ Done); synonym text nguồn → canonical theo
   `06 Ontology/vocabulary.md` mục "Trạng thái RAG". Done ≠ On Track.

Tier = hàm của các trục:

| Tier | Điều kiện |
|---|---|
| `action_required` | Needs-you = đích thân **và** (Urgency = deadline cứng **hoặc** Risk = 🔴 Blocked) |
| `decision_needed` | Needs-you = đích thân, chưa deadline cứng — cần anh chọn hướng/duyệt |
| `fyi` | Có thread nhưng không cần tay anh (tiến độ NV, tín hiệu nhân sự, rủi ro chớm) |
| `skip` | thread = none & không needs-you (newsletter, cc xã giao, báo cáo auto) |

Mỗi Signal mang theo: `{tier, thread, phong[], needs_you, urgency, rag, why}`.
Drop mọi Signal dưới `triage.threshold` (mặc định: bỏ `skip`).

---

## Stage 4 — ENRICH (hai chiều — chiều vault là moat)

Chỉ với tier trong `enrich.only_tiers` (mặc định action_required + decision_needed).

**4a. Chiều nguồn** (kéo từ chính signal — để anh quyết mà không phải mở nguồn):
- email → full thread: `"<runner>" gmail_fetch.py --thread <thread_id>` (trả messages[] có body)
- jira → mô tả + comment mới nhất + estimate vs actual
- meeting → đoạn quyết định liên quan

**4b. Chiều VAULT** (CRITICAL — thứ không tool ngoài nào làm được):
soi tín hiệu **ngược vào kho chiến lược của Giám đốc**. Với mỗi high-tier signal, quét:
- **Project liên quan?** `03 Projects/*/CLAUDE.md` — kéo prime directive + state. (vd man-month → Thuê ngoài PTPM: 3 điều kiện, ±20%, in-plan vs off-plan)
- **Chess Move đang chạy?** `02 Chess Moves (Long-Term Planning)/` — tín hiệu này thúc đẩy hay đe doạ nước cờ nào?
- **Lặp lại?** grep brief/journal cũ (`01 Journals/`) theo thực thể (ticket key / chủ đề) → "lần thứ N quý này" = pattern, không phải sự kiện lẻ.
- **GOALS.md** — nó dịch chuyển mục tiêu Q2 nào?
- **Risk pattern của Giám đốc** — đọc mục "My Strengths & Weaknesses" trong CLAUDE.md ở gốc vault (điểm yếu khai ở đó, không chép lại vào skill này). Nếu tín hiệu đang **mồi** đúng pattern đó, **gắn cờ cảnh báo**.

→ Output mỗi signal kèm block **`Ngữ cảnh vault`**: nối sự kiện rời rạc vào bức tranh chiến lược.
Đây là khác biệt giữa *"một email về man-month"* và *"lần trượt nghiệm thu man-month thứ 3 quý này, chạm prime directive ±20%, đừng sa vào redesign quy trình"*.

Tier `fyi` KHÔNG enrich — giữ 1 dòng.

---

## Stage 5 — SUMMARIZE (tầm Giám đốc)

Sinh brief markdown theo đúng rule trong `QN OS/CLAUDE.md`:
**no dump · mỗi mục kết bằng đề xuất hành động · luôn nêu trade-off · chỉ nổi cái cần anh.**

Nguyên tắc trình bày (học từ brief mẫu đã duyệt):
- **Mở đầu = 1-2 câu bối cảnh cửa sổ quét** (bao lâu, có gì đặc biệt: cuối tuần/lễ/cao điểm) —
  giúp anh hiệu chỉnh kỳ vọng trước khi đọc.
- **Nhóm theo mức khẩn** (🔴 → 🟡 → 🟢), item đánh số liên tục để anh trả lời "làm 1, 3, 5".
  Trong mỗi mức, item cùng strategic thread đứng cạnh nhau.
- **Mỗi item PHẢI ghi rõ nguồn chi tiết** — dòng `*Nguồn:*` ngay dưới tiêu đề item, KHÔNG chỉ ghi actor trần:
  - email → `📧 Email từ {tên người gửi} <{địa chỉ}> — "{tiêu đề thư nguyên văn}" · {ngày giờ}`
  - telegram → `💬 Telegram · group "{tên group}" — {người nhắn} · {ngày giờ}`
  - meeting → `📝 Meeting note "{tên file}" · {ngày}`
  Mục đích: anh nhìn 1 dòng biết ngay thư nào/group nào để tự mở kiểm tra chi tiết.
  Item 🟢/🧠/carry-over gọn hơn: tối thiểu kèm tên group (telegram) hoặc người gửi + tiêu đề (email) inline.
- Mỗi item 🔴/🟡: **trích nguyên văn 1 câu đắt nhất** (blockquote, không diễn giải) →
  dòng `→` nhận định + việc cần làm.
  Item cao nhất thêm *Ngữ cảnh vault* (Stage 4b) + *Trade-off*.
- Cảnh báo/vấn đề lặp: ghi rõ tuổi ("trending từ {ngày đầu}, ~{N} tuần, chưa thấy xử lý").
- Có cụm tín hiệu cùng chủ đề đáng chú ý nhưng chưa cần tay anh (vd hoạt động AI đơn vị bạn)
  → tách thành section chủ đề riêng (🧠), đừng rải lẻ vào Tham khảo.
- **Kết = ✅ TOP 3 ưu tiên** cho buổi làm việc kế tiếp — chọn từ 🔴 + carry-over sắp deadline,
  mỗi dòng nói rõ vì sao nó vào TOP.
- **Câu chốt cuối:** 1 câu mời đi sâu ("muốn tôi kéo full thread X / đào sâu Y không?") —
  brief là cửa vào, không phải điểm cuối.

```markdown
---
type: track-signals
date: {YYYY-MM-DD}
generated: {ISO timestamp}
window: {from → to}
threads: [{thread đã chạm}]
---

# 📩 Signal Brief — {từ} → {đến}

{1-2 câu bối cảnh cửa sổ: khoảng thời gian, đặc điểm (lễ/cuối tuần/cao điểm), mật độ tín hiệu.}

## 🔴 Cần xử lý ngay
**1. {Tiêu đề ngắn}**
- *Nguồn:* 📧 Email từ {tên người gửi} <{địa chỉ}> — "{tiêu đề thư}" · {ngày giờ}  ← (hoặc 💬 Telegram · group "{tên group}" — {người nhắn} · {ngày giờ})
> *"{trích nguyên văn câu đắt nhất}"*
→ **{nhận định 1 câu}**: {việc cần làm cụ thể}.
- *Ngữ cảnh vault:* {nối project/Chess Move/GOALS/pattern — chỉ item nặng nhất}
- *Trade-off:* {đánh đổi gì}
- [mở]({link})

**2. ...**

## 🟡 Quan trọng (chưa cháy)
**{n}. {Tiêu đề}**
- *Nguồn:* {📧/💬 chi tiết như trên} · {ngày}
> *"{trích}"*
→ {nhận định + đề xuất}. · [mở]({link})

## 🧠 {Chủ đề nổi} (nếu có — vd hoạt động AI đơn vị khác)
- **{item}** ({actor}, {ngày}) — {1 dòng} → {vì sao đáng để mắt}

## 🟢 Tham khảo
- {gộp nhóm: báo cáo tự động đủ/thiếu · thư cá nhân · newsletter} — mỗi nhóm 1 dòng.

## ⚠️ Carry-over còn treo
- **{item}** — treo từ {ngày} (~{tuổi}). {trạng thái/deadline}. · [mở]({link})

## ✅ TOP {1-3} ưu tiên {buổi kế tiếp}
1. **{việc}** — {vì sao số 1: deadline hôm nay / tồn quá lâu / khoá cam kết}
2. ...

## 📥 Đã quét
Email {quét}/{ước tính của Gmail} · Meeting {n} · Telegram {n/off} · Jira {n/off} — giữ {x}/{tổng}, drop {skip}.
{⚠️ Nguồn lỗi: {source} — {lý do} (nếu có)}

{Câu mời đi sâu: "Muốn tôi kéo lại thread {X} hay đào sâu {Y} không?"}
```

Nếu **không có gì** ở 🔴/🟡: nói thẳng "Không có việc cần anh" — đừng bịa để lấp.
Carry-over rỗng thì bỏ section, đừng để header trống.

---

## Stage 6 — OUTPUT + STATE

1. Ghi file vào `output.path` với tên `output.filename` (em-dash, theo convention vault).
   Nếu file ngày đó đã tồn tại → append section "(cập nhật {giờ})", không ghi đè.
2. Cập nhật `state.file`:
   - `last_run` = giờ chạy; thêm `id` mọi signal đã lên brief vào `surfaced_ids`.
   - `open_items`: thêm item 🔴/🟡 mới (`{id, title, first_seen, last_seen, tier, link, status: open}`);
     item cũ được xác nhận xử lý → `status: resolved`; quá `carry_over.max_age_days` → `expired`.
     `resolved`/`expired` giữ lại 1 chu kỳ rồi xoá hẳn — state phải LEAN, không thành log.
3. Nếu `output.also_push != none`: push qua kênh tương ứng (v1 chưa cần).
4. Báo lại cho user: số signal giữ/drop, số carry-over còn treo, đường dẫn file, nguồn nào lỗi.

> **Sync Action Items KHÔNG làm ở đây** — đó là skill riêng `sync-action-items`
> (step 2 của workflow `signal-daily`, xem `run-workflow`). Skill này kết thúc ở state + brief.

---

## File kèm trong skill

| File | Vai |
|---|---|
| `config.yaml` | Tham số điều khiển: nguồn nào bật, ngưỡng, model, đường ghi brief. Đọc trước khi chạy. |
| `scripts/run.sh` | Điểm vào chạy tự động: gọi `claude -p` không tương tác, kéo Gmail trước rồi thực thi skill. Đây là file mà lịch launchd gọi. |
| `com.qnos.track-signals.plist` | Định nghĩa lịch cho launchd, trỏ vào `scripts/run.sh`. Bản đã cài nằm ở `~/Library/LaunchAgents/`. |
| `scripts/setup.sh` | Dựng môi trường Python riêng của skill (`.venv`) và kiểm thư viện. Chạy một lần khi đổi máy hoặc đổi bản Python. |
| `scripts/gmail_auth.py` | Lấy và làm mới refresh token Gmail; hướng dẫn cấp quyền ở `SETUP-gmail.md`. |
| `scripts/gmail_fetch.py` | Kéo thư theo cửa sổ thời gian, và kéo full thread khi Stage 4 cần làm giàu. |
| `scripts/rank_my_groups.py` | Xếp hạng nhóm Telegram theo mức liên quan, dùng để dựng hotlist trong state. |

Thư mục `.venv/` và các file `*.log` là rác chạy máy, không phát hành và không commit.

## Mở rộng

- **Thêm nguồn:** thêm block vào `sources` trong config + 1 nhánh ở Stage 1. Dedup/Score/Enrich
  không đổi — vì mọi thứ là Signal chung.
- **Đổi lăng kính chấm:** sửa bảng tier ở Stage 3 (vd thêm ưu tiên theo Chess Move đang chạy).
- **Push ra chat:** set `output.also_push: telegram` (cần connector gửi — v1 read-only nên chưa bật).
