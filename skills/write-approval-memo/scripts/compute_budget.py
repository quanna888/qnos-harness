#!/usr/bin/env python3
"""Tính kinh phí của tờ trình đầu tư mua sắm từ MỘT file budget.json.

Mọi con số trong tờ trình (bảng hạng mục, tổng, bằng chữ, ngân sách còn lại,
phân bổ theo kỳ, NPV, IRR, thời gian hoàn vốn) lấy từ đầu ra của script này,
không gõ tay. Lý do: mẫu thật hỏng đúng ở chỗ này (số và chữ lệch nhau, cùng
một khoản mang hai giá trị ở hai mục).

Dùng:  python3 compute_budget.py <budget.json> [-o computed.json]
Đầu ra: JSON (stdout hoặc file). Exit 1 khi có lỗi; lỗi nằm ở trường "errors".
Khuôn đầu vào: templates/investment-procurement/budget.json của skill.
"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from pathlib import Path

CAPITAL_GROUPS = {
    "equipment": "Chi phí thiết bị",
    "management": "Chi phí quản lý dự án",
    "consulting": "Chi phí tư vấn",
    "other": "Chi phí khác",
}
FUNDING_VALUES = ("operating", "capital")
VAT_STATUS = {
    "included": "đã bao gồm thuế GTGT",
    "not_subject": "không chịu thuế GTGT",
    "excluded": "chưa bao gồm thuế GTGT",
    "unknown": "⟨chờ chốt: báo giá đã hay chưa gồm thuế GTGT và thuế nhà thầu nước ngoài⟩",
}
DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
SCALES = ["", " nghìn", " triệu"]


def money(value) -> Decimal:
    return Decimal(str(value))


def fmt_num(x) -> str:
    """Số bất kỳ theo kiểu Việt Nam: ngăn nghìn dấu chấm, thập phân dấu phẩy, bỏ đuôi ,0."""
    d = money(x)
    if d == d.to_integral_value():
        return fmt(int(d))
    whole, frac = f"{d:.2f}".rstrip("0").split(".")
    return fmt(int(whole)) + "," + frac


def to_dong(value: Decimal, rounding=ROUND_HALF_UP) -> int:
    return int(value.quantize(Decimal(1), rounding=rounding))


def fmt(n: int) -> str:
    """Ngăn nghìn bằng dấu chấm theo cách viết tiếng Việt."""
    sign = "-" if n < 0 else ""
    return sign + f"{abs(n):,}".replace(",", ".")


def _three_digits(n: int, full: bool) -> str:
    """Đọc một nhóm ba chữ số. full=True: nhóm không đứng đầu, đọc cả 'không trăm'."""
    h, t, u = n // 100, (n // 10) % 10, n % 10
    parts: list[str] = []
    if h or full:
        parts.append(f"{DIGITS[h]} trăm")
    if t == 0:
        if u and (h or full):
            parts.append("linh")
    elif t == 1:
        parts.append("mười")
    else:
        parts.append(f"{DIGITS[t]} mươi")
    if u:
        if u == 1 and t >= 2:
            parts.append("mốt")
        elif u == 5 and t >= 1:
            parts.append("lăm")
        elif u == 4 and t >= 2:
            parts.append("tư")
        else:
            parts.append(DIGITS[u])
    return " ".join(parts)


def _below_billion(n: int, leading: bool) -> list[str]:
    groups = [(n // 10**6) % 1000, (n // 1000) % 1000, n % 1000]
    out: list[str] = []
    for idx, g in enumerate(groups):
        if g == 0:
            continue
        full = not (leading and not out)
        out.append(_three_digits(g, full) + SCALES[2 - idx])
    return out


def number_words(n: int) -> list[str]:
    if n == 0:
        return ["không"]
    billions, rest = divmod(n, 10**9)
    out: list[str] = []
    if billions:
        out.append(", ".join(number_words(billions)) + " tỷ")
    out.extend(_below_billion(rest, leading=not out))
    return out


def vnd_words(n: int) -> str:
    """Số tiền bằng chữ, khuôn của quyết định phê duyệt: nhóm cách nhau dấu phẩy."""
    if n < 0:
        raise ValueError("số tiền âm không đọc thành chữ")
    text = ", ".join(number_words(n)) + " đồng"
    return text[0].upper() + text[1:]


def line_amount(item: dict, fx_rate: Decimal | None, errors: list[str]) -> dict:
    name = item.get("name", "<thiếu tên>")
    if "amount" in item:
        pre = money(item["amount"])
    elif "qty" in item and "unit_price" in item:
        pre = money(item["qty"]) * money(item["unit_price"])
    else:
        errors.append(f"hạng mục '{name}': cần 'amount' hoặc cặp 'qty' + 'unit_price'")
        pre = Decimal(0)
    foreign = None
    if item.get("currency") and item["currency"] != "VND":
        if fx_rate is None:
            errors.append(f"hạng mục '{name}' tính bằng {item['currency']} nhưng thiếu 'fx.rate_vnd'")
        else:
            foreign, pre = pre, pre * fx_rate
    return {"pre": pre, "foreign": foreign}


def compute_items(data: dict, errors: list[str]) -> list[dict]:
    rules = data.get("rules", {})
    vat_default = rules.get("vat_rate_default")
    fx = data.get("fx") or {}
    fx_rate = money(fx["rate_vnd"]) if "rate_vnd" in fx else None
    rows = []
    for i, item in enumerate(data.get("items", []), start=1):
        amt = line_amount(item, fx_rate, errors)
        pre = to_dong(amt["pre"])
        rate = item.get("vat_rate", vat_default)
        if rate is None:
            errors.append(f"hạng mục '{item.get('name')}': thiếu 'vat_rate' (ghi 0 nếu không chịu thuế GTGT)")
            rate = 0
        vat = to_dong(amt["pre"] * money(rate))
        group = item.get("group", "service")
        if data.get("funding") == "capital" and group not in CAPITAL_GROUPS:
            errors.append(f"hạng mục '{item.get('name')}': nhánh vốn đầu tư bắt buộc ghi group thuộc {sorted(CAPITAL_GROUPS)}")
        rows.append({
            "no": i, "name": item.get("name", ""), "group": group,
            "unit": item.get("unit", ""), "qty": item.get("qty"),
            "unit_price": item.get("unit_price"), "currency": item.get("currency", "VND"),
            "foreign_amount": float(amt["foreign"]) if amt["foreign"] is not None else None,
            "pre_vat": pre, "vat": vat, "total": pre + vat, "basis": item.get("basis", ""),
        })
        if not item.get("basis"):
            errors.append(f"hạng mục '{item.get('name')}': thiếu 'basis' (sở cứ khối lượng và đơn giá)")
    return rows


def capital_summary(data: dict, rows: list[dict]) -> dict:
    rules = data.get("rules", {})
    groups = {}
    for key, label in CAPITAL_GROUPS.items():
        sel = [r for r in rows if r["group"] == key]
        groups[key] = {"label": label,
                       "pre_vat": sum(r["pre_vat"] for r in sel),
                       "vat": sum(r["vat"] for r in sel),
                       "total": sum(r["total"] for r in sel)}
    rate = rules.get("supervision_rate_of_management")
    if rate is not None:
        extra = to_dong(money(groups["management"]["pre_vat"]) * money(rate))
        groups["management"]["supervision"] = extra
        for f in ("pre_vat", "total"):
            groups["management"][f] += extra
    base = sum(g["total"] for g in groups.values())
    contingency_rate = money(rules.get("contingency_rate", 0.05))
    contingency = to_dong(money(base) * contingency_rate, rounding=ROUND_CEILING)
    groups["contingency"] = {"label": "Chi phí dự phòng", "pre_vat": contingency,
                             "vat": 0, "total": contingency, "rate": float(contingency_rate)}
    return groups


def budget_check(data: dict, grand: int, errors: list[str]) -> dict | None:
    b = data.get("annual_budget")
    if not b:
        return None
    if "plan" not in b:
        errors.append("ngân sách: thiếu 'plan' (kế hoạch năm); chưa có số thì bỏ cả khối annual_budget "
                      "và để ⟨chờ chốt⟩ trong tờ trình")
        return None
    plan = int(b["plan"])
    parts = [int(b[k]) for k in ("accepted", "open_contracts") if k in b]
    if "used" not in b and len(parts) < 2:
        errors.append("ngân sách: cần 'used' hoặc đủ cả 'accepted' và 'open_contracts'; "
                      "chưa có số thì bỏ cả khối annual_budget và để ⟨chờ chốt⟩ trong tờ trình")
        return None
    used = int(b["used"]) if "used" in b else sum(parts)
    if "used" in b and len(parts) == 2 and sum(parts) != used:
        errors.append(f"ngân sách: đã dùng {fmt(used)} khác đã nghiệm thu + còn lại hợp đồng "
                      f"= {fmt(sum(parts))}")
    remaining = plan - used - grand
    if remaining < 0:
        errors.append(f"ngân sách: đề xuất vượt kế hoạch năm {fmt(-remaining)} đồng")
    out = {"plan": plan, "used": used, "this_request": grand, "remaining": remaining}
    out.update({k: int(b[k]) for k in ("accepted", "open_contracts") if k in b})
    return out


def allocate(total: int, shares: list, errors: list[str], label: str) -> list[int]:
    if abs(sum(money(s) for s in shares) - 1) > Decimal("1e-9"):
        errors.append(f"phân bổ '{label}': tỷ lệ cộng lại {sum(shares)} khác 1")
    amounts = [to_dong(money(total) * money(s)) for s in shares[:-1]]
    return amounts + [total - sum(amounts)]  # kỳ cuối nhận phần làm tròn để tổng khớp tuyệt đối


def allocation_table(data: dict, groups: dict | None, grand: int, errors: list[str]) -> dict | None:
    a = data.get("allocation")
    if not a:
        return None
    periods, shares = a["periods"], a["shares"]
    totals = {k: v["total"] for k, v in groups.items()} if groups else {"total": grand}
    rows = {}
    for key, sh in shares.items():
        if key not in totals:
            errors.append(f"phân bổ: khóa '{key}' không có trong {sorted(totals)}")
            continue
        if len(sh) != len(periods):
            errors.append(f"phân bổ '{key}': {len(sh)} tỷ lệ cho {len(periods)} kỳ")
            continue
        rows[key] = allocate(totals[key], sh, errors, key)
    missing = sorted(set(totals) - set(rows))
    if missing:
        errors.append(f"phân bổ thiếu khóa: {missing}")
    per_period = [sum(r[i] for r in rows.values()) for i in range(len(periods))]
    if sum(per_period) != grand and not missing:
        errors.append("phân bổ: tổng các kỳ khác tổng kinh phí")
    return {"periods": periods, "rows": rows, "per_period": per_period}


def cash_flow_metrics(data: dict, errors: list[str]) -> dict | None:
    cf = data.get("cash_flow")
    if not cf:
        return None
    r = float(cf["discount_rate"])
    net = [float(x) for x in cf["net"]]
    pv = [x / (1 + r) ** t for t, x in enumerate(net)]
    npv = sum(pv)

    def npv_at(rate: float) -> float:
        return sum(x / (1 + rate) ** t for t, x in enumerate(net))

    irr = None
    lo, hi = -0.99, 10.0
    if npv_at(lo) * npv_at(hi) < 0:
        for _ in range(200):
            mid = (lo + hi) / 2
            if npv_at(lo) * npv_at(mid) <= 0:
                hi = mid
            else:
                lo = mid
        irr = (lo + hi) / 2
    else:
        errors.append("dòng tiền không đổi dấu trong khoảng -99% đến 1000%, không tính được IRR")
    payback, cum = None, 0.0
    for t, v in enumerate(pv):
        if cum < 0 <= cum + v and t > 0:
            payback = (t - 1) + (-cum) / v
            break
        cum += v
    return {"discount_rate": r, "pv": [round(x) for x in pv], "npv": round(npv),
            "irr": irr, "discounted_payback_years": payback}


def render_markdown(out: dict) -> str:
    head = "Thành tiền sau thuế (đồng)" if out["vat_total"] else "Thành tiền (đồng)"
    lines = [f"| Số thứ tự | Nội dung | Đơn vị tính | Khối lượng | Đơn giá | {head} |",
             "|---|---|---|---|---|---|"]
    for r in out["items"]:
        price = r["unit_price"]
        price_s = "" if price is None else (f"{fmt_num(price)} {r['currency']}"
                                            if r["currency"] != "VND" else fmt(int(price)))
        qty = "" if r["qty"] is None else str(r["qty"]).replace(".", ",")
        lines.append(f"| {r['no']} | {r['name']} | {r['unit']} | {qty} | {price_s} | {fmt(r['total'])} |")
    groups = out.get("capital_groups") or {}
    n = len(out["items"])
    if groups.get("management", {}).get("supervision"):
        n += 1
        lines.append(f"| {n} | Chi phí giám sát, đánh giá đầu tư | | | | {fmt(groups['management']['supervision'])} |")
    if groups.get("contingency"):
        n += 1
        rate = fmt_num(groups["contingency"]["rate"] * 100)
        lines.append(f"| {n} | Chi phí dự phòng ({rate}%) | | | | {fmt(groups['contingency']['total'])} |")
    lines.append(f"| | **Tổng cộng** | | | | **{fmt(out['grand_total'])}** |")
    if out.get("capital_groups"):
        lines += ["", "| Số thứ tự | Khoản chi phí | Trước thuế (đồng) | Thuế GTGT (đồng) | Sau thuế (đồng) |",
                  "|---|---|---|---|---|"]
        for i, g in enumerate(out["capital_groups"].values(), start=1):
            lines.append(f"| {i} | {g['label']} | {fmt(g['pre_vat'])} | {fmt(g['vat'])} | {fmt(g['total'])} |")
        lines.append(f"| | **Tổng mức đầu tư** | | | **{fmt(out['grand_total'])}** |")
    lines += ["", f"Tổng kinh phí: {fmt(out['grand_total'])} đồng ({out['vat_note']}).",
              f"(Bằng chữ: {out['grand_total_words']})."]
    if out.get("fx_total"):
        fx = out["fx_total"]
        lines.append(f"Quy đổi tham khảo: {fmt_num(fx['amount'])} {fx['currency']} theo tỷ giá "
                     f"{fmt(int(fx['rate_vnd']))} đồng/{fx['currency']}; tỷ giá chốt tại thời điểm thanh toán.")
    if out.get("annual_budget"):
        b = out["annual_budget"]
        lines += ["", f"- Ngân sách kế hoạch năm: {fmt(b['plan'])} đồng.",
                  f"- Ngân sách đã sử dụng: {fmt(b['used'])} đồng."]
        if "accepted" in b:
            lines.append(f"  - Đã nghiệm thu: {fmt(b['accepted'])} đồng.")
        if "open_contracts" in b:
            lines.append(f"  - Còn lại của hợp đồng hiện có: {fmt(b['open_contracts'])} đồng.")
        lines += [f"- Ngân sách cho tờ trình này: {fmt(b['this_request'])} đồng.",
                  f"- Ngân sách còn lại: {fmt(b['remaining'])} đồng."]
    if out.get("allocation"):
        a = out["allocation"]
        lines += ["", "| Khoản | " + " | ".join(a["periods"]) + " | Tổng |",
                  "|---|" + "---|" * (len(a["periods"]) + 1)]
        labels = {k: v["label"] for k, v in (out.get("capital_groups") or {}).items()}
        for key, vals in a["rows"].items():
            lines.append(f"| {labels.get(key, 'Tổng kinh phí')} | " + " | ".join(fmt(v) for v in vals)
                         + f" | {fmt(sum(vals))} |")
        lines.append("| **Cộng theo kỳ** | " + " | ".join(fmt(v) for v in a["per_period"])
                     + f" | **{fmt(sum(a['per_period']))}** |")
    if out.get("cash_flow"):
        c = out["cash_flow"]
        irr = "không tính được" if c["irr"] is None else f"{c['irr'] * 100:.1f}%".replace(".", ",")
        pb = ("chưa hoàn vốn trong kỳ phân tích" if c["discounted_payback_years"] is None
              else f"{c['discounted_payback_years']:.1f} năm".replace(".", ","))
        lines += ["", f"NPV với tỷ suất chiết khấu {c['discount_rate'] * 100:.1f}%".replace(".", ",")
                  + f": {fmt(c['npv'])} đồng; IRR: {irr}; thời gian hoàn vốn có chiết khấu: {pb}."]
    return "\n".join(lines)


def compute(data: dict) -> dict:
    errors: list[str] = []
    funding = data.get("funding")
    if funding not in FUNDING_VALUES:
        errors.append(f"'funding' phải là một trong {FUNDING_VALUES}")
    rows = compute_items(data, errors)
    groups = capital_summary(data, rows) if funding == "capital" else None
    grand = sum(g["total"] for g in groups.values()) if groups else sum(r["total"] for r in rows)
    vat_total = sum(r["vat"] for r in rows)
    status = data.get("vat_status")
    if status not in VAT_STATUS:
        errors.append(f"thiếu hoặc sai 'vat_status': chọn một trong {sorted(VAT_STATUS)}")
    elif status == "not_subject" and vat_total:
        errors.append("vat_status là not_subject nhưng có hạng mục mang thuế GTGT")
    elif status == "included" and not vat_total:
        errors.append("vat_status là included nhưng không hạng mục nào mang thuế GTGT")
    out = {
        "funding": funding, "items": rows, "capital_groups": groups,
        "grand_total": grand, "grand_total_display": fmt(grand), "grand_total_words": vnd_words(max(grand, 0)),
        "vat_total": vat_total,
        "vat_note": VAT_STATUS.get(status, "⟨chờ chốt: trạng thái thuế GTGT⟩"),
    }
    fx = data.get("fx")
    foreign = [r["foreign_amount"] for r in rows if r["foreign_amount"] is not None]
    if fx and foreign:
        out["fx_total"] = {"currency": fx["currency"], "amount": sum(foreign), "rate_vnd": float(fx["rate_vnd"])}
    out["annual_budget"] = budget_check(data, grand, errors)
    out["allocation"] = allocation_table(data, groups, grand, errors)
    out["cash_flow"] = cash_flow_metrics(data, errors)
    out["all_amounts"] = sorted(collect_amounts(out))
    out["markdown"] = render_markdown(out)
    out["errors"] = errors
    return out


def collect_amounts(out: dict) -> set[int]:
    """Mọi số tiền hợp lệ được phép xuất hiện trong tờ trình (check_memo đối chiếu)."""
    s = {out["grand_total"], out["vat_total"]}
    for r in out["items"]:
        s |= {r["pre_vat"], r["vat"], r["total"]}
        if r["unit_price"] is not None and r["currency"] == "VND":
            s.add(int(r["unit_price"]))
    for g in (out.get("capital_groups") or {}).values():
        s |= {g["pre_vat"], g["vat"], g["total"], g.get("supervision", 0)}
    if out.get("annual_budget"):
        s |= {v for v in out["annual_budget"].values() if isinstance(v, int)}
    if out.get("allocation"):
        for vals in out["allocation"]["rows"].values():
            s |= set(vals) | {sum(vals)}
        s |= set(out["allocation"]["per_period"])
    if out.get("cash_flow"):
        s |= {abs(v) for v in out["cash_flow"]["pv"]} | {abs(out["cash_flow"]["npv"])}
    if out.get("fx_total"):
        s.add(int(out["fx_total"]["amount"]))
    return {abs(int(v)) for v in s if v}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("budget")
    ap.add_argument("-o", "--output")
    args = ap.parse_args(argv)
    try:
        data = json.loads(Path(args.budget).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"không đọc được {args.budget}: {exc}", file=sys.stderr)
        return 1
    out = compute(data)
    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
        print(f"tổng {out['grand_total_display']} đồng, {len(out['errors'])} lỗi, ghi {args.output}")
    else:
        print(text)
    for e in out["errors"]:
        print(json.dumps({"level": "error", "message": e}, ensure_ascii=False), file=sys.stderr)
    return 1 if out["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
