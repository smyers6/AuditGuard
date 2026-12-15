"""Review source schedules without transforming them into ledger events."""

from decimal import Decimal as D, InvalidOperation
import re


def number(v):
    if v is None or isinstance(v, bool):
        return None
    s = str(v).strip().replace(",", "").replace("$", "").replace("−", "-")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    if not re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        return None
    return D(s)


def interpret(text, ref, scale, year):
    note = dict(
        ref=ref,
        text=text,
        question="Confirm the event date, payment terms, account and supporting evidence.",
        lines=[],
    )
    nums = re.findall(r"\$\s*([\d,]+(?:\.\d+)?)", text)
    if not nums:
        return note
    a = number(nums[0])
    if a is None:
        return note
    low = text.lower()

    def pair(d, c, x):
        note["lines"].extend([dict(account=d, debit=x), dict(account=c, credit=x)])

    sale = re.search(r"sold\s+([\d,]+)", low)
    if sale and len(nums) >= 2 and "cogs" in low and ("each" in low or "unit" in low):
        n = number(sale[1])
        cost = number(nums[1])
        if not n or not cost:
            return note
        pair("Receivables", "Revenue", n * a)
        pair("COGS", "Inventory", n * cost)
        note["question"] = (
            f"{n:,} units · sales ${n*a:,} · cost ${n*cost:,} · gross profit ${n*(a-cost):,}. Assumes unit prices in dollars. Confirm delivery and cash versus credit."
        )
        note["compare"] = {
            "product sales": n * a / scale,
            "cost of goods sold": n * cost / scale,
        }
        return note
    a *= scale
    if "personal" in low:
        pair("Receivables", "Operating expense", a)
        note["question"] = (
            "Possible reclassification. Confirm an enforceable owner receivable and the original expense account before use."
        )
    elif "purchased" in low and "asset" in low:
        pair("Equipment", "Cash", a)
        note["question"] = (
            "Confirm payment and placed-in-service date before recognizing depreciation."
        )
    elif "spent" in low:
        pair("Operating expense", "Cash", a)
    elif "received" in low and "subscr" in low:
        future = (
            any(int(y) > year for y in re.findall(r"\b20\d\d\b", low))
            if year
            else False
        )
        pair("Cash", "Deferred revenue" if future else "Revenue", a)
        note["question"] = (
            "Confirm the service period and earned portion. Defer amounts for future performance."
        )
    elif "fee" in low:
        pair("Operating expense", "Payables", a)
    elif "earned" in low:
        pair("Receivables", "Revenue", a)
    elif "borrowed" in low:
        pair("Cash", "Long-term debt", a)
    return note


def audit_source(rows, loc, cells, default=1):
    issues = []
    periods = {}
    checks = 0
    notes = []
    journal = []
    source = []
    sections = {}
    units = set()
    for row in rows:
        for v in row:
            if isinstance(v, str):
                m = re.search(r"in (thousands|millions|billions)", v, re.I)
                if m:
                    units.add(
                        {
                            "thousands": 1000,
                            "millions": 1000000,
                            "billions": 1000000000,
                        }[m[1].lower()]
                    )
    scale = next(iter(units)) if len(units) == 1 else int(default)

    def issue(ref, msg, level="Review"):
        issues.append(dict(ref=ref, message=msg, level=level))

    if len(units) > 1:
        issue("Units", "Mixed reporting scales. Confirm each amount before entry.")
    for c in cells:
        if c.get("problem"):
            issue(c["cell"], c["problem"], "Error")
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            if not isinstance(v, str):
                continue
            ref = loc["columns"][j] + str(loc["rows"][i])
            label = " ".join(v.lower().replace("&", "and").split())
            years = []
            for val in row[j + 1 :]:
                if not re.fullmatch(r"(19|20)\d\d", str(val)):
                    break
                years.append(int(val))
            if years and (
                len(years) > 1
                or any(
                    k in label
                    for k in ["statement", "balance sheet", "account", "period"]
                )
            ):
                sections[j] = (years, "cash" if "cash flow" in label else "other")
                continue
            if "$" in v and re.search(r"\$\s*\d", v):
                source.append((ref, v))
                continue
            if j not in sections:
                continue
            years, part = sections[j]
            if part == "cash" and label == "net income":
                label = "cash net income"
            if len(row) < j + 1 + len(years) and any(
                number(x) != None for x in row[j + 1 :]
            ):
                issue(
                    ref,
                    "Fewer values than year labels. Check for joined numbers or missing columns. Row excluded.",
                    "Check extraction",
                )
                continue
            for n, y in enumerate(years, j + 1):
                if n >= len(row):
                    break
                val = number(row[n])
                address = loc["columns"][n] + str(loc["rows"][i])
                if str(row[n]).strip() in ("-", "–", "—"):
                    issue(
                        address,
                        "Text dash. The change test assumes zero as Excel SUM ignores text. Confirm this interpretation.",
                    )
                    val = D(0)
                if val is None:
                    continue
                p = periods.setdefault(y, {})
                if label in p:
                    issue(
                        address,
                        "Repeated label. Check the reporting scope before comparing.",
                    )
                    continue
                p[label] = (val, address)

    def test(a, b, ref, desc, level="Difference"):
        nonlocal checks
        checks += 1
        if abs(a - b) > D(".005"):
            issue(
                ref,
                f"{desc} · reported {a:,} · expected {b:,} · difference {a-b:+,}",
                level,
            )

    for y, p in sorted(periods.items()):
        prev = periods.get(y - 1, {})
        for target, expr in [
            ("total assets", "total liabilities and equities"),
            ("total assets", "total liabilities and equity"),
            ("total assets", "total liabilities|total equity"),
            (
                "total current assets",
                "cash and cash equivalents|accounts receivable|inventory",
            ),
            ("net ppe", "ppe|-less: accumulated depreciation"),
            ("total assets", "total current assets|net ppe"),
            (
                "total revenues",
                "product sales|subscription revenue|service and maintenance revenues",
            ),
            ("gross profit", "total revenues|-cost of goods sold"),
            ("gross profit", "revenue|-cost of goods sold"),
            ("operating income", "gross profit|-total operating expenses"),
            ("income before taxes", "operating income|-interest expense"),
            ("net income", "income before taxes|-income tax expense"),
            ("cash net income", "net income"),
            (
                "net cash from operations",
                "cash net income|depreciation (non-cash)|change in current assets|change in current liabilities",
            ),
            (
                "net increase in cash",
                "net cash from operations|net cash from investing|net cash from financing",
            ),
            ("ending cash balance", "beginning cash balance|net increase in cash"),
            ("cash and cash equivalents", "ending cash balance"),
        ]:
            keys = expr.split("|")
            if target in p and all(k.lstrip("-") in p for k in keys):
                val, ref = p[target]
                other = sum(
                    (-1 if k.startswith("-") else 1) * p[k.lstrip("-")][0] for k in keys
                )
                test(
                    val,
                    other,
                    ref,
                    f"{y} {target} vs " + ", ".join(p[k.lstrip("-")][1] for k in keys),
                    "Review scope" if len(keys) > 1 else "Difference",
                )
        if "retained earnings" in prev and all(
            k in p for k in ["net income", "dividends paid", "retained earnings"]
        ):
            test(
                p["retained earnings"][0],
                prev["retained earnings"][0]
                + p["net income"][0]
                + p["dividends paid"][0],
                p["retained earnings"][1],
                f"{y} equity roll-forward, assuming no other changes",
                "Review",
            )
        keys = ["accounts payable", "deferred revenue"]
        if "change in current liabilities" in p and all(
            k in p and k in prev for k in keys
        ):
            val, ref = p["change in current liabilities"]
            test(
                val,
                sum(p[k][0] - prev[k][0] for k in keys),
                ref,
                f"{y} operating liabilities · current payables and deferred revenue less prior period. Check the sign and exclude financing debt",
                "Check sign",
            )
    year = max(periods, default=0)
    for ref, v in source:
        n = interpret(v, ref, scale, year)
        if len(units) > 1:
            n["lines"] = []
        notes.append(n)
        for key, amt in n.get("compare", {}).items():
            if key in periods.get(year, {}):
                val, cell = periods[year][key]
                test(
                    val,
                    amt,
                    cell,
                    "Compare with " + ref + " only if it covers the entire line",
                    "Review scope",
                )
    for i, row in enumerate(rows[:25]):
        h = [str(x).strip().lower() for x in row]
        if "debit" in h and "credit" in h and "account" in h and "kind" not in h:
            lines = []
            bad = False
            for k, line in enumerate(rows[i + 1 :], i + 1):
                rec = dict(zip(h, line))
                a = rec.get("account")
                if not a or str(a).strip().lower().startswith("total"):
                    continue
                vals = [
                    number(rec[x]) if rec[x] not in ("", None) else D(0)
                    for x in ["debit", "credit"]
                ]
                if None in vals or min(vals) < 0 or all(vals):
                    issue(
                        str(loc["rows"][k]), "Check debit and credit amounts.", "Error"
                    )
                    bad = True
                    continue
                lines.append(dict(account=a, debit=vals[0], credit=vals[1]))
            dr = sum(l["debit"] for l in lines)
            cr = sum(l["credit"] for l in lines)
            if lines and not bad:
                test(dr, cr, "Totals", "Total debits versus credits")
                if dr == cr and dr and "date" not in h:
                    journal = lines
            break
    return dict(
        inputs=suggested_inputs(periods) if len(units) <= 1 else {},
        checks=checks,
        issues=issues,
        notes=notes,
        scale=scale,
        years=sorted(periods),
        journal=journal,
    )


# Leaf inputs only. Totals remain independent test evidence.
def suggested_inputs(periods):
    mappings = {
        "cash and cash equivalents": "Cash",
        "cash": "Cash",
        "accounts receivable": "Receivables",
        "inventory": "Inventory",
        "ppe": "Equipment",
        "less: accumulated depreciation": "-Accumulated depreciation",
        "accounts payable": "Payables",
        "deferred revenue": "Deferred revenue",
        "short-term debt / notes payable": "Current debt",
        "long term debt": "Long-term debt",
        "common stock": "Common stock",
        "product sales": "Product sales",
        "subscription revenue": "Subscription revenue",
        "service and maintenance revenues": "Service revenue",
        "cost of goods sold": "COGS",
        "research and development": "Research and development",
        "sales and marketing": "Sales and marketing",
        "general and administrative": "General and administrative",
        "depreciation": "Depreciation expense",
        "other expenses": "Operating expense",
        "factory maintenance fees": "Factory maintenance",
        "interest expense": "Interest expense",
        "income tax expense": "Income tax expense",
        "depreciation (non-cash)": "Noncash adjustments",
        "change in current assets": "Other operating adjustments",
        "change in current liabilities": "Accrual movement",
        "purchase of ppe": "Capital spending",
        "borrowings / (repayments)": "Other financing cash",
        "dividends paid": "Cash dividends",
        "beginning cash balance": "Beginning cash",
        "revenue": "Revenue",
        "net sales": "Revenue",
        "selling, general and administrative": "General and administrative",
    }
    out = {}
    for y, p in periods.items():
        inputs = {}
        for label, k in mappings.items():
            if label in p:
                amount, ref = p[label]
                inputs[k.lstrip("-")] = dict(
                    value=(amount if not k.startswith("-") else -amount),
                    ref=ref,
                    label=label,
                )
        if "dividends paid" in p:
            a, ref = p["dividends paid"]
            inputs["Dividends"] = dict(
                value=-a, ref=ref, label="Assume dividends paid equal declarations"
            )
        if "retained earnings" in periods.get(y - 1, {}):
            a, ref = periods[y - 1]["retained earnings"]
            inputs["Opening retained earnings"] = dict(
                value=a, ref=ref, label="Prior closing retained earnings"
            )
        if inputs:
            out[str(y)] = inputs
    return out
