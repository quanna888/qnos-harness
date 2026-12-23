PY = python3

jobs:             ## gom hồ sơ việc từ transcript 14 ngày gần nhất, gắn tín hiệu và kết luận (không gọi model)
	$(PY) -m llmops.jobs && $(PY) -m llmops.signals

sheet:            ## dựng lại trang phiếu tuần trong vault từ các sổ hiện có
	$(PY) -m llmops.weekly_sheet

tables:           ## in năm bảng chạy khi cần: điểm skill, điểm luật, điểm mù, sức khỏe ontology, thang đo trưởng thành
	$(PY) -m llmops.night_shift --tables

eval:             ## chạy bộ đề máy
	$(PY) -m pytest evals/deterministic -q

learn:              ## chưng cất vòng học: lessons.md + vết → kho instinct, rồi xem kho
	$(PY) -m llmops.learning_loop --distill

night:              ## ca đêm: gom hồ sơ việc → tín hiệu → nhóm lỗi → bản sửa; đầu tuần thêm chẩn đoán và trang phiếu tuần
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
	@set -e; for m in llmops.jobs llmops.signals llmops.fixes llmops.weekly_sheet llmops.wikilink_adjacency llmops.standard_ledger llmops.blind_spots; do \
	  printf '%-32s' "$$m"; $(PY) -m $$m >/dev/null 2>&1 && echo OK || { echo LỖI; exit 1; }; done
	@printf '%-32s' "llmops.error_groups --no-llm"; $(PY) -m llmops.error_groups --no-llm >/dev/null 2>&1 && echo OK || { echo LỖI; exit 1; }
	@printf '%-32s' "llmops.diagnosis --dry"; $(PY) -m llmops.diagnosis --dry >/dev/null 2>&1 && echo OK || { echo LỖI; exit 1; }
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

.PHONY: jobs sheet tables eval smoke install uninstall release handbook git-hooks learn night night-schedule adjacency standard
