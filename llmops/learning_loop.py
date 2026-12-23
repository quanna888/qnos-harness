"""Vòng học instinct — hai kênh nhập, một kho, hai cửa nạp.

Instinct = một bài học nguyên tử kèm điểm tin cậy 0–1. Kho sống ở
`~/.config/qnos/instincts/instinct-store.jsonl` — NGOÀI repo, cùng chỗ với secret:
kho là vết học chưng từ phiên thật của một người, không phải mã nguồn dùng chung.
Mẫu định dạng để đọc: `instincts/instinct-store.sample.jsonl` trong repo.

Hai kênh nhập:
  - **tay** — chưng cất từ sổ bài học `QN OS/tasks/lessons.md` (mục "Luật rút ra"
    hoặc "Suy ra" đã qua Giám đốc xác nhận) → tin cậy 0.9 ngay từ đầu.
  - **transcript** — kênh cũ, đã gỡ máy chưng; bài mang nguồn này còn trong kho cho tới khi
    được dọn. Tín hiệu chưa xác nhận không còn thành lời dặn (luật 3 trong llmops/README.md).

Khuôn bản ghi — ticket «Khuôn bài học có từ khóa kích hoạt và nhãn hiệu quả» trong
vault, mượn giao thức phản tỉnh của Harness² (Google Research, arXiv 2610.14224):
  - `content`   lời dặn áp được, nên mở đầu bằng mốc kích hoạt «vừa X thì DỪNG».
  - `cue`       danh sách từ khóa kích hoạt. Có thì bài chỉ nạp khi câu lệnh vừa gõ
                chứa một từ trong đó (cửa theo lệnh); rỗng thì nạp đầu phiên.
  - `evidence`  ca thật đứng sau bài học (mục «Lỗi» / «Chuyện xảy ra» của sổ).
  - `verdict`   bài học nạp rồi có đổi hành vi không: `confounded` (mặc định — một ca,
                chưa có đối chứng) · `helped` · `no_effect` · `hurt`. Hai nhãn cuối rời
                mọi cửa nạp và lên cờ đỏ ca đêm: lời dặn không ăn thì cần cơ chế,
                không phải dặn lại. Máy chỉ tự đặt `no_effect` (từ dòng «TÁI PHẠM»
                trong sổ); `helped` và `hurt` là của người.
  Bản ghi cũ thiếu trường được bù mặc định lúc đọc — kho không cần chuyển đổi.

KHÔNG có kênh chưng từ vi phạm luật tra-trước-viết. Cổng đó chỉ biết một loại
sự việc — "ghi vào vùng X mà chưa đọc nguồn Y" — nên bài học chưng ra bao giờ
cũng là bản chép lại của chính dòng luật đang bị vi phạm, mà dòng luật đó đã
có hiệu lực và đã có máy chấm. Bản chép lại không dạy thêm gì, lại chiếm suất
nạp đầu phiên. Luật bị vi phạm lặp là tín hiệu cho NGƯỜI ("cơ chế chưa ăn"),
không phải bài học cho model → đi vào mục "Cờ đỏ cần Giám đốc" của báo cáo
ca đêm (`llmops/night_shift.py`).

Hai cửa nạp, cùng ngưỡng tin cậy ≥ 0.7:
  - đầu phiên — hook SessionStart `load_instincts.py`: bài KHÔNG có cue, tối đa 6.
  - theo lệnh — hook UserPromptSubmit `load_instincts_for_prompt.py`: bài có cue
    khớp câu lệnh vừa gõ, tối đa 3, mỗi bài một lần trong một phiên.
Bài học gắn với một thư mục cụ thể thì KHÔNG sống ở đây — thăng cấp vào file luật
vùng `rules/area/<vùng>.md` để chỉ nạp khi phiên chạm thư mục đó; kho này chỉ giữ
bài học không thuộc thư mục nào. Cụm instinct đủ dày được lệnh --suggest gợi ý nâng
thành skill; MỌI vật hóa đi qua release gate.

Chạy:  python3 -m llmops.learning_loop --distill   # chưng sổ vào kho; không có bài mới là kết quả hợp lệ
       python3 -m llmops.learning_loop --show          # xem kho theo tin cậy, kèm cửa nạp và nhãn
       python3 -m llmops.learning_loop --disable <id> --reason "..."   # tắt một instinct sai
       python3 -m llmops.learning_loop --verdict <id> <nhãn> --note "..."  # đặt nhãn hiệu quả
       python3 -m llmops.learning_loop --suggest      # gom cụm gợi ý nâng thành skill
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from llmops.config import INSTINCT_STORE, VAULT_QN_OS

STORE_FILE = INSTINCT_STORE
LESSONS_FILE = VAULT_QN_OS / "tasks" / "lessons.md"

CONFIDENCE_MANUAL = 0.9          # bài học tay đã qua Giám đốc xác nhận
INJECT_THRESHOLD = 0.7
INJECT_CAP = 6                   # cửa đầu phiên
PROMPT_INJECT_CAP = 3            # cửa theo lệnh
MAX_CONTENT = 400                # trần độ dài một instinct trong kho
MAX_EVIDENCE = 300               # trần độ dài trường bằng chứng

VERDICTS = ("helped", "hurt", "no_effect", "confounded")
VERDICT_DEFAULT = "confounded"
VERDICTS_NOT_INJECTED = ("hurt", "no_effect")

# Nhãn in đậm trong sổ → trường của bản ghi. Thứ tự trong tuple = ưu tiên khi một
# mục có nhiều nhãn. Nhãn được phép mang đuôi trong ngoặc: «Suy ra (mốc kích hoạt)».
CONTENT_LABELS = ("Luật rút ra", "Suy ra")
EVIDENCE_LABELS = ("Lỗi", "Chuyện xảy ra", "Bối cảnh")
CUE_LABEL = "Từ khóa kích hoạt"
# Hai dòng của vòng học sáu bước: bài học thuộc nhóm công việc nào, và phải sửa vào
# cấu phần nào của harness (skill, luật, memory, hook, script, bộ bài kiểm tra…).
# Bản đồ nhóm công việc: `QN OS/tasks/vong-hoc-sau-buoc/assets/nhom-cong-viec.md`.
WORK_GROUP_LABEL = "Nhóm công việc"
LESSON_CHECK_LABEL = "Phép kiểm"
FIX_TARGET_LABEL = "Cấu phần phải sửa"
_REPEAT_MARKER = re.compile(r"\*\*TÁI PHẠM", re.IGNORECASE)
_CUE_SEPARATORS = re.compile(r"[·;,\n]")


def _id(content: str) -> str:
    chuan = " ".join(content.lower().split())
    return hashlib.sha1(chuan.encode("utf-8")).hexdigest()[:8]


def _norm(s: str) -> str:
    """Chữ thường, một khoảng trắng, NFC — hai phía so khớp cùng đi qua đây."""
    return unicodedata.normalize("NFC", " ".join(s.lower().split()))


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

def _field(part: str, labels: tuple[str, ...]) -> str:
    """Nội dung của nhãn in đậm đầu tiên khớp trong một mục sổ; không có thì chuỗi rỗng."""
    for label in labels:
        m = re.search(rf"\*\*{re.escape(label)}(?:\s*\([^)]*\))?:\*\*\s*(.+?)(?=\n- \*\*|\n## |\Z)",
                      part, re.DOTALL)
        if m:
            return " ".join(m.group(1).split())
    return ""


def parse_cue(raw: str) -> list[str]:
    """«slide · deck · báo cáo TGĐ» → ["slide", "deck", "báo cáo tgđ"]: chữ thường,
    bỏ trùng, giữ thứ tự. Dấu phân cách: chấm giữa, chấm phẩy, phẩy, xuống dòng."""
    seen: list[str] = []
    for tok in _CUE_SEPARATORS.split(raw or ""):
        t = _norm(tok).strip("`\"'«» ")
        if t and t not in seen:
            seen.append(t)
    return seen


def distill_from_lessons(text: str) -> list[dict]:
    """Bóc từng mục của sổ tay thành instinct ứng viên theo khuôn bản ghi.
    Hàm thuần trên chuỗi — bộ đề máy kiểm được. Mục không có lời dặn thì bỏ."""
    ra = []
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        first_line = part.splitlines()[0].strip()
        loi_dan = _field(part, CONTENT_LABELS)
        if not loi_dan:
            continue
        content = cut_at_sentence(loi_dan)
        ra.append({"id": _id(content), "content": content, "source": "manual",
                   "confidence": CONFIDENCE_MANUAL, "status": "alive",
                   "trace": f"tasks/lessons.md — mục «{first_line[:80]}»",
                   "cue": parse_cue(_field(part, (CUE_LABEL,))),
                   "evidence": cut_at_sentence(_field(part, EVIDENCE_LABELS), MAX_EVIDENCE),
                   "work_group": _field(part, (WORK_GROUP_LABEL,)),
                   "fix_target": _field(part, (FIX_TARGET_LABEL,)),
                   "lesson_check": _field(part, (LESSON_CHECK_LABEL,)).strip(),
                   "verdict": "no_effect" if _REPEAT_MARKER.search(part) else VERDICT_DEFAULT})
    return ra


# ---------------------------------------------------------------- kho

def normalize_instinct(i: dict) -> dict:
    """Bù trường mặc định cho bản ghi thiếu khuôn — trả bản mới, không sửa bản vào."""
    out = {**i}
    cue = out.get("cue") or []
    out["cue"] = parse_cue(cue) if isinstance(cue, str) else [str(c) for c in cue]
    out["evidence"] = out.get("evidence") or ""
    out["work_group"] = out.get("work_group") or ""
    out["fix_target"] = out.get("fix_target") or ""
    if out.get("verdict") not in VERDICTS:
        out["verdict"] = VERDICT_DEFAULT
    return out


def read_store() -> list[dict]:
    if not STORE_FILE.exists():
        return []
    return [normalize_instinct(json.loads(x))
            for x in STORE_FILE.read_text(encoding="utf-8").splitlines() if x.strip()]


def write_store(store: list[dict]) -> None:
    STORE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STORE_FILE.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in store),
                        encoding="utf-8")


def _merge_fields(cu: dict, uv: dict) -> dict:
    """Bổ sung trường khuôn cho bản ghi đã có, trả bản mới.

    `cue` và `evidence` theo sổ (ứng viên có khóa thì sổ thắng — sổ là nơi người
    sửa hai trường này). `verdict` từ sổ chỉ áp khi chưa có người đặt (không có
    `verdict_at`) và khác mặc định; nhãn người đặt thì máy không ghi đè."""
    out = {**cu}
    for key in ("cue", "evidence", "work_group", "fix_target", "lesson_check"):
        if key in uv and uv[key]:
            out[key] = list(uv[key]) if key == "cue" else uv[key]
    if not out.get("verdict_at") and uv.get("verdict", VERDICT_DEFAULT) != VERDICT_DEFAULT:
        out["verdict"] = uv["verdict"]
        out["verdict_note"] = uv.get("verdict_note") or "máy đặt từ dòng TÁI PHẠM trong sổ bài học"
    return out


def add_to_store(store: list[dict], candidates: list[dict]) -> tuple[list[dict], int, int]:
    """Trộn ứng viên vào kho: id mới thì thêm; id có rồi thì cập nhật tin cậy
    (lấy mức cao hơn) và bổ sung trường khuôn — trạng thái tắt do người đặt thì
    GIỮ, máy không bật lại.

    Mã băm tính trên nội dung, nên sửa một chữ trong sổ bài học là ra id khác và
    bài vừa bị tắt sẽ vào lại kho ở trạng thái sống. Chặn bằng cách kế thừa
    trạng thái tắt theo `trace`: cùng một mục trong sổ thì cùng một quyết định.
    Kế thừa mang theo cả lý do và thời điểm tắt — một dòng «off» không giải
    thích được là một quyết định không truy lại được.

    Chỉ kế thừa khi mục đó không còn bản nào sống: còn bản sống nghĩa là sau
    lần tắt, sổ đã được sửa và bản mới là quyết định mới nhất.

    Sửa sổ sinh bản mới thì mọi bản cũ cùng `trace` rời kho với trạng thái
    «superseded» (máy đặt, không phải người tắt), để hai lời dặn của cùng một
    mục không cùng sống và trạng thái này không bao giờ truyền sang bản sau."""
    by_id = {i["id"]: i for i in store}
    con_song = {i["trace"] for i in store if i.get("status") == "alive" and i.get("trace")}
    da_tat = {i["trace"]: i for i in store if i.get("status") == "off" and i.get("trace")
              and i["trace"] not in con_song}
    added = updated = 0
    for uv in candidates:
        cu = by_id.get(uv["id"])
        if cu is None:
            uv = normalize_instinct({**uv, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
            nguoi_tat = da_tat.get(uv.get("trace"))
            if nguoi_tat:
                uv["status"] = "off"
                uv["off_at"] = nguoi_tat.get("off_at", "")
                uv["off_reason"] = nguoi_tat.get("off_reason", "")
            by_id[uv["id"]] = uv
            added += 1
        else:
            merged = _merge_fields(cu, uv)
            if uv["confidence"] > cu["confidence"]:
                merged["confidence"] = uv["confidence"]
                merged["trace"] = uv["trace"]
                updated += 1
            by_id[uv["id"]] = merged
    _retire_superseded(by_id, candidates)
    return list(by_id.values()), added, updated


def _retire_superseded(by_id: dict, candidates: list[dict]) -> None:
    """Bản cũ cùng mục sổ (cùng `trace`, cùng nguồn) mà không còn trong lượt
    chưng này thì chuyển sang «superseded», trỏ sang bản thay nó."""
    moi_theo_vet: dict[tuple, list[str]] = {}
    for uv in candidates:
        if uv.get("trace"):
            moi_theo_vet.setdefault((uv["trace"], uv.get("source")), []).append(uv["id"])
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for iid, i in list(by_id.items()):
        moi = moi_theo_vet.get((i.get("trace"), i.get("source")))
        if not moi or iid in moi or i.get("status") not in ("alive", "off"):
            continue
        by_id[iid] = {**i, "status": "superseded", "superseded_at": now,
                      "superseded_by": moi[0]}


LESSONS_TRACE_PREFIX = "tasks/lessons.md — mục «"


def retire_removed(store: list[dict], candidates: list[dict]) -> tuple[list[dict], int]:
    """Bài đang sống chưng từ một mục sổ đã bị xóa thì chuyển sang «removed».

    Chỉ xét bài nguồn sổ bài học (`trace` bắt đầu bằng tiền tố mục sổ); bài
    từ vết phiên và bài người đã tắt giữ nguyên. Lượt chưng không có ứng viên
    nào (sổ rỗng hoặc đọc hỏng) thì không rút bài nào, để không xóa sạch kho."""
    if not candidates:
        return store, 0
    con = {c.get("trace") for c in candidates}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ra, n = [], 0
    for i in store:
        if (i.get("status") == "alive" and i.get("source") == "manual"
                and str(i.get("trace", "")).startswith(LESSONS_TRACE_PREFIX)
                and i["trace"] not in con):
            i = {**i, "status": "removed", "removed_at": now}
            n += 1
        ra.append(i)
    return ra, n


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


def set_verdict(store: list[dict], instinct_id: str, verdict: str, note: str,
                now: datetime | None = None) -> tuple[list[dict], int]:
    """Người đặt nhãn hiệu quả cho một instinct — trả KHO MỚI và số dòng đổi; kho
    vào không bị sửa, nên lệnh bị từ chối thì không có gì đổi.

    Nhãn phải thuộc bộ đóng và phải kèm lý do: một nhãn không giải thích được là
    một quyết định không ai kiểm lại được (cùng lý do với `disable`)."""
    if verdict not in VERDICTS:
        raise ValueError(f"nhãn {verdict!r} không thuộc bộ {VERDICTS}")
    if not note or not note.strip():
        raise ValueError("set_verdict đòi lý do: đặt nhãn hiệu quả là quyết định của người")
    now = now or datetime.now(timezone.utc)
    out, n = [], 0
    for i in store:
        if i["id"] == instinct_id:
            out.append({**i, "verdict": verdict, "verdict_at": now.isoformat(timespec="seconds"),
                        "verdict_note": note.strip()})
            n += 1
        else:
            out.append(i)
    return out, n


# ---------------------------------------------------------------- hai cửa nạp

def eligible(store: list[dict], threshold: float = INJECT_THRESHOLD) -> list[dict]:
    """Bài còn quyền được nạp: sống, đạt ngưỡng tin cậy, nhãn hiệu quả chưa bị loại."""
    return [i for i in store
            if i.get("status") == "alive" and i.get("confidence", 0) >= threshold
            and i.get("verdict", VERDICT_DEFAULT) not in VERDICTS_NOT_INJECTED]


def pick_to_inject(store: list[dict], threshold: float = INJECT_THRESHOLD,
                   cap: int = INJECT_CAP, last_injected: dict | None = None) -> list[dict]:
    """Cửa đầu phiên: bài đủ quyền và KHÔNG có từ khóa kích hoạt, tối đa `cap`.
    Bài có từ khóa chờ ở cửa theo lệnh — không chiếm chỗ đầu phiên.

    Thứ tự chọn, xoay vòng theo sổ lần nạp `last_injected` (mã bài → lúc nạp gần nhất):
      1. bài Giám đốc đã chấm `helped` đứng trước, vì có ích là đã được kiểm;
      2. bài chưa từng được nạp, rồi bài được nạp lâu nhất, đứng trước bài vừa nạp;
      3. cùng mốc thì điểm tin cậy cao hơn trước, rồi bài vào kho sớm hơn trước.
    Trước khi có bước 2, mọi bài tay cùng điểm 0,9 nên sáu bài vào kho sớm nhất giữ
    sáu chỗ mãi và mười bài khác chưa từng tới phiên nào (đo ngày 13/11/2026)."""
    last = last_injected or {}
    song = [i for i in eligible(store, threshold) if not i.get("cue")]
    song.sort(key=lambda i: (i.get("verdict") != "helped", last.get(i["id"], ""),
                             -i.get("confidence", 0), i.get("at", "")))
    return song[:cap]


SESSION_LEDGER = STORE_FILE.parent / "session-injected.json"
SESSION_KEEP_DAYS = 14             # bộ bài của phiên cũ hơn thì bỏ khỏi sổ


def read_session_ledger(path: Path = SESSION_LEDGER) -> dict:
    """Sổ lần nạp của cửa đầu phiên: `last` (mã bài → lúc nạp gần nhất) và `sessions`
    (mã phiên → lúc nạp và bộ bài đã nạp). Sổ hỏng hoặc chưa có thì coi như rỗng."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return {"last": {}, "sessions": {}}
    if not isinstance(data, dict):
        return {"last": {}, "sessions": {}}
    last = data.get("last") if isinstance(data.get("last"), dict) else {}
    sessions = data.get("sessions") if isinstance(data.get("sessions"), dict) else {}
    return {"last": last, "sessions": sessions}


def _write_session_ledger(path: Path, data: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(path)                   # thay nguyên file: hai phiên mở cùng lúc không làm hỏng sổ
    except OSError:
        pass                                # sổ hỏng không được cản việc mở phiên


def pick_for_session(store: list[dict], session_id: str, source: str,
                     path: Path = SESSION_LEDGER, now: str | None = None) -> list[dict]:
    """Chọn bộ bài cho một phiên và ghi sổ. Mở lại một phiên đã có bộ bài (`resume`)
    thì nạp lại đúng bộ đó, không xoay sang bộ mới, để ngữ cảnh phiên không bị nhồi
    thêm bài khác. Phiên mới thì chọn theo `pick_to_inject` rồi ghi lại lúc nạp."""
    now = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    ledger = read_session_ledger(path)
    by_id = {i["id"]: i for i in eligible(store)}
    old = ledger["sessions"].get(session_id) if session_id else None
    if source == "resume" and isinstance(old, dict):
        picked = [by_id[x] for x in old.get("ids", []) if x in by_id]
        if picked:
            return picked
    picked = pick_to_inject(store, last_injected=ledger["last"])
    if not session_id:
        return picked                      # chạy thử không có mã phiên: không ghi sổ
    last = {**ledger["last"], **{i["id"]: now for i in picked}}
    cutoff = datetime.fromisoformat(now) - timedelta(days=SESSION_KEEP_DAYS)
    sessions = {sid: v for sid, v in ledger["sessions"].items()
                if isinstance(v, dict) and _parse_at(v.get("at")) >= cutoff}
    sessions[session_id] = {"at": now, "ids": [i["id"] for i in picked]}
    _write_session_ledger(path, {"last": last, "sessions": sessions})
    return picked


def _parse_at(value) -> datetime:
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


def match_cue(cue: list[str], prompt: str) -> list[str]:
    """Từ khóa nào của bài nằm trong câu lệnh — so theo NGUYÊN TỪ, không phân biệt hoa
    thường. So chuỗi con thì «ki» bắn trúng «kiểm», «kiến trúc» và bài học về Ki nhân
    viên hiện ở gần như mọi câu lệnh; nguyên từ mới là từ khóa."""
    p = _norm(prompt or "")
    ra = []
    for c in cue:
        cn = _norm(c)
        if cn and re.search(rf"(?<!\w){re.escape(cn)}(?!\w)", p):
            ra.append(c)
    return ra


def pick_for_prompt(store: list[dict], prompt: str, *, exclude: set[str] | frozenset[str] = frozenset(),
                    threshold: float = INJECT_THRESHOLD, cap: int = PROMPT_INJECT_CAP) -> list[dict]:
    """Cửa theo lệnh: bài có từ khóa khớp câu lệnh, chưa nạp trong phiên (`exclude`),
    tối đa `cap`; mỗi bài trả về kèm `matched_cue` để hook nói vì sao nó hiện."""
    if not prompt or not prompt.strip():
        return []
    hits = []
    for i in eligible(store, threshold):
        if i["id"] in exclude or not i.get("cue"):
            continue
        matched = match_cue(i["cue"], prompt)
        if matched:
            hits.append((i, matched))
    hits.sort(key=lambda h: (-h[0]["confidence"], h[0]["id"]))
    return [{**i, "matched_cue": m} for i, m in hits[:cap]]


# ---------------------------------------------------------------- cửa ra phụ

def coverage(store: list[dict]) -> dict:
    """Độ phủ của kho theo cửa nạp và nhãn — để người đọc biết bài nào đi cửa nào."""
    alive = [i for i in store if i.get("status") == "alive"]
    pool = eligible(store)
    return {
        "alive": len(alive),
        "with_cue": sum(1 for i in pool if i.get("cue")),
        "session_start_pool": sum(1 for i in pool if not i.get("cue")),
        "session_start": len(pick_to_inject(store)),
        "with_fix_target": sum(1 for i in alive if i.get("fix_target")),
        "verdicts": {v: sum(1 for i in alive if i.get("verdict", VERDICT_DEFAULT) == v)
                     for v in VERDICTS},
    }


def coverage_lines(store: list[dict]) -> list[str]:
    c = coverage(store)
    v = c["verdicts"]
    return [
        f"kho: {c['alive']} bài sống · {c['with_cue']} có từ khóa kích hoạt (nạp theo lệnh) · "
        f"{c['session_start_pool']} không có từ khóa (cạnh tranh {INJECT_CAP} suất đầu phiên, "
        f"đang nạp {c['session_start']})",
        f"nhãn hiệu quả: confounded {v['confounded']} · helped {v['helped']} · "
        f"no_effect {v['no_effect']} · hurt {v['hurt']}"
        + (" — bài no_effect/hurt đã rời cửa nạp, xem cờ đỏ ca đêm"
           if v["no_effect"] or v["hurt"] else ""),
        f"nơi sửa: {c['with_fix_target']} trên {c['alive']} bài sống đã ghi cấu phần phải sửa; "
        "bài chưa ghi thì mới chỉ là lời dặn",
    ]


LESSON_CHECKS_FILE = Path(__file__).resolve().parents[1] / "gates" / "reply_checks.json"


def known_lesson_checks(path: Path = LESSON_CHECKS_FILE) -> set[str]:
    try:
        return {c["id"] for c in json.loads(path.read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def red_flags(store: list[dict], known_checks: set[str] | None = None) -> list[str]:
    """Bài sống mang nhãn bị loại → cờ đỏ cho Giám đốc: lời dặn không ăn thì cần cơ chế.
    Bài tái phạm (no_effect) đã có phép kiểm đăng ký trong gates/reply_checks.json thì
    cơ chế đã có, hết cờ; mã phép kiểm không có trong sổ đăng ký thì vẫn lên cờ."""
    known = known_lesson_checks() if known_checks is None else known_checks
    ra = []
    for i in store:
        if i.get("status") != "alive":
            continue
        verdict = i.get("verdict", VERDICT_DEFAULT)
        if verdict not in VERDICTS_NOT_INJECTED:
            continue
        ly_do = f" ({i['verdict_note']})" if i.get("verdict_note") else ""
        check = i.get("lesson_check") or ""
        if verdict == "no_effect" and check in known:
            continue
        if verdict == "no_effect" and check:
            ra.append(f"bài học tái phạm trỏ tới phép kiểm {check} không có trong gates/reply_checks.json: "
                      f"{i['id']} «{i['content'][:70]}»")
        elif verdict == "no_effect":
            ra.append(f"bài học đã nạp mà vẫn tái phạm, chưa có phép kiểm — cần cơ chế, không phải lời dặn: "
                      f"{i['id']} «{i['content'][:70]}»{ly_do}")
        else:
            ra.append(f"bài học gây làm sai, đã rời cửa nạp — sửa hoặc tắt hẳn: "
                      f"{i['id']} «{i['content'][:70]}»{ly_do}")
    return ra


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
    ap.add_argument("--verdict", nargs=2, metavar=("ID", "NHÃN"),
                    help=f"đặt nhãn hiệu quả cho một instinct; nhãn thuộc {VERDICTS}")
    ap.add_argument("--note", metavar="LÝ DO",
                    help="vì sao đặt nhãn này — bắt buộc đi cùng --verdict")
    ap.add_argument("--suggest", action="store_true")
    args = ap.parse_args()
    store = read_store()

    if args.distill:
        uv = []
        if LESSONS_FILE.exists():
            uv += distill_from_lessons(LESSONS_FILE.read_text(encoding="utf-8"))
        store, added, updated = add_to_store(store, uv)
        store, removed = retire_removed(store, uv)
        write_store(store)
        if removed:
            print(f"✓ {removed} bài rời kho vì mục sổ của nó đã bị xóa")
        if added == 0:
            print(f"✓ không có bài học mới — kết quả hợp lệ (bài học không có ca thật đứng sau "
                  f"thì không ép ra) · {updated} bồi tin cậy · kho {len(store)} dòng")
        else:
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

    if args.verdict:
        instinct_id, verdict = args.verdict
        if verdict not in VERDICTS:
            ap.error(f"nhãn {verdict!r} không thuộc bộ {VERDICTS}")
        if not args.note or not args.note.strip():
            ap.error("--verdict đòi --note: đặt nhãn hiệu quả phải nói rõ vì sao")
        store, n = set_verdict(store, instinct_id, verdict, args.note)
        if not n:
            ap.error(f"không có instinct nào mang id {instinct_id}")
        write_store(store)
        print(f"✓ đã đặt nhãn {verdict} cho {instinct_id} ({args.note.strip()})")

    if args.show or args.distill or args.disable or args.verdict:
        # ➤ = bộ bài phiên KẾ TIẾP sẽ nhận, tính theo sổ lần nạp hiện tại.
        injected = {i["id"] for i in pick_to_inject(
            store, last_injected=read_session_ledger()["last"])}
        for i in sorted(store, key=lambda x: -x.get("confidence", 0)):
            if i["id"] in injected:
                marker = "➤"
            elif i["status"] != "alive":
                marker = "✗"
            elif i.get("cue"):
                marker = "»"
            else:
                marker = "·"
            duoi = ""
            if i.get("cue"):
                duoi += f" [từ khóa: {' · '.join(i['cue'])}]"
            if i.get("verdict", VERDICT_DEFAULT) != VERDICT_DEFAULT:
                duoi += f" [{i['verdict']}]"
            print(f' {marker} {i["id"]} {i["confidence"]:.2f} [{i["source"]}] {i["content"][:90]}{duoi}')
        print(f"(➤ = phiên kế tiếp nạp đầu phiên, xoay vòng theo lần nạp: tin cậy ≥ {INJECT_THRESHOLD}, tối đa {INJECT_CAP} · "
              f"» = chờ câu lệnh có từ khóa, tối đa {PROMPT_INJECT_CAP} mỗi lượt)")
        for line in coverage_lines(store):
            print(line)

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
