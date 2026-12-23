"""Trang phiếu tuần: nơi duy nhất Giám đốc nhìn và quyết về vòng học của harness.

Mỗi tuần máy dựng một trang HTML trong vault gồm bốn con số đầu trang và bốn loại mục bấm:
- phiếu soát: mỗi dòng một cặp câu trả lời và câu Giám đốc gõ mà AI chấm là hỏng; bấm đúng hoặc nhầm;
- ca chưa xếp nhóm: mở nhóm lỗi mới, đưa vào một nhóm đang có, hoặc bỏ;
- nguyên nhân chờ xác nhận của các nhóm lỗi đã chẩn đoán;
- phiếu sửa (tối đa ba): chọn một cách chữa trên thang chữa, hoặc bác kèm lý do.
Trang gom các lựa chọn thành một câu lệnh. Giám đốc gửi câu đó vào chat; Claude chạy
`python3 -m llmops.weekly_sheet --apply "<câu lệnh>"` để ghi vào sổ soát, sổ nhóm lỗi.

Chạy: python3 -m llmops.weekly_sheet            (dựng trang)
"""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from llmops import error_groups as eg
from llmops import fixes as fixes_mod
from llmops import jobs as jobs_mod
from llmops import signals
from llmops.config import TRACES_DIR, VAULT_QN_OS

SHEET_FILE = VAULT_QN_OS / "tasks" / "llmops" / "phieu-tuan.html"
ITEM_FILE = TRACES_DIR / "weekly-sheet.json"
UNSORTED_ROWS, PERIOD_DAYS = 15, 28
COMMAND_HEAD = "Ghi phiếu tuần"
_CHOICE = re.compile(r"(\d+)\s*=\s*([^;]+)")


def sheet_id(now: datetime) -> str:
    year, week, _ = now.astimezone().isocalendar()    # tuần theo giờ máy, cho cả ca đêm lẫn lúc dựng trang
    return f"{year}-W{week:02d}"


# ---------------------------------------------------------------- dữ liệu của trang (hàm thuần)

def pass_rates(jobs: list[dict], now: datetime) -> list[dict]:
    """Tỉ lệ việc đạt theo loại việc: bốn tuần gần nhất cạnh bốn tuần trước đó."""
    cut = (now - timedelta(days=PERIOD_DAYS)).isoformat()
    prev = (now - timedelta(days=2 * PERIOD_DAYS)).isoformat()
    table: dict[str, list[int]] = {}
    for job in jobs:
        if job.get("verdict") not in (signals.PASS, signals.FAIL) or job["started"] < prev:
            continue
        row = table.setdefault(eg.type_name(job.get("type")), [0, 0, 0, 0])
        base = 0 if job["started"] >= cut else 2
        row[base] += job["verdict"] == signals.PASS
        row[base + 1] += 1
    return [{"type": name, "passed": r[0], "n": r[1], "prev_passed": r[2], "prev_n": r[3]}
            for name, r in sorted(table.items(), key=lambda kv: -kv[1][1])]


def build_data(jobs: list[dict], ledger: dict, fixes: list[dict], reviews: list[dict], now: datetime) -> dict:
    watching = fixes_mod.watching(fixes)
    groups = ledger["groups"]
    open_groups = [g for g in groups if g["status"] == eg.OPEN]
    items: list[dict] = []

    def item(kind: str, ref: str, **fields) -> None:
        items.append({"n": len(items) + 1, "kind": kind, "ref": ref, **fields})

    for row in signals.review_queue(jobs, reviews):
        item("soat", row["item"], title=row["title"], reply=row["reply"], prompt=row["prompt"],
             error=row["error"], source=row["kind"])
    for case in ledger["unsorted"][-UNSORTED_ROWS:]:
        item("ca", case["id"], text=case["text"], source=case["source"], job_type=case.get("type", ""))
    for g in open_groups:
        stage = eg.stage(g, watching)
        if stage == "chờ xác nhận nguyên nhân":
            item("nguyen_nhan", g["id"], name=g["name"], n_cases=len(g["cases"]), cause=g["cause"])
        elif stage == "có phiếu sửa chờ quyết":
            item("phieu_sua", g["id"], name=g["name"], n_cases=len(g["cases"]),
                 cause=g["cause"]["statement"], ticket=g["ticket"])
    accuracy = signals.ai_accuracy(reviews)
    return {
        "sheet": sheet_id(now), "build": now.strftime("%d%H%M%S"), "at": now.isoformat(timespec="minutes"), "items": items,
        "pass_rates": pass_rates(jobs, now),
        "groups": [{"id": g["id"], "name": g["name"], "n_cases": len(g["cases"]), "stage": eg.stage(g, watching)}
                   for g in open_groups],
        "fixes": [f for f in fixes if f["status"] != fixes_mod.REMOVED],
        "accuracy": accuracy[-1] if accuracy else None, "trusted": signals.ai_trusted(reviews),
        "verdicts": {v: sum(j.get("verdict") == v for j in jobs)
                     for v in (signals.FAIL, signals.SUSPECT, signals.PASS, signals.UNKNOWN)},
    }


def status_line(data: dict, red_flags: list[str]) -> str:
    """Một dòng in lúc mở phiên; rỗng khi không có cờ đỏ và không có mục chờ Giám đốc."""
    count = lambda kind: sum(i["kind"] == kind for i in data["items"])  # noqa: E731
    waiting = [f"{n} {label}" for n, label in ((count("phieu_sua"), "phiếu sửa"), (count("soat"), "cặp chờ soát"),
                                               (count("nguyen_nhan"), "nguyên nhân chờ xác nhận"),
                                               (count("ca"), "ca chưa xếp nhóm")) if n]
    parts = ([f"{len(red_flags)} cờ đỏ ({red_flags[0]})"] if red_flags else []) + \
            ([f"phiếu tuần {data['sheet']} có " + ", ".join(waiting)] if waiting else [])
    return "LLMops: " + " · ".join(parts) + f" · mở: {SHEET_FILE}" if parts else ""


# ---------------------------------------------------------------- dựng trang

def _e(text) -> str:
    return html.escape(str(text if text is not None else ""))


def _radio(n: int, options: list[tuple[str, str]]) -> str:
    return "".join(f'<label><input type="radio" name="i{n}" value="{_e(v)}"> {_e(label)}</label> ' for v, label in options)


def _item_html(item: dict, groups: list[dict]) -> str:
    n = item["n"]
    head = f'<div class="item" data-n="{n}"><span class="num">{n}</span>'
    if item["kind"] == "soat" and not item["prompt"]:      # đoạn hook đọc lại nêu là khó hiểu: không có câu kế tiếp
        return (head + f'<div class="src">{_e(item["source"])} · việc: {_e(item["title"][:90])}</div>'
                f'<div class="pair"><div><b>Đoạn trong câu trả lời của Claude</b><p>{_e(item["reply"])}</p></div></div>'
                + _radio(n, [("dung", "Đúng là đoạn khó hiểu"), ("nham", "Hook nhận nhầm")]) + "</div>")
    if item["kind"] == "soat":
        return (head + f'<div class="src">{_e(item["source"])} · việc: {_e(item["title"][:90])}</div>'
                f'<div class="pair"><div><b>Claude trả lời (đoạn cuối)</b><p>{_e(item["reply"])}</p></div>'
                f'<div><b>Giám đốc gõ tiếp</b><p>{_e(item["prompt"])}</p></div></div>'
                f'<div class="err">Model ghi lỗi: {_e(item["error"]) or "không ghi"}</div>'
                + _radio(n, [("dung", "Đúng là Claude làm hỏng"), ("nham", "Model nhận nhầm")]) + "</div>")
    if item["kind"] == "ca":
        select = "".join(f'<option value="nhom:{_e(g["id"])}">Vào nhóm: {_e(g["name"])}</option>' for g in groups)
        return (head + f'<div class="src">{_e(item["source"])} · {_e(item["job_type"])}</div><p>{_e(item["text"])}</p>'
                f'<select name="i{n}"><option value="">chưa chọn</option><option value="mo">Mở nhóm lỗi mới</option>'
                f'{select}<option value="bo">Bỏ, không phải lỗi của harness</option></select></div>')
    if item["kind"] == "nguyen_nhan":
        cause = item["cause"]
        control = "có việc đạt cùng loại để đối chứng" if cause["has_control"] else "chưa có đối chứng"
        return (head + f'<div class="src">Nhóm lỗi: {_e(item["name"])} · {item["n_cases"]} ca</div>'
                f'<p><b>Nguyên nhân (take của máy):</b> {_e(cause["statement"])}</p>'
                f'<p>Loại: {_e(cause["kind"])} · mắt xích {cause["link"] or "chưa rõ"} · {control}. '
                f'Bằng chứng: {_e(cause["evidence"])}</p>'
                + _radio(n, [("dung", "Xác nhận nguyên nhân"), ("nham", "Chưa đúng")]) + "</div>")
    ticket = item["ticket"]
    rows = "".join(
        f'<tr><td><label><input type="radio" name="i{n}" value="chon:{i}"> {_e(r["rung"])}'
        f'{" (khuyến nghị)" if i == ticket["recommended"] else ""}</label></td>'
        f'<td>{_e(r["what"])}</td><td>{_e(r["gain"])}</td><td>{_e(r["loss"])}</td></tr>'
        for i, r in enumerate(ticket["remedies"]))
    return (head + f'<div class="src">Phiếu sửa · nhóm lỗi: {_e(item["name"])} · {item["n_cases"]} ca đã xác nhận</div>'
            f'<p><b>Nguyên nhân đã xác nhận:</b> {_e(item["cause"])}</p>'
            f'<table><tr><th>Bậc chữa</th><th>Làm gì</th><th>Được</th><th>Mất</th></tr>{rows}</table>'
            f'<label><input type="radio" name="i{n}" value="bac"> Bác phiếu, lý do: </label>'
            f'<input type="text" class="reason" data-for="{n}" size="60"></div>')


def _rate(passed: int, n: int) -> str:
    return f"{passed}/{n}" if n else "chưa có"


def render(data: dict) -> str:
    sections = [("soat", "1. Phiếu soát: AI chấm đúng hay nhầm"), ("ca", "2. Ca hỏng đã xác nhận, chưa xếp nhóm"),
                ("nguyen_nhan", "3. Nguyên nhân chờ xác nhận"), ("phieu_sua", "4. Phiếu sửa")]
    body = ""
    for kind, title in sections:
        rows = [i for i in data["items"] if i["kind"] == kind]
        body += f"<h2>{title} ({len(rows)})</h2>" + ("".join(_item_html(i, data["groups"]) for i in rows)
                                                      or '<p class="none">Tuần này không có mục nào.</p>')
    rates = "".join(f'<tr><td>{_e(r["type"])}</td><td>{_rate(r["passed"], r["n"])}</td>'
                    f'<td>{_rate(r["prev_passed"], r["prev_n"])}</td></tr>' for r in data["pass_rates"])
    group_rows = "".join(f'<tr><td>{_e(g["name"])}</td><td>{g["n_cases"]}</td><td>{_e(g["stage"])}</td></tr>'
                         for g in data["groups"])
    fix_rows = "".join(
        f'<tr><td>{_e(f["id"])}</td><td>{_e(f["group"])}</td><td>{_e(f["rung"])}: {_e(f["what"])}</td><td>{_e(f["status"])}</td>'
        f'<td>{_rate((f["before"] or {}).get("cases", 0), (f["before"] or {}).get("jobs", 0))}</td>'
        f'<td>{_rate((f["after"] or {}).get("cases", 0), (f["after"] or {}).get("jobs", 0))}</td></tr>'
        for f in data["fixes"])
    acc, v = data["accuracy"], data["verdicts"]
    done = sum(f["status"] in (fixes_mod.WORKED, fixes_mod.FAILED) for f in data["fixes"])
    tiles = [("Việc đạt trên việc đã có kết luận", _rate(v[signals.PASS], v[signals.PASS] + v[signals.FAIL]),
              f'{v[signals.SUSPECT]} nghi hỏng, {v[signals.UNKNOWN]} chưa đủ tín hiệu'),
             ("Nhóm lỗi đang mở", str(len(data["groups"])),
              f'{sum(g["stage"] == "chờ chẩn đoán" for g in data["groups"])} nhóm chờ chẩn đoán'),
             ("Bản sửa có kết luận", str(done),
              f'{sum(f["status"] == fixes_mod.WATCHING for f in data["fixes"])} bản đang theo dõi'),
             ("Độ đúng của AI chấm, phiếu gần nhất", _rate(acc["right"], acc["n"]) if acc else "chưa soát",
              "đã đủ tin để tính là xác nhận" if data["trusted"] else "ngưỡng để tin: 80% ở hai phiếu liền nhau")]
    tile_html = "".join(f'<div class="tile"><div class="k">{_e(k)}</div><div class="v">{_e(val)}</div>'
                        f'<div class="s">{_e(s)}</div></div>' for k, val, s in tiles)
    return f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>Phiếu tuần LLMops {_e(data["sheet"])}</title>
<style>body{{font-family:Arial,sans-serif;max-width:1180px;margin:24px auto;padding:0 20px 120px;color:#222;line-height:1.5}}
h1{{font-size:24px;border-bottom:3px solid #EE0033;padding-bottom:8px}}h2{{font-size:19px;margin-top:32px}}
.tiles{{display:flex;gap:12px}}.tile{{flex:1;border:1px solid #ddd;border-radius:8px;padding:10px 12px}}
.k,.s,.src{{font-size:12.5px;color:#666}}.v{{font-size:24px;font-weight:bold}}
.item{{border:1px solid #ddd;border-left:5px solid #EE0033;border-radius:6px;padding:10px 14px 12px 52px;margin:10px 0;position:relative}}
.num{{position:absolute;left:12px;top:10px;font-weight:bold;color:#EE0033;font-size:18px}}
.pair{{display:flex;gap:16px}}.pair div{{flex:1;background:#f8f8f8;border-radius:6px;padding:6px 10px;font-size:13.5px}}
.pair p{{white-space:pre-wrap;margin:4px 0;max-height:170px;overflow:auto}}.err{{font-size:13.5px;margin:6px 0}}
table{{border-collapse:collapse;width:100%;margin:8px 0}}th,td{{border:1px solid #ddd;padding:6px 9px;text-align:left;vertical-align:top;font-size:13.5px}}
th{{background:#f4f4f4}}label{{margin-right:18px}}.none{{color:#888}}
#bar{{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #EE0033;padding:10px 24px}}
#cmd{{width:78%;height:44px;font-size:13px}}button{{background:#EE0033;color:#fff;border:0;border-radius:6px;padding:10px 16px;font-size:14px;cursor:pointer}}
</style></head><body>
<h1>Phiếu tuần LLMops {_e(data["sheet"])}</h1>
<p>Dựng lúc {_e(data["at"])}. Bấm chọn ở từng mục, rồi bấm "Gom câu lệnh" ở cuối trang và gửi câu đó vào chat với Claude.
Mục nào chưa chắc thì để trống, tuần sau máy trình lại.</p>
<div class="tiles">{tile_html}</div>
{body}
<h2>Tỉ lệ việc đạt theo loại việc</h2>
<table><tr><th>Loại việc</th><th>Bốn tuần gần nhất</th><th>Bốn tuần trước đó</th></tr>{rates or '<tr><td colspan="3">Chưa có việc nào có kết luận đạt hoặc hỏng.</td></tr>'}</table>
<h2>Nhóm lỗi đang mở</h2>
<table><tr><th>Nhóm lỗi</th><th>Số ca</th><th>Đang ở khâu</th></tr>{group_rows or '<tr><td colspan="3">Chưa có nhóm.</td></tr>'}</table>
<h2>Bản sửa</h2>
<table><tr><th>Mã</th><th>Nhóm lỗi</th><th>Cách chữa</th><th>Kết luận</th><th>Việc dính lỗi trước</th><th>Sau</th></tr>{fix_rows or '<tr><td colspan="6">Chưa có bản sửa nào được ghi.</td></tr>'}</table>
<div id="bar"><textarea id="cmd" readonly placeholder="Câu lệnh sẽ hiện ở đây"></textarea>
<button onclick="gather()">Gom câu lệnh</button> <button onclick="navigator.clipboard.writeText(document.getElementById('cmd').value)">Chép</button></div>
<script>
function gather(){{
  var out=[];
  document.querySelectorAll('.item').forEach(function(el){{
    var n=el.dataset.n, v='';
    var r=el.querySelector('input[type=radio]:checked'); if(r) v=r.value;
    var s=el.querySelector('select'); if(s&&s.value) v=s.value;
    if(v==='bac'){{var why=el.querySelector('.reason'); v='bac '+(why?why.value.replace(/;/g,','):'');}}
    if(v) out.push(n+'='+v.trim());
  }});
  document.getElementById('cmd').value = out.length ? '{COMMAND_HEAD} {_e(data["sheet"])}/{_e(data["build"])}: '+out.join('; ') : '';
}}
</script></body></html>"""


# ---------------------------------------------------------------- ghi lựa chọn của Giám đốc

def parse_command(text: str) -> tuple[str, dict[int, tuple[str, str]]]:
    """'Ghi phiếu tuần 2026-W52/23085100: 1=dung; 30=bac vì trùng luật' → (mã phiếu kèm mã lần dựng,
    {số mục: (lựa chọn, lời kèm)}). Mã lần dựng chặn câu lệnh của trang cũ ghi nhầm vào mục đã đánh số lại."""
    head, _, tail = text.partition(":")
    sheet = head.replace(COMMAND_HEAD, "").strip()
    choices = {}
    for n, value in _CHOICE.findall(tail):
        word, _, rest = value.strip().partition(" ")
        choices[int(n)] = (word, rest.strip())
    return sheet, choices


def apply(command: str, items: dict, reviews: list[dict], ledger: dict, now: str) -> tuple[list[dict], dict, list[str]]:
    """Ghi các lựa chọn vào (sổ soát mới, sổ nhóm lỗi mới, các dòng báo lại). Không sửa sổ cũ."""
    sheet, choices = parse_command(command)
    current = f"{items.get('sheet')}/{items.get('build')}"
    if sheet != current:
        raise ValueError(f"câu lệnh là của trang {sheet or 'không rõ'}, trang mới nhất là {current}: mở lại trang rồi bấm lại")
    sheet = items["sheet"]
    by_n = {i["n"]: i for i in items["items"]}
    notes, reviews = [], list(reviews)
    for n, (word, rest) in sorted(choices.items()):
        item = by_n.get(n)
        if not item:
            notes.append(f"mục {n}: không có trên phiếu, bỏ qua")
            continue
        kind, ref = item["kind"], item["ref"]
        group = next((g for g in ledger["groups"] if g["id"] == ref), None)
        if kind == "soat" and word in (signals.RIGHT, signals.WRONG):
            reviews.append({"sheet": sheet, "item": ref, "verdict": word, "at": now})
        elif kind == "ca" and (word in ("mo", "bo") or word.startswith("nhom:")):
            case = next((c for c in ledger["unsorted"] if c["id"] == ref), None)
            if not case:
                notes.append(f"mục {n}: ca đã được xếp trước đó")
            elif word == "mo":
                ledger = eg.new_group({**ledger, "unsorted": [c for c in ledger["unsorted"] if c["id"] != ref]},
                                      case["text"][:120] or "Nhóm chưa đặt tên", case["text"], [case], now=now)
            elif word == "bo":
                ledger = {**ledger, "unsorted": [c for c in ledger["unsorted"] if c["id"] != ref],
                          "dropped": ledger.get("dropped", []) + [ref]}
            else:
                ledger = eg.add_case(ledger, case, word[len("nhom:"):])
        elif kind == "nguyen_nhan" and group and word == signals.RIGHT:
            ledger = eg.update_group(ledger, ref, cause={**group["cause"], "confirmed": True})
        elif kind == "nguyen_nhan" and group and word == signals.WRONG:
            ledger = eg.update_group(ledger, ref, cause=None, cause_rejected_at=len(group["cases"]),
                                     note=f"nguyên nhân bị bác: {group['cause']['statement']}")
        elif kind == "phieu_sua" and group and word.startswith("chon:") and word[5:].isdigit() \
                and int(word[5:]) < len(group["ticket"]["remedies"]):
            ledger = eg.update_group(ledger, ref, ticket={**group["ticket"], "status": "duyệt", "chosen": int(word[5:])})
        elif kind == "phieu_sua" and group and word == "bac":
            ledger = eg.update_group(ledger, ref, ticket={**group["ticket"], "status": "bác", "reason": rest,
                                                          "cases_at_reject": len(group["cases"])})
        else:
            notes.append(f"mục {n}: lựa chọn «{word}» không hợp với loại mục, bỏ qua")
            continue
        notes.append(f"mục {n}: đã ghi {word}" + (f" ({rest})" if rest else ""))
    return reviews, ledger, notes


def build(now: datetime | None = None, out: Path = SHEET_FILE) -> dict:
    now = now or datetime.now(timezone.utc)
    data = build_data(jobs_mod.load(), eg.load(), fixes_mod.load(), signals.load_reviews(), now)
    out.parent.mkdir(parents=True, exist_ok=True)
    jobs_mod.write_atomic(out, render(data))
    jobs_mod.write_atomic(ITEM_FILE, json.dumps({"sheet": data["sheet"], "build": data["build"],
                                     "items": [{"n": i["n"], "kind": i["kind"], "ref": i["ref"]} for i in data["items"]]},
                                    ensure_ascii=False))
    return data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", help="câu lệnh Giám đốc gửi từ trang phiếu tuần")
    args = ap.parse_args()
    if not args.apply:
        data = build()
        print(f"phiếu tuần {data['sheet']}: {len(data['items'])} mục chờ Giám đốc → {SHEET_FILE}")
        return
    items = json.loads(ITEM_FILE.read_text(encoding="utf-8"))
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    reviews, ledger, notes = apply(args.apply, items, signals.load_reviews(), eg.load(), stamp)
    jobs_mod.write_atomic(signals.REVIEW_FILE, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in reviews))
    eg.save(ledger)
    done = set(parse_command(args.apply)[1])          # mục đã ghi rời khỏi danh sách chờ của phiếu
    jobs_mod.write_atomic(ITEM_FILE, json.dumps({**items, "items": [i for i in items["items"] if i["n"] not in done]},
                                                ensure_ascii=False))
    print("\n".join(notes))


if __name__ == "__main__":
    main()
