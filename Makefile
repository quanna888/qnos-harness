PY = python3
PORT = 9831

trace:            ## gom vết 7 ngày gần nhất + chấm 3 phép kiểm
	$(PY) -m llmops.collector --days 7

dashboard: trace  ## sinh dashboard rồi mở trong trình duyệt
	$(PY) -m llmops.dashboard
	open dashboard/index.html

serve: trace      ## sinh dashboard + phục vụ tại http://localhost:$(PORT)
	$(PY) -m llmops.dashboard
	@lsof -nP -iTCP:$(PORT) -sTCP:LISTEN -t | xargs kill 2>/dev/null || true
	@echo "→ http://localhost:$(PORT)"
	@cd dashboard && $(PY) -m http.server $(PORT)

eval:             ## chạy bộ đề máy
	$(PY) -m pytest evals/deterministic -q

install:          ## vật hóa hook lint vào vault .claude/settings.json (merge, idempotent)
	$(PY) -m install.install

uninstall:        ## gỡ hook lint khỏi vault
	$(PY) -m install.install --remove

release:          ## bộ đề xanh + Giám đốc duyệt rồi mới vật hóa bản mới (Đợt 3)
	@echo "Đợt 3 — release gate chưa build"

.PHONY: trace dashboard serve eval install uninstall release
