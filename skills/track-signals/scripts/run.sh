#!/bin/zsh
# Signal Brief — headless runner (lịch 08:00 T2-T6: cài plist com.qnos.track-signals.plist ở thư mục skill — xem lệnh trong file đó hoặc SKILL.md)
# Chạy headless claude -p thực thi skill track-signals, ghi brief vào vault.
# KHÔNG dùng --dangerously-skip-permissions (rule người dùng) — dùng --allowedTools.
# Email: fetch SẴN bằng gmail_fetch.py (Gmail API, đọc-only, refresh token) ra /tmp/gmail.json
#        TRƯỚC khi gọi claude → headless không vướng quyền/MCP. Thiếu token → claude ghi "Nguồn lỗi".

VAULT="$HOME/Projects/AI Brain/QN OS"
SCRIPTS_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPTS_DIR")"
LOG="$SKILL_DIR/last-run.log"
CLAUDE="$HOME/.local/bin/claude"
SB_PY="$SKILL_DIR/.venv/bin/python"          # venv riêng có thư viện Google
GMAIL_JSON="/tmp/gmail.json"
TODAY="$(date +%Y-%m-%d)"
YEAR="$(date +%Y)"
MONTH_DIR="$(date +%m) $(LC_ALL=C date +%B)"   # vd "07 July" — folder tháng trong journal

cd "$VAULT" || { echo "cd fail" > "$LOG"; exit 1; }

{
  echo "=== Signal Brief run: $(date '+%Y-%m-%d %H:%M %Z') ==="

  # --- Pre-fetch email (Gmail API, headless) ---
  rm -f "$GMAIL_JSON"
  if [ -f "$HOME/.config/qnos/track-signals/token.json" ]; then
    "$SB_PY" "$SCRIPTS_DIR/gmail_fetch.py" --newer-than 2d --max 150 --output "$GMAIL_JSON" \
      || echo "[warn] gmail_fetch.py lỗi — brief sẽ ghi Nguồn lỗi cho email"
  else
    echo "[warn] thiếu token.json — bỏ qua email (chạy gmail_auth.py 1 lần; xem SETUP-gmail.md)"
  fi

  "$CLAUDE" -p "Thực thi skill track-signals ('.claude/skills/track-signals/SKILL.md') cho ngày $TODAY. Đọc config.yaml; cửa sổ quét MỌI nguồn = last_run trong '$HOME/.config/qnos/track-signals/.state.json' (fallback 2d). FETCH các nguồn enabled: telegram 2 lớp theo SKILL Stage 1 (lớp rộng fetch_default.py toàn bộ chat + lớp sâu fetch_messages.py cho hotlist trong .state.json — kéo tin kể cả đã đọc), email = ĐỌC file '$GMAIL_JSON' (đã fetch sẵn; mỗi phần tử threads[] là 1 Signal — nếu file thiếu/rỗng thì ghi mục 'Nguồn lỗi' cho email, đừng dừng), meeting note mới trong '00 Notes/05 Meeting note'. Chạy FILTER (đa trục) -> ENRICH (soi vault: projects, Chess Moves, risk-pattern; enrich email full thread bằng 'gmail_fetch.py --thread <thread_id>') -> SUMMARIZE (tầm Giám đốc, mỗi item có Đề xuất + Trade-off). Ghi brief vào '01 Journals/$YEAR Journals/$MONTH_DIR/(C) $TODAY — Signal Brief.md' (folder tháng) và cập nhật .state.json. SAU ĐÓ (workflow signal-daily, step 2): thực thi skill sync-action-items ('.claude/skills/sync-action-items/SKILL.md') — đọc tick trong block ⚡ của '03 Projects/Quản lý TTCN/Action Items — All.md' để đánh resolved trong state, rồi regenerate block từ open_items (giữ %%id%% mỗi dòng); sync lỗi thì vẫn giữ brief, ghi lỗi vào output. Chạy HOÀN TOÀN tự động, KHÔNG hỏi lại. Nguồn nào lỗi thì ghi ở mục 'Nguồn lỗi' và tiếp tục, đừng dừng." \
    --allowedTools "Bash(/usr/bin/python3:*),Bash($SB_PY:*),Read,Write,Edit,Glob,Grep"
  echo ""
  echo "=== exit: $? @ $(date '+%H:%M:%S') ==="
} > "$LOG" 2>&1
