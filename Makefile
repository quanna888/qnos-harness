PY = python3
PORT = 9831

trace:            ## gom vết 7 ngày gần nhất + chấm 3 phép kiểm
	$(PY) -m llmops.turn_traces --days 7

dashboard: trace  ## sinh dashboard rồi mở trong trình duyệt
	$(PY) -m llmops.dashboard
	open dashboard/index.html

serve: trace      ## phục vụ tại http://localhost:$(PORT) — mỗi lần tải trang tự gom vết + dựng lại
	$(PY) -m llmops.dashboard
	@lsof -nP -iTCP:$(PORT) -sTCP:LISTEN -t | xargs kill 2>/dev/null || true
	@echo "→ http://localhost:$(PORT)"
	@$(PY) -m llmops.dashboard_server $(PORT)

eval:             ## chạy bộ đề máy
	$(PY) -m pytest evals/deterministic -q

learn:              ## chưng cất vòng học: lessons.md + vết → kho instinct, rồi xem kho
	$(PY) -m llmops.learning_loop --distill

night:              ## ca đêm tất định: gom vết + chấm → chưng vòng học → lint toàn vault → gieo dấu chuẩn → báo cáo sáng
	$(PY) -m llmops.night_shift

adjacency:          ## bảng lân cận wikilink: đếm mồ côi + cô lập hai chiều (thêm AROUND="tên file" để tra một file)
	$(PY) -m llmops.wikilink_adjacency $(if $(AROUND),--around "$(AROUND)",)

standard:        ## sổ dấu chuẩn: báo file lệch bộ chuẩn hiện hành (SEED=1 để nhận file mới vào sổ)
	$(PY) -m llmops.standard_ledger $(if $(SEED),--seed,)

night-schedule:         ## cài lịch ca đêm 02:17 + chạy bù lúc đăng nhập (launchd user agent)
	sed -e 's|__REPO__|$(CURDIR)|g' -e 's|__HOME__|$(HOME)|g' workflows/com.qnos.night-shift.plist > ~/Library/LaunchAgents/com.qnos.night-shift.plist
	launchctl bootout gui/$$(id -u)/com.qnos.night-shift 2>/dev/null || true
	launchctl bootstrap gui/$$(id -u) ~/Library/LaunchAgents/com.qnos.night-shift.plist
	@echo "✓ lịch ca đêm đã cài (02:17 hằng ngày + chạy bù lúc đăng nhập)"

smoke:            ## chạy thật mọi điểm vào CLI của llmops (bắt lỗi bộ đề không phủ, vd tên bị che khuất)
	@set -e; for m in llmops.turn_traces llmops.wikilink_adjacency llmops.standard_ledger llmops.blind_spots; do \
	  printf '%-32s' "$$m"; $(PY) -m $$m >/dev/null 2>&1 && echo OK || { echo LỖI; exit 1; }; done
	@printf '%-32s' "llmops.learning_loop --show"; $(PY) -m llmops.learning_loop --show >/dev/null 2>&1 && echo OK || { echo LỖI; exit 1; }
	@echo "✓ mọi điểm vào CLI chạy được"

install:          ## vật hóa hook lint vào vault .claude/settings.json (merge, idempotent)
	$(PY) -m install.install

uninstall:        ## gỡ hook lint khỏi vault
	$(PY) -m install.install --remove

git-hooks:        ## cài pre-commit chạy bộ đề (chặn commit đỏ)
	cp workflows/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
	@echo "✓ pre-commit đã cài"

handbook:         ## sinh cẩm nang từ mã vào dashboard/handbook.html (OPEN=1 để mở trong trình duyệt)
	$(PY) tools/gen_handbook.py
	$(if $(OPEN),open dashboard/handbook.html,)

release:  ## bộ đề xanh + Giám đốc xác nhận → vật hóa bản mới vào vault (YES=1 khi đã duyệt trước), rồi sinh lại cẩm nang
	$(PY) -m install.release $(if $(YES),--yes,)
	$(PY) tools/gen_handbook.py

.PHONY: trace dashboard serve eval smoke install uninstall release handbook git-hooks learn night night-schedule adjacency standard
