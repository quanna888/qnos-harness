"""Đề giám khảo smoke — gọi model THẬT qua claude -p, người chạy tự đọc kết quả.

Lấy lượt mới nhất có ghi file trong traces/luot-viec.jsonl, chấm 2 mục hợp đồng,
in đề bài rút gọn + điểm trả về. Không ghi cache (chạy khô để người thẩm định).

Chạy: python3 -m evals.judged.smoke_giam_khao
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import giam_khao
from llmops.config import TRACE_FILE


def main() -> None:
    luot = None
    for line in open(TRACE_FILE, encoding="utf-8"):
        r = json.loads(line)
        if giam_khao.can_cham(r):
            luot = r
    if not luot:
        print("Không có lượt nào ghi file trong kho vết — chạy make trace trước.")
        return
    print(f"Lượt đem chấm: phiên {luot['phien']} · lượt {luot['stt']} · ghi {luot['ghi']}")
    de = giam_khao.de_bai(luot)
    print("\n--- đề bài (300 ký tự đầu) ---\n" + de[:300] + "…\n")
    out = giam_khao._goi_llm(giam_khao.MODEL_MAC_DINH, de)
    print("--- model trả về ---\n" + (out or "(không có output)"))
    print("\n--- bóc điểm ---")
    print(json.dumps(giam_khao.parse_verdict(out or ""), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
