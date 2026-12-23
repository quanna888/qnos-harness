"""Ca đêm tất định — hạng mục 2 ticket Nhịp bảo trì đêm (project Harness vận hành vault).

Chuỗi sáu bước tất định:
  1. gom vết + chấm      python -m llmops.turn_traces --days 7
  2. dựng dashboard      python -m llmops.dashboard  (HTML tươi cho sáng hôm sau)
  3. chưng vòng học      python -m llmops.learning_loop --distill  (hai kênh sẵn có)
  4. lint toàn vault     gates/lint_document.lint trên mọi file (C) ngoài vùng miễn
  5. gieo sổ dấu chuẩn   python -m llmops.standard_ledger --seed  (chỉ nhận file mới)
  6. báo cáo sáng        file máy-sinh vào 01 Journals + marker, kèm mục điểm mù
     và bảng điểm từng skill (llmops/skill_scorecard.py)

Bước 2 dựng ngay sau bước 1 để một bước sau hỏng cũng không làm trang đứng im:
trước đây HTML chỉ sinh khi Giám đốc gõ tay `make dashboard`, nên trang mở bằng
file:// giữ nguyên ảnh chụp cũ dù vết đã tươi.

Ba pha gọi model (recap phiên + giám khảo đọc lạnh trong bước 2, và
llmops.distill_transcript giữa bước 3 và 4) cùng chung công tắc QNOS_NIGHT_LLM=0
để tắt; mỗi pha có trần riêng nên một đêm tốn ít token. Tắt rồi thì bước 2 vẫn
dựng trang, chỉ dùng recap và điểm giám khảo đã có trong cache.

Mục điểm mù của bước 6 do llmops/blind_spots.py sinh — bảy máy dò,
trong đó ba máy cấp kho đọc llmops/wikilink_adjacency.py và llmops/standard_ledger.py,
máy thứ bảy canh lệch phiếu nguồn (frontmatter sources/sources_checked/intent_notes).

Idempotent + chạy bù: marker traces/night-shift-marker.json ghi NGAY khi bắt đầu
(trước việc nặng — chống hai tiến trình chạy trùng); cùng ngày chạy lại → thoát
sớm trừ --force; máy tắt lúc giờ lịch → launchd RunAtLoad chạy lúc đăng nhập,
hook SessionStart chạy bù khi mở phiên Claude — marker cũ hơn hôm nay nên ca
được bù, báo cáo ghi đè theo ngày nên không sinh bản trùng.

Chạy:  python3 -m llmops.night_shift            # ca đêm (bỏ qua nếu hôm nay đã chạy)
       python3 -m llmops.night_shift --force    # ép chạy lại trong cùng ngày
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gates.lint_document import lint
from gates import lint_prose
from llmops.config import (EXEMPT_SEGMENTS, GLOSSARY_FILE, REPO_ROOT, TRACE_FILE,
                           TRACES_DIR, VAULT_QN_OS)

MARKER_FILE = TRACES_DIR / "night-shift-marker.json"
RED_FLAG_CAP = 20          # trần số dòng cờ đỏ trong báo cáo — log đầy đủ ở traces/
TURN_HOURS_CAP = 24       # cờ đỏ lượt chỉ tính trong cửa sổ 24 giờ gần nhất
PROSE_TERM_CAP = 8        # trần số từ hay trúng nhất in ra ở mục soát văn


# ---------------------------------------------------------------- hàm thuần

CHAIN_PER_NIGHT = 5  # số việc bị sửa máy dò chuỗi viết phiếu mỗi đêm; chưa đặt trần chi phí (chốt 14/12/2026)


def should_run(now: datetime, marker: dict | None) -> bool:
    """Hôm nay đã chạy thì thôi — marker hỏng hay thiếu thì coi như chưa chạy."""
    if not isinstance(marker, dict):
        return True
    return marker.get("date") != now.strftime("%Y-%m-%d")


def report_path(now: datetime) -> Path:
    """Đường file báo cáo sáng — cùng khuôn thư mục tháng với Signal Brief."""
    return (VAULT_QN_OS / "01 Journals" / f"{now:%Y} Journals" / f"{now:%m} {now:%B}"
            / f"(C) {now:%Y-%m-%d} — Ca đêm harness.md")


def write_report(now: datetime, steps: dict[str, str], red_flags: list[str],
                 stats: dict, blind_spots: list[str] | None = None,
                 maturity_lines: list[str] | None = None,
                 prose_lines: list[str] | None = None,
                 scorecard_lines: list[str] | None = None,
                 rule_lines: list[str] | None = None,
                 reply_flag_lines: list[str] | None = None,
                 skill_correction_lines: list[str] | None = None,
                 proposal_lines: list[str] | None = None,
                 ontology_lines: list[str] | None = None) -> str:
    """Thân báo cáo sáng — file máy-sinh, hook block-generated-file-edit bảo vệ."""
    step_lines = "\n".join(f"| {item_name} | {kq} |" for item_name, kq in steps.items())
    proposal_block = ("\n" + "\n".join(proposal_lines) + "\n") if proposal_lines else ""
    maturity_block = ("\n## Thang đo trưởng thành harness — kỳ này cạnh kỳ trước\n\n"
                      "Số đếm tất định trên vết, chuỗi điểm ở `traces/maturity-series.jsonl` "
                      "của repo qnos-harness (5 chiều mượn khung Better Harness của Qoder, "
                      "chấm bằng số đếm thay vì giám khảo).\n\n"
                      + "\n".join(maturity_lines) + "\n") if maturity_lines else ""
    scorecard_block = ("\n## Bảng điểm từng skill — đề xuất nâng cấp, đổi quy trình, thay thế, xóa\n\n"
                       "Máy chỉ đề xuất theo bốn luật ở mục \"Tầng tự cải tiến\" của bản thiết kế "
                       "sáu tầng; Giám đốc duyệt trước khi sửa skill. Số liệu đầy đủ ở "
                       "`traces/skill-scorecard.json` của repo qnos-harness.\n\n"
                       + "\n".join(scorecard_lines) + "\n") if scorecard_lines else ""
    rule_block = ("\n## Bảng điểm từng file luật — luật chung nạp nhiều mà ít khi áp\n\n"
                  "Luật chung có nhà ở `rules/user` của repo qnos-harness, phát hành ra "
                  "`~/.claude/rules` bằng `make release`. Máy chỉ đề xuất; Giám đốc duyệt trước "
                  "khi sửa. Số liệu đầy đủ ở `traces/rule-scorecard.json`.\n\n"
                  + "\n".join(rule_lines) + "\n") if rule_lines else ""
    reply_flag_block = (
        "\n## Đoạn khó hiểu trong câu trả lời — hook đọc lại, chỉ đo, không chặn\n\n"
        "Sau mỗi câu trả lời, hook `check_reply.py` cho một model rẻ (Haiku) đọc lại hai lượt, "
        "như một người không theo dõi cuộc trò chuyện. Mỗi lượt chấm một đoạn là **nặng** khi "
        "người đọc không nắm được ý chính của cả đoạn đó, ví dụ câu thiếu chủ ngữ hoặc dùng tên "
        "tự đặt chưa giải nghĩa; chấm **nhẹ** khi vẫn hiểu ý nhưng có chỗ vụng. Hook chỉ ghi "
        "sổ, không bắt viết lại.\n\n"
        "Độ tin của số: Giám đốc đã soát 40 đoạn model chấm nặng, 25 đoạn là lỗi thật và 15 "
        "đoạn là chấm nhầm. Vì vậy chỉ đọc xu hướng giữa các tuần, không coi mỗi con số là số "
        "lỗi thật. Một bản sửa luật hoặc skill viết có tác dụng khi tỉ lệ trên 100 câu trả lời "
        "ở các tuần sau bản sửa thấp hơn các tuần trước. Hook đã đổi cách đọc hai lần: ngày "
        "10/12/2026 bắt đầu gửi kèm câu lệnh của Giám đốc, ngày 11/12/2026 chuyển từ một lượt "
        "đọc sang hai lượt. Số của các tuần trước 11/12/2026 vì thế không so được với số từ "
        "ngày đó trở đi. Sổ đầy đủ ở "
        "`~/.config/qnos/check-reply/log.jsonl`.\n\n"
        + "\n".join(reply_flag_lines) + "\n") if reply_flag_lines else ""
    skill_correction_block = (
        "\n## Việc thật bị Giám đốc sửa, theo skill và theo tuần\n\n"
        "Đây là tín hiệu chính của vòng học từ ngày 17/12/2026: chấm việc thật thay vì chạy lại "
        "bài dựng sẵn. Mỗi ô đếm số việc có dùng skill đó và số việc có ít nhất một câu Giám đốc "
        "sửa câu trả lời. Một bản sửa skill có tác dụng khi tỷ lệ bị sửa ở các tuần sau lần phát "
        "hành thấp hơn các tuần trước. Câu sửa nhận bằng từ khóa nên lẫn câu không chê; một việc "
        "chạy nhiều skill thì câu sửa tính cho mọi skill của việc đó. Hồ sơ từng việc ở "
        "`traces/episodes.jsonl` của repo qnos-harness.\n\n"
        + "\n".join(skill_correction_lines) + "\n") if skill_correction_lines else ""
    ontology_block = (
        "\n## Sức khỏe ontology — điểm mới so với lần đo trước\n\n"
        "Máy kiểm chỉ đọc, không sửa gì. Phần 1 sửa ở ontology, script nạp hoặc bảng Grist; phần 2 sửa "
        "ở nơi nhập liệu hoặc danh mục tên. Danh sách đầy đủ: chạy `check_ontology.py` trong thư mục "
        "`00 Notes/01 Working/neo4j` của vault.\n\n"
        + "\n".join(ontology_lines) + "\n") if ontology_lines else ""
    if red_flags:
        flag_lines = "\n".join(f"- {c}" for c in red_flags[:RED_FLAG_CAP])
        if len(red_flags) > RED_FLAG_CAP:
            flag_lines += f"\n- … còn {len(red_flags) - RED_FLAG_CAP} mục — xem log ca đêm trong traces/ của repo qnos-harness"
    else:
        flag_lines = "SẠCH — không có cờ đỏ nào trong cửa sổ quét."
    blind_spot_lines = ("\n".join(f"- {d}" for d in blind_spots) if blind_spots
               else "SẠCH — bảy máy dò không thấy điểm mù nào.")
    prose_block = ("\n## Soát văn — chế độ đếm\n\n"
                   "Bốn phép kiểm trên chính đoạn văn trả lời (`gates/lint_prose.py`): từ tiếng "
                   "Anh chưa giải nghĩa · mã đứng trơ không kèm tên · gạch ngang dài giữa câu · "
                   "tham chiếu trần. "
                   "Máy chỉ ĐẾM, chưa chặn lượt nào; số dưới đây để nuôi danh sách miễn trừ "
                   "trước khi bật chặn.\n\n"
                   + "\n".join(f"- {d}" for d in prose_lines) + "\n") if prose_lines else ""
    # nhãn hiển thị cho người bằng tiếng Việt; khóa nội bộ giữ tiếng Anh (CLAUDE.md điều 8)
    NHAN_THONG_KE = {"lint_failed_files": "file lint đỏ", "red_flag_turns_24h": "cờ đỏ 24h",
                     "blind_spots": "điểm mù"}
    tk = " · ".join(f"{NHAN_THONG_KE.get(k, k)}={v}" for k, v in stats.items()) or "không có"
    return f"""---
do_not_edit: true
generated_from: qnos-harness/llmops/night_shift.py
objective: "Báo cáo ca đêm harness {now:%Y-%m-%d} — máy sinh: việc đã làm, cờ đỏ cần Giám đốc"
---

# Ca đêm harness — {now:%Y-%m-%d}

Ca chạy lúc {now:%H:%M}. Muốn đổi nội dung báo cáo: sửa `qnos-harness/llmops/night_shift.py`, không sửa tay file này.
{proposal_block}
## Việc đã làm

| Bước | Kết quả |
|---|---|
{step_lines}

Thống kê: {tk}
{maturity_block}{scorecard_block}{rule_block}{prose_block}{reply_flag_block}{skill_correction_block}{ontology_block}
## Cờ đỏ cần Giám đốc

{flag_lines}

## Điểm mù — máy biết là mình không biết

Nhánh «chưa đủ fact» của luật take vs fact; mỗi dòng bắt buộc mang tên file/nguồn cụ thể (bảy máy dò: sổ sống nguội · nhãn treo · liên kết gãy · file mồ côi · cô lập hai chiều · lệch dấu chuẩn · nguồn đổi).

{blind_spot_lines}
"""


# ------------------------------------------------------------- các bước chạy

def _chay_module(mod_args: list[str], env_extra: dict[str, str] | None = None) -> str:
    # Gộp bằng dấu ** để env_extra ghi đè được mặc định; dict(a, KHOA=..., **extra)
    # ném TypeError khi extra khai lại đúng khóa đó.
    env = {**os.environ, "QNOS_RECAP": "0", **(env_extra or {})}
    r = subprocess.run([sys.executable, "-m", *mod_args], cwd=REPO_ROOT, env=env,
                       capture_output=True, text=True, timeout=1800)
    suffix = (r.stdout + r.stderr).strip().splitlines()
    return f"exit {r.returncode} — {suffix[-1][:120] if suffix else 'không output'}"


def _lint_whole_vault() -> tuple[str, list[str]]:
    """Lint mọi file (C) ngoài vùng miễn. Phép kiểm 15 và 16 (tham chiếu trần, xuất xứ
    lẫn trong thân bài) chạy ở chế độ ĐẾM: số đếm vào dòng kết quả để đo báo nhầm,
    không vào danh sách file lỗi. Bật chặn là quyết định riêng của Giám đốc."""
    errors: list[str] = []
    dem_tham_chieu, file_tham_chieu = 0, 0
    for f in sorted(VAULT_QN_OS.rglob("(C)*.md")):
        fpath = str(f)
        if any(seg in fpath for seg in EXEMPT_SEGMENTS) or "/.claude/" in fpath:
            continue
        errs = lint(fpath)
        if errs is None:  # máy-sinh miễn lint
            continue
        if errs:
            errors.append(f"{f.name} — {len(errs)} lỗi lint máy (dòng đầu: {errs[0][1][:80]})")
        them = len(lint(fpath, quet_tham_chieu=True)) - len(errs)
        if them:
            dem_tham_chieu += them
            file_tham_chieu += 1
    return (f"{len(errors)} file lỗi · chế độ đếm: {dem_tham_chieu} chỗ tham chiếu trần "
            f"hoặc xuất xứ lẫn trong {file_tham_chieu} file"), errors


def _repeated_rule_violations(turns_list: list[dict], threshold: int = 2) -> list[str]:
    """Luật tra-trước-viết bị vi phạm LẶP → cờ đỏ cho Giám đốc: cơ chế chưa ăn.

    Trước đây tín hiệu này bị chưng thành instinct nạp đầu phiên — sai địa chỉ:
    bài học chưng ra chỉ chép lại chính dòng luật đang bị vi phạm, mà dòng đó
    đã có hiệu lực và đã có máy chấm. Vi phạm lặp là việc của NGƯỜI (sửa luật,
    sửa cơ chế, hoặc bỏ luật), không phải lời dặn thêm cho model.

    Đếm theo LƯỢT riêng biệt, không theo từng file ghi: một lượt ghi ba file
    thiếu cùng một nguồn vẫn là một lần quên, không phải ba.
    """
    count: dict[tuple[str, str], set[str]] = {}
    for l in turns_list:
        turn_id = f'{l.get("session", "?")}#{l.get("seq", "?")}'
        for g in l.get("gate") or []:
            if g.get("verdict") != "violations":
                continue
            for missing in g.get("missing") or []:
                count.setdefault((g.get("target", ""), missing), set()).add(turn_id)
    return [f"luật tra-trước-viết chưa ăn — ghi vào «{target}» mà thiếu {missing}: "
            f'{len(ids)} lượt (ví dụ lượt {sorted(ids)[0]})'
            for (target, missing), ids in sorted(count.items())
            if len(ids) >= threshold]


def _build_glossary() -> str:
    """Quét vault dựng sổ từ vựng cho máy soát văn, ghi ra traces/."""
    try:
        names = lint_prose.build_glossary(VAULT_QN_OS)
        lint_prose.save_glossary(GLOSSARY_FILE, names)
        return f"{len(names)} từ → {GLOSSARY_FILE.name}"
    except OSError as e:
        return f"lỗi: {e}"


def prose_counting(turns_list: list[dict]) -> list[str]:
    """Soát văn ở CHẾ ĐỘ ĐẾM — gom phát hiện của máy soát văn trong cửa sổ thành
    vài dòng cho báo cáo (cấu phần 1 của ticket "Máy dò cho luật về chữ và cửa ra
    cho kho luật", nghiệm thu 1a).

    Đếm theo LOẠI phép kiểm và theo từ hay trúng nhất, vì việc của tuần đếm là
    nuôi danh sách miễn trừ chứ không phải bêu từng lượt.
    """
    by_kind: dict[str, int] = {}
    by_term: dict[tuple[str, str], int] = {}
    n_turns = 0
    for turn in turns_list:
        hits = turn.get("prose") or []
        if hits:
            n_turns += 1
        for hit in hits:
            kind = hit.get("kind", "?")
            by_kind[kind] = by_kind.get(kind, 0) + 1
            by_term[(kind, str(hit.get("term", ""))[:40])] = \
                by_term.get((kind, str(hit.get("term", ""))[:40]), 0) + 1
    if not by_kind:
        return []
    total = sum(by_kind.values())
    lines = [f"{n_turns}/{len(turns_list)} lượt có phát hiện · {total} phát hiện · "
             "chế độ ĐẾM, chưa chặn ai"]
    lines += [f"theo phép kiểm: {kind} = {n}"
              for kind, n in sorted(by_kind.items(), key=lambda x: -x[1])]
    top = sorted(by_term.items(), key=lambda x: -x[1])[:PROSE_TERM_CAP]
    lines += [f"hay trúng nhất: «{term}» ({kind}) = {n} lần" for (kind, term), n in top]
    return lines


def turns_in_window(now: datetime) -> list[dict]:
    """Các lượt trong cửa sổ giờ của cờ đỏ — dùng chung cho cờ đỏ và mục soát văn."""
    turns: list[dict] = []
    if not TRACE_FILE.exists():
        return turns
    for line in TRACE_FILE.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            ts = datetime.fromisoformat(str(d.get("ts", "")).replace("Z", "+00:00"))
            age_hours = (now.astimezone() - ts.astimezone()).total_seconds() / 3600
        except ValueError:
            continue
        if 0 <= age_hours <= TURN_HOURS_CAP:
            turns.append(d)
    return turns


TRACE_LAG_HOURS = 30  # nhật ký lượt mới nhất cũ hơn mức này là bước gom vết đã không chạy đúng


def _newest_trace_ts() -> str | None:
    if not TRACE_FILE.exists():
        return None
    newest = None
    for line in TRACE_FILE.read_text(encoding="utf-8").splitlines():
        try:
            ts = json.loads(line).get("ts")
        except json.JSONDecodeError:
            continue
        if ts and (newest is None or ts > newest):
            newest = ts
    return newest


def model_cli_flags(which=shutil.which) -> list[str]:
    """Các máy gọi model (dò chuỗi, chấm câu sửa, tóm tắt phiên, chưng transcript) chạy lệnh
    `claude`; thiếu lệnh thì chúng hỏng mà vẫn exit 0, nên phải lên cờ đỏ."""
    if which("claude"):
        return []
    return ["Ca đêm không tìm thấy lệnh `claude` trong PATH, nên mọi máy gọi model đêm nay đều hỏng. "
            "Sửa PATH trong `workflows/com.qnos.night-shift.plist` của qnos-harness rồi chạy `make night-schedule`."]


def trace_lag_flags(newest_ts: str | None, now: datetime) -> list[str]:
    """Cờ đỏ khi nhật ký lượt không theo kịp: máy dò chuỗi toàn trình và mọi bảng điểm
    đều đọc nhật ký này, nên nhật ký cũ làm mọi số trong báo cáo sáng sai mà không ai biết.
    Ca 14/12/2026: hai đêm liền nhật ký dừng ở 11/12/2026, báo cáo vẫn in 1792 lượt."""
    if not newest_ts:
        return ["Nhật ký lượt traces/turn-traces.jsonl trống hoặc không có — bảng điểm đêm nay không có dữ liệu"]
    newest = datetime.fromisoformat(newest_ts.replace("Z", "+00:00"))
    ref = now if now.tzinfo else now.astimezone()
    hours = (ref - newest).total_seconds() / 3600
    if hours <= TRACE_LAG_HOURS:
        return []
    return [f"Nhật ký lượt traces/turn-traces.jsonl dừng ở {newest_ts[:16]}, cũ {round(hours)} giờ — "
            "bước gom vết đã không lấy được phiên mới, mọi bảng điểm đêm nay tính trên dữ liệu cũ"]


def _red_flags_from_trace(now: datetime, in_window: list[dict] | None = None) -> list[str]:
    ra: list[str] = []
    in_window = turns_in_window(now) if in_window is None else in_window
    for d in in_window:
        if d.get("violations"):
            vp = d["violations"] if isinstance(d["violations"], list) else [d["violations"]]
            part = []
            for v in vp[:3]:
                if isinstance(v, dict):
                    part.append(f"{v.get('kind', 'vi phạm')}: {str(v.get('detail', ''))[:80]}")
                else:
                    part.append(str(v)[:80])
            description = " · ".join(part) + (f" · … +{len(vp) - 3}" if len(vp) > 3 else "")
            ra.append(f"lượt {d.get('session', '?')}#{d.get('seq', '?')} — {description}")
    ra += _repeated_rule_violations(in_window)
    return ra


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="ép chạy lại trong cùng ngày")
    args = ap.parse_args()

    now = datetime.now()
    marker = None
    if MARKER_FILE.exists():
        try:
            marker = json.loads(MARKER_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            marker = None

    if not args.force and not should_run(now, marker):
        print(f"ca đêm {marker.get('date')} đã chạy — bỏ qua (dùng --force để ép)")
        return

    # Marker ghi TRƯỚC việc nặng — hai tiến trình cùng kích thì tiến trình sau thấy marker và thoát
    TRACES_DIR.mkdir(exist_ok=True)
    MARKER_FILE.write_text(json.dumps(
        {"date": now.strftime("%Y-%m-%d"), "at": now.isoformat(timespec="seconds"),
         "status": "dang_chay"}, ensure_ascii=False), encoding="utf-8")

    night_llm = os.environ.get("QNOS_NIGHT_LLM", "1") != "0"

    steps: dict[str, str] = {}
    # Dựng sổ từ vựng TRƯỚC khi gom vết: máy soát văn của bước sau đọc sổ này để
    # tha những từ vault đã định nghĩa ở một sổ hoặc một bảng thuật ngữ.
    steps["dựng sổ từ vựng đã có nhà"] = _build_glossary()
    steps["gom vết + chấm (turn_traces, không token)"] = _chay_module(["llmops.turn_traces", "--days", "7"])
    # Dựng ngay sau khi có vết mới: bước sau hỏng thì trang vẫn tươi cho sáng hôm sau.
    if night_llm:
        steps["dựng dashboard (recap + giám khảo, có trần)"] = _chay_module(
            ["llmops.dashboard"], {"QNOS_RECAP": "1"})
    else:
        steps["dựng dashboard (chỉ dùng cache)"] = _chay_module(
            ["llmops.dashboard"], {"QNOS_JUDGE": "0"})
    steps["chưng vòng học (hai kênh sẵn có)"] = _chay_module(["llmops.learning_loop", "--distill"])
    if night_llm:
        steps["chưng transcript (model rẻ, có trần)"] = _chay_module(["llmops.distill_transcript"])
    else:
        steps["chưng transcript (model rẻ, có trần)"] = "tắt bằng QNOS_NIGHT_LLM=0"
    lint_result, lint_errors = _lint_whole_vault()
    steps["lint toàn vault file (C)"] = lint_result
    # Gieo sổ dấu chuẩn TRƯỚC khi dò điểm mù: file (C) mới viết trong ngày nhận dấu
    # hiện hành, nên không bị báo lệch oan. Gieo không ghi đè dấu cũ nên chạy hằng
    # đêm không xóa tín hiệu lệch của file đang chờ đọc lại.
    steps["gieo sổ dấu chuẩn (chỉ nhận file mới)"] = _chay_module(["llmops.standard_ledger", "--seed"])

    from llmops.blind_spots import scan as quet_diem_mu
    try:
        blind_spots = quet_diem_mu(now)
        steps["dò điểm mù (bảy máy dò tất định)"] = f"{len(blind_spots)} dòng"
    except Exception as e:  # máy dò hỏng không được làm sập cả ca
        blind_spots = []
        steps["dò điểm mù (bảy máy dò tất định)"] = f"lỗi: {e}"

    # Thang đo trưởng thành — chấm kỳ, lưu chuỗi; đề cử luật hết việc là việc
    # của người nên đi vào cờ đỏ. Máy chấm hỏng không được làm sập cả ca.
    from llmops import maturity_scale
    dead_rule_noms: list[str] = []
    maturity_lines: list[str] = []
    try:
        _, maturity_lines, dead_rule_noms = maturity_scale.run(now)
        steps[f"thang đo trưởng thành (kỳ {maturity_scale.PERIOD_DAYS} ngày)"] = \
            f"5 chiều đã chấm · {len(dead_rule_noms)} đề cử luật hết việc"
    except Exception as e:
        steps["thang đo trưởng thành"] = f"lỗi: {e}"

    # Bảng điểm từng skill — máy hỏng không được làm sập cả ca.
    from llmops import skill_scorecard
    scorecard_lines: list[str] = []
    try:
        scorecard_lines, scorecard_props = skill_scorecard.run(now)
        steps["bảng điểm từng skill"] = f"{len(scorecard_props)} đề xuất"
    except Exception as e:
        steps["bảng điểm từng skill"] = f"lỗi: {e}"

    from llmops import rule_scorecard
    rule_lines: list[str] = []
    try:
        rule_lines, rule_props = rule_scorecard.run(now)
        steps["bảng điểm từng file luật"] = f"{len(rule_props)} đề xuất"
    except Exception as e:
        steps["bảng điểm từng file luật"] = f"lỗi: {e}"

    from llmops import ontology_health
    ontology_lines: list[str] = []
    try:
        ontology_lines, steps["kiểm sức khỏe ontology (chỉ đọc)"] = ontology_health.run(now)
    except Exception as e:  # vault thiếu máy kiểm hay .venv không được làm sập cả ca
        steps["kiểm sức khỏe ontology (chỉ đọc)"] = f"lỗi: {e}"

    in_window = turns_in_window(now)
    prose_lines = prose_counting(in_window)
    steps["soát văn (chế độ đếm, không chặn)"] = (
        prose_lines[0] if prose_lines else "0 phát hiện trong cửa sổ")
    from llmops import reply_flags
    try:
        reply_flag_lines = reply_flags.run(now)
        steps["đếm đoạn khó hiểu theo tuần (sổ hook check_reply)"] = (
            f"{len(reply_flag_lines) - 2} tuần" if reply_flag_lines else "chưa có sổ")
    except Exception as e:  # sổ hỏng không được làm sập cả ca
        reply_flag_lines = []
        steps["đếm đoạn khó hiểu theo tuần (sổ hook check_reply)"] = f"lỗi: {e}"
    from llmops import skill_corrections
    try:
        skill_correction_lines = skill_corrections.run(now)
        steps["đếm việc thật bị sửa theo skill"] = f"{len(skill_correction_lines) - 2} skill"
    except Exception as e:  # transcript hỏng không được làm sập cả ca
        skill_correction_lines = []
        steps["đếm việc thật bị sửa theo skill"] = f"lỗi: {e}"
    # Máy dò chuỗi chạy SAU máy đếm câu sửa: máy đếm dựng lại episodes.jsonl có Haiku chấm câu sửa.
    from llmops import chain
    steps["máy dò chuỗi viết phiếu đề xuất"] = _chay_module(["llmops.chain", "--latest", str(CHAIN_PER_NIGHT)])
    proposal_lines = chain.pending_lines(chain.read_queue(TRACES_DIR / "proposals.jsonl"))
    # Bài học mang nhãn no_effect / hurt đã rời cửa nạp — việc của người, nên lên cờ đỏ.
    from llmops import learning_loop as _learning_loop
    lesson_flags = _learning_loop.red_flags(_learning_loop.read_store())
    red_flags = (model_cli_flags() + trace_lag_flags(_newest_trace_ts(), now) + _red_flags_from_trace(now, in_window)
                 + lint_errors + dead_rule_noms + lesson_flags)
    stats = {"lint_failed_files": len(lint_errors), "red_flag_turns_24h": len(red_flags) - len(lint_errors),
                "blind_spots": len(blind_spots)}

    report = report_path(now)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(write_report(now, steps, red_flags, stats, blind_spots, maturity_lines,
                                   prose_lines, scorecard_lines, rule_lines,
                                   reply_flag_lines, skill_correction_lines, proposal_lines, ontology_lines),
                      encoding="utf-8")

    MARKER_FILE.write_text(json.dumps(
        {"date": now.strftime("%Y-%m-%d"), "at": now.isoformat(timespec="seconds"),
         "status": "xong", "steps": steps, "report": str(report)},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ ca đêm xong — báo cáo: {report}")


if __name__ == "__main__":
    main()
