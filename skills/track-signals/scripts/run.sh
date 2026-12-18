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
SOURCE_ERRORS=()   # gom lỗi nguồn để báo ở cuối (thông báo Mac + exit 2)

{
  echo "=== Signal Brief run: $(date '+%Y-%m-%d %H:%M %Z') ==="

  # --- Chờ mạng sẵn sàng: lịch 08:00 hay chạy lúc máy vừa thức, DNS/SSL tới Google chưa lên
  #     (lỗi gặp 10, 11, 14, 15, 17/12/2026). Thử HTTPS tới máy chủ token tối đa NET_WAIT_MAX giây.
  NET_WAIT_MAX=600; NET_WAITED=0
  until curl -sS -o /dev/null --max-time 10 https://oauth2.googleapis.com/ 2>/dev/null; do
    if [ "$NET_WAITED" -ge "$NET_WAIT_MAX" ]; then
      echo "[warn] mạng tới Google chưa sẵn sàng sau ${NET_WAIT_MAX}s, vẫn thử kéo Gmail"; break
    fi
    sleep 20; NET_WAITED=$((NET_WAITED + 20))
  done
  [ "$NET_WAITED" -gt 0 ] && echo "[info] đã chờ mạng ${NET_WAITED}s"

  # --- Pre-fetch email (Gmail API, headless), thử lại tối đa 3 lần, chờ 30s rồi 90s ---
  rm -f "$GMAIL_JSON"
  if [ -f "$HOME/.config/qnos/track-signals/token.json" ]; then
    GMAIL_OK=0
    for attempt in 1 2 3; do
      if "$SB_PY" "$SCRIPTS_DIR/gmail_fetch.py" --newer-than 2d --max 150 --output "$GMAIL_JSON" && [ -s "$GMAIL_JSON" ]; then
        GMAIL_OK=1; echo "[info] gmail_fetch.py thành công ở lần thử $attempt"; break
      fi
      echo "[warn] gmail_fetch.py lỗi ở lần thử $attempt"
      [ "$attempt" -eq 1 ] && sleep 30
      [ "$attempt" -eq 2 ] && sleep 90
    done
    [ "$GMAIL_OK" -eq 1 ] || SOURCE_ERRORS+=("email: gmail_fetch.py lỗi sau 3 lần thử")
  else
    echo "[warn] thiếu token.json — bỏ qua email (chạy gmail_auth.py 1 lần; xem SETUP-gmail.md)"
    SOURCE_ERRORS+=("email: thiếu token.json")
  fi

  "$CLAUDE" -p "Thực thi skill track-signals ('.claude/skills/track-signals/SKILL.md') cho ngày $TODAY. Thân SKILL.md là một đồ thị AIP: đi đúng thứ tự các nút trong steps; nút có script thì chạy đúng lệnh ghi ở description (compute_window, carry_over, write_output truyền --run <run_id>; mở vết bằng scripts/skill_run_log.py start), nút phán đoán thì tự làm rồi NGAY SAU ĐÓ ghi vết bằng scripts/skill_run_log.py step, không gom ghi ở cuối. Email = ĐỌC file '$GMAIL_JSON' (đã fetch sẵn; nếu thiếu hoặc rỗng thì ghi mục 'Nguồn lỗi' cho email, đừng dừng). Telegram và meeting theo references/connectors.md; chấm tier và làm giàu theo references/triage-and-enrich.md; brief theo templates/brief-template.md. File trung gian ghi vào ~/.config/qnos/track-signals/work/. Brief và state do scripts/write_output.py ghi, không ghi tay. SAU ĐÓ (workflow signal-daily, bước 2): thực thi skill sync-action-items ('.claude/skills/sync-action-items/SKILL.md') — đọc tick trong block ⚡ của '03 Projects/Quản lý TTCN/Action Items — All.md' để đánh resolved trong state, rồi regenerate block từ open_items (giữ %%id%% mỗi dòng); sync lỗi thì vẫn giữ brief, ghi lỗi vào output. Chạy HOÀN TOÀN tự động, KHÔNG hỏi lại. Nguồn nào lỗi thì ghi ở mục 'Nguồn lỗi' và tiếp tục, đừng dừng." \
    --allowedTools "Bash(/usr/bin/python3:*),Bash($SB_PY:*),Read,Write,Edit,Glob,Grep"
  CLAUDE_RC=$?   # bắt NGAY sau lệnh claude; trước đây $? đọc mã của 'echo ""' nên log luôn ghi 0
  echo ""
  echo "=== exit: $CLAUDE_RC @ $(date '+%H:%M:%S') ==="
  [ "$CLAUDE_RC" -eq 0 ] || SOURCE_ERRORS+=("claude -p thoát mã $CLAUDE_RC, brief có thể chưa được ghi")
  # Brief hôm nay phải có mặt trong vault; không có là lỗi thật dù claude trả 0
  BRIEF_FILE="$VAULT/01 Journals/$YEAR Journals/$MONTH_DIR/(C) $TODAY — Signal Brief.md"
  [ -f "$BRIEF_FILE" ] || SOURCE_ERRORS+=("không có file brief hôm nay: $BRIEF_FILE")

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

# --- Báo lỗi thật: thông báo trên máy Mac + mã thoát khác 0 (launchd ghi nhận), không im lặng nữa ---
if [ "${#SOURCE_ERRORS[@]}" -gt 0 ]; then
  MSG="${(j:; :)SOURCE_ERRORS}"
  echo "=== LỖI: $MSG ===" >> "$LOG"
  /usr/bin/osascript -e "display notification \"$MSG\" with title \"Signal Brief $TODAY lỗi\" sound name \"Basso\"" 2>/dev/null
  exit 2
fi
exit 0
