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

  "$CLAUDE" -p "Thực thi skill track-signals ('.claude/skills/track-signals/SKILL.md') cho ngày $TODAY. Thân SKILL.md là một đồ thị AIP: đi đúng thứ tự các nút trong steps; nút có script thì chạy đúng lệnh ghi ở description (compute_window, carry_over, write_output truyền --run <run_id>; mở vết bằng scripts/skill_run_log.py start), nút phán đoán thì tự làm rồi NGAY SAU ĐÓ ghi vết bằng scripts/skill_run_log.py step, không gom ghi ở cuối. Email = ĐỌC file '$GMAIL_JSON' (đã fetch sẵn; nếu thiếu hoặc rỗng thì ghi mục 'Nguồn lỗi' cho email, đừng dừng). Telegram và meeting theo references/connectors.md; chấm tier và làm giàu theo references/triage-and-enrich.md; brief theo templates/brief-template.md. File trung gian ghi vào ~/.config/qnos/track-signals/work/. Brief và state do scripts/write_output.py ghi, không ghi tay. SAU ĐÓ (workflow signal-daily, bước 2): thực thi skill sync-action-items ('.claude/skills/sync-action-items/SKILL.md') — đọc tick trong block ⚡ của '03 Projects/Quản lý TTCN/Action Items — All.md' để đánh resolved trong state, rồi regenerate block từ open_items (giữ %%id%% mỗi dòng); sync lỗi thì vẫn giữ brief, ghi lỗi vào output. Chạy HOÀN TOÀN tự động, KHÔNG hỏi lại. Nguồn nào lỗi thì ghi ở mục 'Nguồn lỗi' và tiếp tục, đừng dừng." \
    --allowedTools "Bash(/usr/bin/python3:*),Bash($SB_PY:*),Read,Write,Edit,Glob,Grep"
  echo ""
  echo "=== exit: $? @ $(date '+%H:%M:%S') ==="

  # --- Chiếu đồ thị skill + lần chạy vào Neo4j và vẽ lại sơ đồ HTML (sandbox Neo4j trong vault) ---
  # Hai script sống ở vault vì là sandbox đo nhu cầu; thiếu .env hay Neo4j tắt thì bỏ qua, không hỏng brief.
  NEO_DIR="$VAULT/00 Notes/01 Working/neo4j"; VPY="$VAULT/.venv/bin/python"
  if [ -f "$NEO_DIR/.env" ] && [ -x "$VPY" ]; then
    set -a; source "$NEO_DIR/.env"; set +a
    "$VPY" "$NEO_DIR/load_skill_graph_to_neo4j.py" --skill track-signals || echo "[warn] chiếu đồ thị skill vào Neo4j lỗi (Neo4j tắt?)"
    "$VPY" "$NEO_DIR/gen_skill_graph.py" --skill track-signals || echo "[warn] vẽ sơ đồ skill lỗi"
  else
    echo "[info] bỏ qua chiếu đồ thị skill: thiếu $NEO_DIR/.env hoặc .venv của vault"
  fi
} > "$LOG" 2>&1
