PY = python3

trace:            ## gom vết 7 ngày gần nhất + chấm 3 phép kiểm
	$(PY) -m llmops.collector --days 7

dashboard: trace  ## sinh dashboard rồi mở trong trình duyệt
	$(PY) -m llmops.dashboard
	open dashboard/index.html

eval:             ## chạy bộ đề máy
	$(PY) -m pytest evals/deterministic -q

install:          ## vật hóa hook/agent/skill vào vault (Đợt 2)
	@echo "Đợt 2 — bộ vật hóa chưa build"

release:          ## bộ đề xanh + Giám đốc duyệt rồi mới vật hóa bản mới (Đợt 3)
	@echo "Đợt 3 — release gate chưa build"

.PHONY: trace dashboard eval install release
