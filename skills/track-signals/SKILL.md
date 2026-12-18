---
name: track-signals
description: Radar tín hiệu cho Giám đốc TTCN, biên dịch theo AIP thành đồ thị mười ba nút. Quét Email, Telegram, meeting note (Jira tạm tắt) trong một cửa sổ chung, đối chiếu với state các lần trước, chấm tier đa trục bám ontology, làm giàu từ vault, rồi ghi brief markdown vào journal và cập nhật state. Dùng khi user nói "signal brief", "quét signal", "brief hôm nay", hoặc khi lịch launchd gọi scripts/run.sh. Skill này chỉ sinh brief và cập nhật state; sync Action Items là skill sync-action-items (bước 2 của workflow signal-daily).
type: pipeline
status: ready
compatibility: Claude Code trên máy Giám đốc; cần .venv của skill (PyYAML, thư viện Google), /usr/bin/python3 có telethon cho Telegram, token Gmail ở ~/.config/qnos/track-signals/token.json
inputs:
  - "nguồn sống: Email · Telegram · meeting note trong vault (Jira tạm tắt)"
  - ".state.json của skill (surfaced_ids + open_items + hotlist kỳ trước)"
nap_bat_buoc:
  - "config.yaml của skill qua scripts/compute_window.py (nguồn nào bật, trần, đường ghi brief)"
  - "references/connectors.md · references/triage-and-enrich.md · templates/brief-template.md khi tới nút tương ứng"
techniques: [aip-skill-graph]
metadata:
  aip:
    spec: https://github.com/zach-blumenfeld/aip/tree/v0.3a3
    schemaId: https://raw.githubusercontent.com/zach-blumenfeld/aip/v0.3a3/assets/aip-schemas/procedure.schema.json
  origin: qnos-harness
---

```yaml
purpose: >
  Trong đống email, chat, meeting note, chỉ nổi lên thứ Giám đốc TTCN phải quyết hoặc phải
  làm, mỗi dòng link ngược về nguồn, drop mọi thứ còn lại. Không phải news aggregator.
  Skill là một đồ thị: nút script chạy bằng CLI cho cùng kết quả mỗi lần (cửa sổ quét, kéo
  Gmail, đối chiếu state, ghi file), nút phán đoán do model làm nhưng đầu ra phải đúng kiểu
  khai ở inputs/outputs để nút sau nhận được. Mọi nút đều ghi vết bằng
  ../write-document/scripts/skill_run_log.py để đồ thị ngữ cảnh đọc lại được nhánh đã đi.
  Skill viết theo dạng đồ thị thực thi có kiểm lược đồ (khóa `aip-skill-graph`).

trigger_when:
  - User nói "signal brief", "quét signal", "brief hôm nay" (trigger của workflow signal-daily thắng trigger skill lẻ).
  - Lịch launchd gọi scripts/run.sh, chạy headless bằng claude -p.
  - Giám đốc hỏi "hôm nay có gì cần tôi" hoặc "tuần này có gì treo".

do_not_use_when:
  - Chỉ cần tóm tắt một group Telegram hoặc một thread email (dùng telegram-reader hoặc gmail_fetch.py trực tiếp).
  - Cần sync tick của Action Items (skill sync-action-items).
  - Viết báo cáo kỳ từ số liệu sống (skill write-document, loại báo cáo vận hành).

scope_and_approval: >
  Mọi nguồn đọc-only. Ghi duy nhất hai chỗ: file brief trong 01 Journals (theo output của
  compute_window) và .state.json của skill; cả hai do scripts/write_output.py ghi, model không
  ghi tay. Không push ra kênh ngoài (output.also_push = none). Một nguồn lỗi thì ghi mục
  "Nguồn lỗi" và tiếp tục; không dừng cả pipeline vì một nguồn. Chạy headless không hỏi lại.

steps:
  - name: start-run
    description: >
      Mở vết lần chạy: chạy ../write-document/scripts/skill_run_log.py start --skill track-signals, giữ run_id
      cho mọi nút sau. Ba script compute_window, carry_over, write_output tự ghi vết khi được
      truyền --run <run_id>. Với các nút còn lại (fetch-email và mọi nút phán đoán), NGAY KHI
      xong nút đó chạy ../write-document/scripts/skill_run_log.py step --run <run_id> --node <tên nút> --status
      ok|fail|skip; không gom lại ghi một lượt ở cuối, vì dấu thời gian từng nút là thứ đồ thị
      ngữ cảnh cần.
    script: ../write-document/scripts/skill_run_log.py
    outputs:
      - name: run_id
        type: string
        description: Mã lần chạy, dùng cho mọi dòng vết của lần này.

  - name: compute-window
    description: >
      Chạy "<skill>/.venv/bin/python scripts/compute_window.py --config <skill>/config.yaml
      --run <run_id>" và ghi stdout ra ~/.config/qnos/track-signals/work/window.json. Mọi nút sau đọc file này, không đọc lại config.yaml.
    script: scripts/compute_window.py
    depends_on: [start-run]
    inputs:
      - name: config_path
        type: string
        description: config.yaml của skill.
      - name: state_path
        type: string
        nullable: true
        description: .state.json; thiếu thì cửa sổ lấy từ config.
    outputs:
      - name: window
        type: object
        description: since, window_days, tham số từng nguồn, ngưỡng triage, đường ghi brief, state_file.

  - name: fetch-email
    description: >
      Nếu window.email.enabled: chạy "<email.runner> <email.fetch_script> --newer-than
      <window_days>d --max <email.max> --output /tmp/gmail.json". Chạy headless qua run.sh thì
      file đã có sẵn, chỉ đọc. Thiếu token hoặc lỗi thì status skip kèm lý do cho mục Nguồn lỗi.
      Chi tiết: references/connectors.md mục Email.
    script: scripts/gmail_fetch.py
    depends_on: [compute-window]
    inputs:
      - name: window
        type: object
    outputs:
      - name: gmail_json
        type: object
        nullable: true
        description: "{threads:[Signal], estimate, fetched}; null khi nguồn tắt hoặc lỗi."

  - name: fetch-telegram
    description: >
      Nếu window.telegram.enabled: hai lớp theo references/connectors.md mục Telegram. Lớp rộng
      fetch_default.py toàn bộ chat (unread + mention). Lớp sâu fetch_messages.py cho từng group
      trong state.hotlist (kể cả tin đã đọc); hotlist cũ (window.telegram.hotlist_stale) thì làm
      mới bằng rank_my_groups.py trước. Loại exclude_chats ở cả hai lớp. Chọn tin đáng chú ý
      thành Signal, gắn needs_you cho mention chưa được anh trả lời kèm số ngày treo.
    depends_on: [compute-window]
    parallel: true
    inputs:
      - name: window
        type: object
      - name: state_path
        type: string
    outputs:
      - name: telegram_signals
        type: list[object]
        description: Signal từ Telegram, id theo luật native id.

  - name: fetch-meeting
    description: >
      Nếu window.meeting.enabled: liệt kê window.meeting.path, lấy file có mtime sau since,
      mỗi file một Signal (excerpt = phần action items hoặc quyết định). Đọc thêm
      "03 Projects/Quản lý TTCN/Action Items — All.md" để bắt action quá hạn.
    depends_on: [compute-window]
    inputs:
      - name: window
        type: object
    outputs:
      - name: meeting_signals
        type: list[object]

  - name: normalize-signals
    description: >
      Gộp gmail_json.threads, telegram_signals, meeting_signals thành một mảng Signal đúng
      schema ở references/connectors.md (id native, source, timestamp, actor, title, excerpt,
      link, raw_ref). Ghi ~/.config/qnos/track-signals/work/signals.json. Ghi nhớ nguồn nào lỗi hoặc tắt để đưa vào mục
      Đã quét.
    depends_on: [fetch-email, fetch-telegram, fetch-meeting]
    inputs:
      - name: gmail_json
        type: object
        nullable: true
      - name: telegram_signals
        type: list[object]
      - name: meeting_signals
        type: list[object]
    outputs:
      - name: signals_path
        type: string
        description: ~/.config/qnos/track-signals/work/signals.json, mảng Signal.
      - name: source_errors
        type: list[string]
        description: Nguồn lỗi hoặc tắt kèm lý do, cho mục Đã quét.

  - name: carry-over
    description: >
      Chạy "python3 scripts/carry_over.py --signals ~/.config/qnos/track-signals/work/signals.json --state <window.state_file>
      --max-age-days <window.carry_over_max_age_days> --run <run_id>" và ghi stdout ra ~/.config/qnos/track-signals/work/carry.json.
      Kết quả chia signal thành new, seen_again_open, dropped_seen; liệt kê carry_over kèm tuổi
      và expired_now.
    script: scripts/carry_over.py
    depends_on: [normalize-signals]
    inputs:
      - name: signals_path
        type: string
      - name: window
        type: object
    outputs:
      - name: carry
        type: object
        description: "{new, seen_again_open, dropped_seen, carry_over[], expired_now[], counts}"

  - name: merge-same-topic
    description: >
      Trên các signal new và seen_again_open: gộp cùng chủ đề hoặc cùng thực thể thành một
      Signal ghi "[2 nguồn]"; cảnh báo lặp thành xu hướng kèm tuổi; signal đang treo chỉ đưa
      lại khi có cập nhật đáng kể. Luật ở references/triage-and-enrich.md mục gộp.
    depends_on: [carry-over]
    inputs:
      - name: signals_path
        type: string
      - name: carry
        type: object
    outputs:
      - name: merged_signals
        type: list[object]

  - name: triage
    description: >
      Với mỗi merged signal, chấm năm trục (thread bám Initiative hoặc concern,
      Department, needs_you, urgency, RAG) theo references/triage-and-enrich.md mục chấm tier,
      rồi suy tier từ bảng. Drop mọi signal dưới window.triage_threshold. Mỗi signal mang
      {tier, thread, phong[], needs_you, urgency, rag, why}.
    depends_on: [merge-same-topic]
    inputs:
      - name: merged_signals
        type: list[object]
      - name: window
        type: object
    outputs:
      - name: tiered_signals
        type: list[object]
        description: Chỉ còn signal từ ngưỡng trở lên, kèm tier và lý do.

  - name: enrich
    description: >
      Chỉ với tier trong window.enrich_only_tiers: chiều nguồn (email full thread bằng
      gmail_fetch.py --thread, meeting đoạn quyết định) và chiều vault (project CLAUDE.md,
      Chess Moves, journal cũ, GOALS.md, risk pattern của Giám đốc). Mỗi signal kèm khối
      "Ngữ cảnh vault". Chi tiết ở references/triage-and-enrich.md mục làm giàu.
    depends_on: [triage]
    inputs:
      - name: tiered_signals
        type: list[object]
      - name: window
        type: object
    outputs:
      - name: enriched_signals
        type: list[object]

  - name: summarize
    description: >
      Soạn brief theo templates/brief-template.md vào ~/.config/qnos/track-signals/work/brief.md, kèm ~/.config/qnos/track-signals/work/surfaced.json
      (id mọi signal đã lên brief), ~/.config/qnos/track-signals/work/open_items.json (item 🔴/🟡 mới hoặc gặp lại),
      ~/.config/qnos/track-signals/work/resolved.json và ~/.config/qnos/track-signals/work/expired.json (id item cũ đã xử lý, id quá tuổi từ
      carry.expired_now sau khi đã đưa một lần cuối). Mục Đã quét ghi số đếm và source_errors.
    depends_on: [enrich]
    inputs:
      - name: enriched_signals
        type: list[object]
      - name: carry
        type: object
      - name: source_errors
        type: list[string]
      - name: window
        type: object
    outputs:
      - name: brief_path
        type: string
        description: ~/.config/qnos/track-signals/work/brief.md
      - name: surfaced_path
        type: string
      - name: open_items_path
        type: string
      - name: resolved_path
        type: string
        nullable: true
      - name: expired_path
        type: string
        nullable: true

  - name: write-output
    description: >
      Chạy "python3 scripts/write_output.py --brief ~/.config/qnos/track-signals/work/brief.md --window ~/.config/qnos/track-signals/work/window.json
      --surfaced ~/.config/qnos/track-signals/work/surfaced.json --open-items ~/.config/qnos/track-signals/work/open_items.json [--resolved ...]
      [--expired ...] --run <run_id>". Script ghi brief vào vault (nối thêm nếu file ngày đó đã có) và cập
      nhật state (last_run, surfaced_ids, open_items; resolved/expired giữ một chu kỳ rồi xóa).
    script: scripts/write_output.py
    depends_on: [summarize]
    inputs:
      - name: brief_path
        type: string
      - name: window
        type: object
      - name: surfaced_path
        type: string
      - name: open_items_path
        type: string
      - name: resolved_path
        type: string
        nullable: true
      - name: expired_path
        type: string
        nullable: true
    outputs:
      - name: result
        type: object
        description: "{brief_path, appended, surfaced_total, open_count, resolved, expired}"

  - name: end-run
    description: >
      Chạy ../write-document/scripts/skill_run_log.py end --run <run_id> --status ok|fail. Rồi báo lại cho
      user: số signal giữ và drop, số carry-over còn treo, đường dẫn brief, nguồn nào lỗi.
    script: ../write-document/scripts/skill_run_log.py
    depends_on: [write-output]
    inputs:
      - name: run_id
        type: string
      - name: result
        type: object
      - name: source_errors
        type: list[string]

integrations:
  - partner: run-workflow (workflow signal-daily)
    body: >
      Skill này là bước 1; bước 2 là sync-action-items đọc open_items trong state để render
      block Action Items. Trigger của workflow thắng trigger skill lẻ.
  - partner: telegram-reader
    body: >
      Hai script fetch_default.py và fetch_messages.py của skill đó là connector Telegram;
      phải chạy bằng /usr/bin/python3 (bản có telethon).
  - partner: scripts/run.sh và com.qnos.track-signals.plist
    body: >
      Lịch launchd gọi run.sh; run.sh kéo Gmail sẵn ra /tmp/gmail.json rồi gọi claude -p với
      allowedTools giới hạn. Thiếu token Gmail thì run.sh bỏ qua email và skill ghi Nguồn lỗi;
      cấp token một lần bằng scripts/gmail_auth.py (xem SETUP-gmail.md). Đổi máy hoặc đổi bản
      Python thì scripts/setup.sh dựng lại .venv của skill.
  - partner: qnos-harness traces/skill-runs.jsonl
    body: >
      Vết theo nút do ../write-document/scripts/skill_run_log.py ghi; bộ nạp đồ thị ngữ cảnh (đợt B của thiết
      kế ba đồ thị) đọc file này để dựng MemoryRun và MemoryStep.
  - partner: Mở rộng
    body: >
      Thêm nguồn: thêm block vào sources trong config.yaml, một nút fetch mới, và một nhánh
      trong normalize-signals; carry-over, triage, enrich không đổi vì mọi thứ là Signal chung.
      Đổi lăng kính chấm: sửa bảng tier trong references/triage-and-enrich.md. Push ra chat:
      đặt output.also_push (cần connector gửi; v1 đọc-only nên chưa bật).

scenarios:
  - need: Sáng thứ hai, lịch launchd chạy sau ba ngày nghỉ.
    context: state.last_run là chiều thứ sáu; compute-window ra window_days = 3, email.max = min(150, 150).
    action: Cửa sổ ba ngày cho mọi nguồn; email kéo tới trần 150 và ghi "phủ 150/212 thread" ở Đã quét.
    outcome: Brief không mất tín hiệu cuối tuần, và nói rõ phần chưa phủ.
  - need: Một cảnh báo hệ thống lặp lại lần thứ tư, đã có trong open_items từ ba tuần trước.
    context: carry_over.py trả id đó trong seen_again_open với age_days = 21, quá max_age_days = 14 nên nằm ở expired_now.
    action: merge-same-topic gộp thành một dòng "trending từ {first_seen}, ~3 tuần"; summarize đưa một lần cuối gắn nhãn "quá hạn theo dõi, xử lý hay bỏ?"; write-output đánh dấu expired.
    outcome: Giám đốc thấy tuổi của vấn đề thay vì một cảnh báo mới; state không nuôi zombie.
  - need: Token Gmail hết hạn.
    action: >
      fetch-email ghi vết status skip với lý do; normalize-signals đưa dòng "email, thiếu token"
      vào source_errors; pipeline chạy tiếp với Telegram và meeting.
    outcome: >
      Brief vẫn ra, mục Đã quét ghi nguồn lỗi là email.

anti_patterns:
  - Tự chế id dạng slug cho signal; id phải là native id máy sinh, không thì dedup giữa các lần chạy vỡ.
  - Mỗi nguồn một cửa sổ quét khác nhau; mọi nguồn dùng chung window.since.
  - Chấm điểm 0 đến 10 chung chung thay vì năm trục; tier phải là hệ quả của trục.
  - Gán "MM" vào thread mà chưa phân giải man-month hay Mobile Money.
  - Pre-drop promotions, social, cảnh báo tự động ngay trong query Gmail; để triage quyết.
  - Model tự ghi brief hoặc sửa state bằng tay thay vì qua write_output.py.
  - Bỏ ghi vết cho nút phán đoán.
  - Lặp lại item đã lên brief với tier fyi hoặc skip.
  - Bịa item để lấp mục 🔴/🟡 khi không có gì cần anh.
```
