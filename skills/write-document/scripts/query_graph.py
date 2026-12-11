#!/usr/bin/env python3
"""Hai câu hỏi write-document gửi vào đồ thị Neo4j của máy Giám đốc.

  past-documents --type <loại> --reader <người đọc>
      -> các văn bản cùng loại gửi cùng người đọc: mạch kể đã dùng, kết quả, câu người duyệt hỏi lại
  evidence --dossier <thư mục hồ sơ>
      -> việc, vướng mắc, hệ thống, phòng liên quan tới từng luận điểm, và bằng chứng kỳ trước

Ở đợt 1 cả hai câu hỏi trả danh sách rỗng: nhãn MemoryDocument và script nạp hồ sơ
vào Neo4j thuộc đợt 2 của ticket thiết kế. Pipeline phải chạy được khi Neo4j tắt,
nên danh sách rỗng là kết quả hợp lệ ở mọi đợt và mã thoát luôn là 0.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence as evidence_mod  # noqa: E402

GRAPH_ENABLED = False


def past_documents(type_key: str, reader: str) -> list[dict]:
    if not GRAPH_ENABLED:
        return []
    raise NotImplementedError("Câu hỏi vào đồ thị ngữ cảnh thuộc đợt 2.")


def evidence_candidates(claims: list[str]) -> list[dict]:
    if not GRAPH_ENABLED:
        return []
    raise NotImplementedError("Câu hỏi vào đồ thị tri thức thuộc đợt 2.")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("past-documents")
    a.add_argument("--type", dest="type_key", required=True)
    a.add_argument("--reader", required=True)
    a.add_argument("--run")
    b = sub.add_parser("evidence")
    b.add_argument("--dossier", required=True)
    b.add_argument("--run")
    args = p.parse_args(argv)
    if args.cmd == "past-documents":
        result = past_documents(args.type_key, args.reader)
    else:
        try:
            goal = (Path(args.dossier) / "goal.md").read_text(encoding="utf-8")
        except OSError as exc:
            print(f"Không đọc được goal.md ({exc.strerror}); trả danh sách rỗng.", file=sys.stderr)
            goal = ""
        result = evidence_candidates(list(evidence_mod.goal_claims(goal).values()))
    if not GRAPH_ENABLED:
        print("Đồ thị chưa bật cho write-document (đợt 2); trả danh sách rỗng.", file=sys.stderr)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
