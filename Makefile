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
	@$(PY) -m llmops.serve $(PORT)

eval:             ## chạy bộ đề máy
	$(PY) -m pytest evals/deterministic -q

hoc:              ## chưng cất vòng học: lessons.md + vết → kho instinct, rồi xem kho
	$(PY) -m llmops.vong_hoc --chung-cat

install:          ## vật hóa hook lint vào vault .claude/settings.json (merge, idempotent)
	$(PY) -m install.install

uninstall:        ## gỡ hook lint khỏi vault
	$(PY) -m install.install --remove

git-hooks:        ## cài pre-commit chạy bộ đề (chặn commit đỏ)
	cp workflows/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
	@echo "✓ pre-commit đã cài"

release:          ## bộ đề xanh + Giám đốc xác nhận → vật hóa bản mới vào vault (YES=1 khi đã duyệt trước)
	$(PY) -m install.release $(if $(YES),--yes,)

.PHONY: trace dashboard serve eval install uninstall release git-hooks
