"""Đề giám khảo smoke — gọi model THẬT qua claude -p, người chạy tự đọc kết quả.

Lấy lượt mới nhất có ghi file trong traces/turn-traces.jsonl, chấm 2 mục hợp đồng,
in đề bài rút gọn + điểm trả về. Không ghi cache (chạy khô để người thẩm định).

Chạy: python3 -m evals.judged.smoke_cold_read_judge
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import cold_read_judge
from llmops.config import TRACE_FILE


def main() -> None:
    turns = None
    for line in open(TRACE_FILE, encoding="utf-8"):
        r = json.loads(line)
        if cold_read_judge.needs_scoring(r):
            turns = r
    if not turns:
        print("Không có lượt nào ghi file trong kho vết — chạy make trace trước.")
        return
    print(f"Lượt đem chấm: phiên {turns['session']} · lượt {turns['seq']} · ghi {turns['wrote']}")
    de = cold_read_judge.prompt_of(turns)
    print("\n--- đề bài (300 ký tự đầu) ---\n" + de[:300] + "…\n")
    out = cold_read_judge._call_llm(cold_read_judge.DEFAULT_MODEL, de)
    print("--- model trả về ---\n" + (out or "(không có output)"))
    print("\n--- bóc điểm ---")
    print(json.dumps(cold_read_judge.parse_verdict(out or ""), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
