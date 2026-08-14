"""Vòng học instinct — hai kênh nhập, một kho, một cửa ra.

Instinct = một bài học nguyên tử kèm điểm tin cậy 0–1. Kho sống ở
`~/.config/qnos/instincts/instinct-store.jsonl` — NGOÀI repo, cùng chỗ với secret:
kho là vết học chưng từ phiên thật của một người, không phải mã nguồn dùng chung.
Mẫu định dạng để đọc: `instincts/instinct-store.sample.jsonl` trong repo.

Hai kênh nhập:
  - **tay** — chưng cất từ sổ bài học `QN OS/tasks/lessons.md` (mục "Luật rút ra"
    đã qua Giám đốc xác nhận) → tin cậy 0.9 ngay từ đầu.
  - **transcript** — llmops.distill_transcript đọc bản ghi phiên, đề xuất bài học
    ứng viên tin cậy thấp; người duyệt mới bồi lên.

KHÔNG có kênh chưng từ vi phạm luật tra-trước-viết. Cổng đó chỉ biết một loại
sự việc — "ghi vào vùng X mà chưa đọc nguồn Y" — nên bài học chưng ra bao giờ
cũng là bản chép lại của chính dòng luật đang bị vi phạm, mà dòng luật đó đã
có hiệu lực và đã có máy chấm. Bản chép lại không dạy thêm gì, lại chiếm suất
nạp đầu phiên. Luật bị vi phạm lặp là tín hiệu cho NGƯỜI ("cơ chế chưa ăn"),
không phải bài học cho model → đi vào mục "Cờ đỏ cần Giám đốc" của báo cáo
ca đêm (`llmops/night_shift.py`).

Một cửa ra: instinct tin cậy ≥ 0.7 được hook SessionStart nạp vào đầu phiên
(tối đa 6). Bài học gắn với một thư mục cụ thể thì KHÔNG sống ở đây — thăng cấp
vào file luật vùng `rules/area/<vùng>.md` để chỉ nạp khi phiên chạm thư mục đó;
kho này chỉ giữ bài học không thuộc thư mục nào. Cụm instinct đủ dày được lệnh
--suggest gợi ý nâng thành skill; MỌI vật hóa đi qua release gate.

Chạy:  python3 -m llmops.learning_loop --distill   # chưng cả hai kênh vào kho
       python3 -m llmops.learning_loop --show          # xem kho theo tin cậy
       python3 -m llmops.learning_loop --disable <id> --reason "..."  # tắt một instinct sai
       python3 -m llmops.learning_loop --suggest      # gom cụm gợi ý nâng thành skill
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from llmops.config import INSTINCT_STORE, VAULT_QN_OS

STORE_FILE = INSTINCT_STORE
LESSONS_FILE = VAULT_QN_OS / "tasks" / "lessons.md"

CONFIDENCE_MANUAL = 0.9          # bài học tay đã qua Giám đốc xác nhận
INJECT_THRESHOLD = 0.7
INJECT_CAP = 6
MAX_CONTENT = 400                # trần độ dài một instinct trong kho


def _id(content: str) -> str:
    chuan = " ".join(content.lower().split())
    return hashlib.sha1(chuan.encode("utf-8")).hexdigest()[:8]


def cut_at_sentence(s: str, limit: int = MAX_CONTENT) -> str:
    """Cắt chuỗi về dưới `limit` mà không để lại câu cụt hay từ cụt.

    Instinct được tiêm nguyên văn vào đầu phiên, nên một bản cắt cứng giữa từ
    biến lời dặn thành câu vô nghĩa. Ưu tiên cắt ở dấu kết câu cuối cùng nằm
    trong ngưỡng; không có dấu nào ở nửa sau thì lùi về ranh giới từ và đánh
    dấu `…` để người đọc biết bản này còn thiếu đuôi.
    """
    if len(s) <= limit:
        return s
    dau = s[:limit]
    ket_cau = max(dau.rfind(d) for d in ".?!")
    if ket_cau >= limit // 2:
        goi = dau[:ket_cau + 1]
        # Số thứ tự của mục kế tiếp («… 2.») cũng khớp dấu kết câu — bỏ đuôi cụt đó.
        gon = re.sub(r"\s+\d{1,2}\.$", "", goi)
        return gon if len(gon) >= limit // 2 else goi
    khoang_trang = dau.rfind(" ")
    return (dau[:khoang_trang] if khoang_trang > 0 else dau).rstrip() + "…"


# ---------------------------------------------------------------- kênh TAY

def distill_from_lessons(text: str) -> list[dict]:
    """Bóc mục «Luật rút ra» của từng bài trong sổ tay thành instinct ứng viên.
    Hàm thuần trên chuỗi — bộ đề máy kiểm được."""
    ra = []
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        first_line = part.splitlines()[0].strip()
        m = re.search(r"\*\*Luật rút ra:\*\*\s*(.+?)(?=\n- \*\*|\n## |\Z)",
                      part, re.DOTALL)
        if not m:
            continue
        content = cut_at_sentence(" ".join(m.group(1).split()))
        ra.append({"id": _id(content), "content": content, "source": "manual",
                   "confidence": CONFIDENCE_MANUAL, "status": "alive",
                   "trace": f"tasks/lessons.md — mục «{first_line[:80]}»"})
    return ra


# ---------------------------------------------------------------- kho

def read_store() -> list[dict]:
    if not STORE_FILE.exists():
        return []
    return [json.loads(x) for x in STORE_FILE.read_text(encoding="utf-8").splitlines() if x.strip()]


def write_store(store: list[dict]) -> None:
    STORE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STORE_FILE.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in store),
                        encoding="utf-8")


def add_to_store(store: list[dict], candidates: list[dict]) -> tuple[list[dict], int, int]:
    """Trộn ứng viên vào kho: id mới thì thêm; id có rồi thì cập nhật tin cậy
    (lấy mức cao hơn) — trạng thái tắt do người đặt thì GIỮ, máy không bật lại.

    Mã băm tính trên nội dung, nên sửa một chữ trong sổ bài học là ra id khác và
    bài vừa bị tắt sẽ vào lại kho ở trạng thái sống. Chặn bằng cách kế thừa
    trạng thái tắt theo `trace`: cùng một mục trong sổ thì cùng một quyết định.
    Kế thừa mang theo cả lý do và thời điểm tắt — một dòng «off» không giải
    thích được là một quyết định không truy lại được."""
    by_id = {i["id"]: i for i in store}
    da_tat = {i["trace"]: i for i in store if i.get("status") == "off" and i.get("trace")}
    added = updated = 0
    for uv in candidates:
        cu = by_id.get(uv["id"])
        if cu is None:
            uv = {**uv, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            nguoi_tat = da_tat.get(uv.get("trace"))
            if nguoi_tat:
                uv["status"] = "off"
                uv["off_at"] = nguoi_tat.get("off_at", "")
                uv["off_reason"] = nguoi_tat.get("off_reason", "")
            by_id[uv["id"]] = uv
            added += 1
        elif uv["confidence"] > cu["confidence"]:
            cu["confidence"] = uv["confidence"]
            cu["trace"] = uv["trace"]
            updated += 1
    return list(by_id.values()), added, updated


def disable(store: list[dict], instinct_id: str, reason: str,
            now: datetime | None = None) -> tuple[list[dict], int]:
    """Tắt một instinct — trả về kho đã sửa và số dòng bị tắt.

    Tắt là quyết định của người, và quyết định phải tự giải thích được: không
    ghi lý do thì vài tháng sau không ai biết bài này bị tắt vì sai, vì trùng
    bài khác, hay vì đã thăng lên file luật vùng. Nên hàm từ chối lý do trống.

    Kho được sửa tại chỗ như mọi cửa khác của module này; bản trả về là cùng
    một danh sách, trả ra để người gọi ghi thẳng xuống file.
    """
    if not reason or not reason.strip():
        raise ValueError("disable đòi lý do: tắt một instinct là quyết định của "
                         "người, không cho quyết định trống")
    now = now or datetime.now(timezone.utc)
    n = 0
    for i in store:
        if i["id"] == instinct_id:
            i["status"] = "off"
            i["off_at"] = now.isoformat(timespec="seconds")
            i["off_reason"] = reason.strip()
            n += 1
    return store, n


def pick_to_inject(store: list[dict], threshold: float = INJECT_THRESHOLD,
              cap: int = INJECT_CAP) -> list[dict]:
    """Instinct được tiêm đầu phiên: sống, tin cậy đạt ngưỡng, lấy tối đa `tran`."""
    song = [i for i in store if i.get("status") == "alive" and i.get("confidence", 0) >= threshold]
    song.sort(key=lambda i: -i["confidence"])
    return song[:cap]


# ---------------------------------------------------------------- cửa ra phụ

_STOPWORDS = {"khi", "một", "các", "cho", "trong", "phải", "trước", "after", "với",
              "của", "vào", "thì", "được", "không", "hay", "rồi", "mới", "này"}


def suggest_clusters(store: list[dict], cluster_threshold: int = 3) -> list[list[dict]]:
    """Gom instinct sống theo từ khóa chung (≥2 từ nội dung trùng); cụm đủ dày
    là ứng viên nâng thành skill — chỉ GỢI Ý, người quyết, cửa ra qua release gate."""
    song = [i for i in store if i.get("status") == "alive"]
    tu = {i["id"]: {w for w in re.findall(r"[a-zà-ỹ0-9\-]{3,}", i["content"].lower())
                    if w not in _STOPWORDS} for i in song}
    cluster: list[list[dict]] = []
    ranked: set[str] = set()
    for i in song:
        if i["id"] in ranked:
            continue
        group = [i]
        for j in song:
            if j["id"] != i["id"] and j["id"] not in ranked \
                    and len(tu[i["id"]] & tu[j["id"]]) >= 2:
                group.append(j)
        if len(group) >= cluster_threshold:
            cluster.append(group)
            ranked.update(x["id"] for x in group)
    return cluster


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--distill", action="store_true")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--disable", metavar="ID")
    ap.add_argument("--reason", metavar="LÝ DO",
                    help="vì sao tắt instinct này — bắt buộc đi cùng --disable")
    ap.add_argument("--suggest", action="store_true")
    args = ap.parse_args()
    store = read_store()

    if args.distill:
        uv = []
        if LESSONS_FILE.exists():
            uv += distill_from_lessons(LESSONS_FILE.read_text(encoding="utf-8"))
        store, added, updated = add_to_store(store, uv)
        write_store(store)
        print(f"✓ chưng cất: {added} instinct mới · {updated} bồi tin cậy · kho {len(store)} dòng")

    if args.disable:
        if not args.reason or not args.reason.strip():
            ap.error("--disable đòi --reason: tắt một bài học phải nói rõ vì sao")
        store, n = disable(store, args.disable, args.reason)
        if not n:
            ap.error(f"không có instinct nào mang id {args.disable}")
        write_store(store)
        for i in store:
            if i["id"] == args.disable:
                print(f"✓ đã tắt {i['id']} ({i['off_reason']}): {i['content'][:70]}")

    if args.show or args.distill or args.disable:
        injected = {i["id"] for i in pick_to_inject(store)}
        for i in sorted(store, key=lambda x: -x.get("confidence", 0)):
            marker = "➤" if i["id"] in injected else ("·" if i["status"] == "alive" else "✗")
            print(f' {marker} {i["id"]} {i["confidence"]:.2f} [{i["source"]}] {i["content"][:90]}')
        print(f"(➤ = sẽ tiêm đầu phiên: tin cậy ≥ {INJECT_THRESHOLD}, tối đa {INJECT_CAP})")

    if args.suggest:
        cluster = suggest_clusters(store)
        if not cluster:
            print("Chưa cụm nào đủ dày (≥3 instinct chung chủ đề) để nâng thành skill.")
        for k, group in enumerate(cluster, 1):
            print(f"Cụm {k} — ứng viên nâng thành skill (qua release gate):")
            for i in group:
                print(f"   {i['id']} {i['content'][:90]}")


if __name__ == "__main__":
    main()
