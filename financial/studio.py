"""Signed, additive statement inputs plus the journal in the selected version."""

from .engine import COA, signed, company_review, ZERO, money, q, Decimal
from collections import defaultdict
from io import BytesIO
import re

industry = {
    "General": {},
    "Manufacturing": {
        "cogs": "Direct materials|Direct labor|Factory overhead",
        "current_asset": "Raw materials|Work in process|Finished goods",
    },
    "Retail": {
        "revenue": "Store sales|Online sales",
        "cogs": "Merchandise cost|Freight in",
    },
    "Technology & SaaS": {
        "revenue": "Subscription revenue|Licensing revenue|Implementation fees",
        "expense": "Hosting costs|Research and development",
    },
    "Professional services": {
        "revenue": "Billable services|Retainer income",
        "cogs": "Project labor",
    },
    "Hospitality": {
        "revenue": "Royalties and franchise fees|Management fees|Rooms|Food and beverage"
    },
    "Banking": {
        "revenue": "Interest on loans|Interest on securities|Service fees|Trading income",
        "cogs": "Interest on deposits|Interest on borrowings",
        "expense": "Provision for credit losses",
        "current_asset": "Loans receivable|Trading securities",
        "current_liability": "Customer deposits",
    },
    "Insurance": {
        "revenue": "Earned premiums|Investment income",
        "cogs": "Policy benefits|Claims incurred",
        "noncurrent_liability": "Loss reserves|Policyholder liabilities",
    },
    "Real estate & REIT": {
        "revenue": "Rental revenue|Tenant recoveries",
        "noncurrent_asset": "Investment property",
        "expense": "Property management",
    },
    "Healthcare": {
        "revenue": "Patient service revenue|Capitation fees",
        "cogs": "Medical supplies",
    },
    "Energy": {
        "revenue": "Oil sales|Gas sales",
        "expense": "Exploration expense|Depletion",
        "noncurrent_asset": "Mineral rights",
    },
    "Airlines": {
        "revenue": "Passenger revenue|Cargo revenue",
        "expense": "Aircraft fuel|Fleet maintenance",
        "noncurrent_asset": "Aircraft",
    },
    "Construction": {
        "revenue": "Construction revenue",
        "current_asset": "Contract assets",
        "current_liability": "Contract liabilities",
    },
    "Nonprofit": {
        "revenue": "Contributions|Grants|Program service fees",
        "expense": "Program services|Fundraising",
        "equity": "Restricted net assets|Unrestricted net assets",
    },
}
extra = {
    "revenue": "Product sales|Service revenue|Subscription revenue|Licensing revenue|Royalties and franchise fees|Rental revenue|Other operating revenue|Sales discounts",
    "cogs": "Direct materials|Direct labor|Factory overhead|Cost of services|Inventory write-downs",
    "expense": "Employee benefits|Payroll taxes|Selling expenses|Sales and marketing|General and administrative|Research and development|Repairs and maintenance|Professional fees|Stock compensation|Impairment|Restructuring|Factory maintenance",
    "other_income": "Investment income|Foreign exchange gain",
    "other_expense": "Foreign exchange loss",
    "tax": "Current tax|Deferred tax",
    "current_asset": "Restricted cash|Short-term investments|Notes receivable|Contract assets|Other current assets",
    "noncurrent_asset": "Land|Buildings|Machinery|Furniture and fixtures|Construction in progress|Operating lease ROU|Finance lease ROU|Goodwill|Long-term investments|Deferred tax assets|Other noncurrent assets",
    "current_liability": "Taxes payable|Contract liabilities|Current lease liabilities|Other current liabilities",
    "noncurrent_liability": "Bonds payable|Lease liabilities|Deferred tax liabilities|Pension obligations|Asset retirement obligations|Other noncurrent liabilities",
    "equity": "Preferred stock|Accumulated OCI|Noncontrolling interests",
}


def catalog(profile, detail):
    d = {}
    for src in ([extra] if detail == "Detailed" else []) + [industry[profile]]:
        for group, items in src.items():
            d.update({key: group for key in items.split("|") if key not in COA})
    return d


def layout(coa, p):
    rows = []

    def line(name, group="", terms=None):
        rows.append(dict(name=name, group=group, terms=terms, section=part))

    def total(name, terms):
        line(name, "", terms.split("|") if isinstance(terms, str) else terms)

    def group(g, name):
        items = [k for k, c in coa.items() if c == g]
        for k in items:
            line(k, g)
        total(name, items)

    bank = p.get("profile") == "Banking"
    part = "Income"
    group("revenue", "Net revenue")
    group("cogs", "Cost of revenue")
    gross = "Net revenue after funding costs" if bank else "Gross profit"
    total(gross, ["Net revenue", "-Cost of revenue"])
    group("expense", "Operating expenses")
    total("Operating income", [gross, "-Operating expenses"])
    group("other_income", "Other income")
    group("other_expense", "Other expenses")
    total("Pretax income", "Operating income|Other income|-Other expenses")
    group("tax", "Tax provision")
    total("Income from continuing operations", "Pretax income|-Tax provision")
    line("Discontinued operations", "supplement")
    total("Net income", "Income from continuing operations|Discontinued operations")
    line("Other comprehensive income", "supplement")
    total("Comprehensive income", "Net income|Other comprehensive income")
    part = "Balance"
    group("current_asset", "Current assets")
    group("noncurrent_asset", "Noncurrent assets")
    total("Total assets", "Current assets|Noncurrent assets")
    group("current_liability", "Current liabilities")
    group("noncurrent_liability", "Noncurrent liabilities")
    total("Total liabilities", "Current liabilities|Noncurrent liabilities")
    for k, g in coa.items():
        if g == "equity" and k != "Retained earnings":
            line(k, g)
    line("Opening retained earnings", "equity")
    group("distribution", "Distributions")
    total("Retained earnings", "Opening retained earnings|Net income|-Distributions")
    total(
        "Total equity",
        [k for k, c in coa.items() if c == "equity"] + ["Other comprehensive income"],
    )
    total("Liabilities and equity", "Total liabilities|Total equity")
    total("Balance difference", "Total assets|-Liabilities and equity")
    part = "Cash flows"
    direct = p.get("method") == "Direct"
    op = (
        [
            "Receipts from customers",
            "Supplier payments",
            "Employee payments",
            "Taxes paid",
            "Other operating cash",
        ]
        if direct
        else [
            "Noncash adjustments",
            "Receivable movement",
            "Inventory movement",
            "Prepaid movement",
            "Payable movement",
            "Accrual movement",
            "Deferred revenue movement",
            "Other operating adjustments",
        ]
    )
    for k in op:
        line(k, "Operating")
    total("Operating cash", ([] if direct else ["Net income"]) + op)
    for g, items in [
        (
            "Investing",
            [
                "Capital spending",
                "Sale of property",
                "Investment purchases",
                "Investment sales",
                "Acquisitions",
                "Divestitures",
                "Intangible purchases",
                "Other investing cash",
            ],
        ),
        (
            "Financing",
            [
                "Debt proceeds",
                "Debt repayments",
                "Share issues",
                "Share repurchases",
                "Cash dividends",
                "Lease principal",
                "Other financing cash",
            ],
        ),
    ]:
        for k in items:
            line(k, g)
        total(g + " cash", items)
    line("FX effect", "Cash bridge")
    total("Net cash change", "Operating cash|Investing cash|Financing cash|FX effect")
    line("Beginning cash", "Cash bridge")
    total("Ending cash", "Beginning cash|Net cash change")
    total(
        "Cash difference",
        ["Ending cash", "-Cash"]
        + (["-Restricted cash"] if "Restricted cash" in coa else []),
    )
    return rows


def model(doc, p):
    res = company_review(doc)
    coa = res["chart_of_accounts"]
    rows = layout(coa, p)
    if len({x["name"].casefold() for x in rows}) != len(rows):
        raise ValueError("Use unique account names distinct from totals")
    scale = Decimal(str(p.get("scale", 1)))
    if scale not in [1, 1000, 1000000]:
        raise ValueError("Invalid scale")
    vals = p.get("values", {})
    flows = defaultdict(lambda: ZERO)
    unknown = []
    for t in doc["transactions"]:
        m = signed(t["recorded"], coa)
        cash = m.get("Cash", ZERO) + m.get("Restricted cash", ZERO)
        if not cash:
            continue
        groups = set()
        for k in m:
            if k in ("Cash", "Restricted cash"):
                continue
            if k in (
                "Equipment",
                "Intangible asset",
                "Land",
                "Buildings",
                "Machinery",
                "Furniture and fixtures",
                "Long-term investments",
                "Short-term investments",
            ):
                groups.add("Investing")
            elif coa[k] in ("equity", "distribution") or k in (
                "Long-term debt",
                "Current debt",
                "Dividends payable",
                "Bonds payable",
            ):
                groups.add("Financing")
            elif coa[k] in ("noncurrent_asset", "noncurrent_liability"):
                groups.add("Review")
            else:
                groups.add("Operating")
        cat = t.get("flow") or (next(iter(groups)) if len(groups) == 1 else "Review")
        if cat not in ("Investing", "Financing", "Operating"):
            unknown.append(t["id"])
        else:
            flows[cat] += cash
    offsets = defaultdict(lambda: ZERO)
    for x in res["unadjusted_tb"]:
        k = x["account"]
        c = coa[k]
        offsets["Opening retained earnings" if k == "Retained earnings" else k] += x[
            "signed_balance"
        ] * (
            1
            if c
            in (
                "current_asset",
                "noncurrent_asset",
                "expense",
                "cogs",
                "other_expense",
                "tax",
                "distribution",
            )
            else -1
        )
    offsets["Beginning cash"] = sum(
        money(doc["opening_balances"].get(k, 0)) for k in ["Cash", "Restricted cash"]
    )
    offsets["Other investing cash"] = flows["Investing"]
    offsets["Other financing cash"] = flows["Financing"]
    if p.get("method") == "Direct":
        offsets["Other operating cash"] = flows["Operating"]
    else:
        offsets["Other operating adjustments"] = (
            flows["Operating"] - res["before"]["income_after_recorded_tax_only"]
        )
    out = {}
    for x in rows:
        k = x["name"]
        terms = x["terms"]
        if terms is None:
            raw = str(vals.get(k, "")).strip()
            if raw and not re.fullmatch(
                r"-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,6})?", raw
            ):
                raise ValueError("Invalid amount for " + k)
            a = money(raw.replace(",", "") or 0) * scale
            if q(a) != a:
                raise ValueError("Amounts must resolve to cents")
            x["offset"] = offsets[k] / scale
            out[k] = (a + offsets[k]) / scale if raw or offsets[k] else None
        else:
            parts = [
                (out[t.lstrip("-")], -1 if t.startswith("-") else 1) for t in terms
            ]
            out[k] = (
                sum(v * sign for v, sign in parts if v is not None)
                if any(v is not None for v, sign in parts)
                else None
            )
        x["value"] = out[k]
    ratios = {}
    for name, num, den, mult in [
        ("Gross margin %", "Gross profit", "Net revenue", 100),
        ("Operating margin %", "Operating income", "Net revenue", 100),
        ("Net margin %", "Net income", "Net revenue", 100),
        ("Current ratio", "Current assets", "Current liabilities", 1),
        ("Liabilities / equity", "Total liabilities", "Total equity", 1),
    ]:
        ratios[name] = (
            q(out[num] * mult / out[den])
            if out.get(den) and out.get(num) != None
            else None
        )
    return dict(rows=rows, unknown=unknown, values=out, ratios=ratios)


def excel(doc, p, blank=False):
    import openpyxl as xl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    m = model(doc, p)
    w = xl.Workbook()
    w.remove(w.active)
    refs = {}
    for part in ["Income", "Balance", "Cash flows"]:
        s = w.create_sheet(part)
        s.freeze_panes = "B5"
        s.sheet_view.showGridLines = False
        s.column_dimensions["A"].width = 39
        for col in "BCD":
            s.column_dimensions[col].width = 23
        s.append(["Statement template" if blank else doc["company"], part])
        s.append(["USD • " + str(p.get("scale", 1)) + " per unit", doc["period_end"]])
        s.append(["Signed adjustments • negative cash outflows"])
        s.append(["Account", "Base input", "Ledger", "Combined"])
        for x in m["rows"]:
            if x["section"] != part:
                continue
            k = x["name"]
            i = s.max_row + 1
            if x["terms"] is None:
                val = p.get("values", {}).get(k, "")
                s.append(
                    [
                        k,
                        (
                            None
                            if blank or val == ""
                            else Decimal(str(val).replace(",", ""))
                        ),
                        None if blank or not x["offset"] else x["offset"],
                        f'=IF(COUNT(B{i}:C{i})=0,"",SUM(B{i}:C{i}))',
                    ]
                )
            else:
                cells = [refs[t.lstrip("-")] for t in x["terms"]]
                expr = "".join(
                    ("-" if t.startswith("-") else "+") + "N(" + c + ")"
                    for c, t in zip(cells, x["terms"])
                )
                s.append(
                    [
                        k,
                        None,
                        None,
                        "=IF(COUNT(" + ",".join(cells) + ')=0,"",0' + expr + ")",
                    ]
                )
            refs[k] = f"'{part}'!D{i}"
            s.cell(i, 1).data_type = "s"
        s["A1"].data_type = "s"
        for i, row in enumerate(s, 1):
            for c in row:
                dark = i in (1, 4)
                total = i > 4 and "COUNT(B" not in str(s.cell(i, 4).value)
                c.font = Font(
                    name="Calibri",
                    bold=dark or total,
                    color="FFFFFF" if dark else "19649C" if c.column == 2 else "103D34",
                )
                c.fill = PatternFill(
                    "solid",
                    fgColor=(
                        "104C42"
                        if dark
                        else (
                            "E2F0DF"
                            if total
                            else "F0F6FC" if c.column == 2 else "FAFAF5"
                        )
                    ),
                )
                if i > 4:
                    c.number_format = "#,##0.00####;[Red](#,##0.00####);0.00"
            s.row_dimensions[i].height = 22
    ratios = w.create_sheet("Ratios")
    ratios.column_dimensions["A"].width = 32
    ratios.column_dimensions["B"].width = 24
    ratios.append(["Measure", "Calculated"])
    for key, num, den in [
        ("Gross margin", "Gross profit", "Net revenue"),
        ("Operating margin", "Operating income", "Net revenue"),
        ("Net margin", "Net income", "Net revenue"),
        ("Current ratio", "Current assets", "Current liabilities"),
        ("Liabilities / equity", "Total liabilities", "Total equity"),
    ]:
        if num not in refs:
            continue
        n = refs[num]
        d = refs[den]
        ratios.append([key, f'=IF(OR(COUNT({n},{d})<2,{d}=0),"",{n}/{d})'])
        ratios.cell(ratios.max_row, 2).number_format = (
            "0.00%" if "margin" in key else "0.00"
        )
    j = w.create_sheet("Journal")
    j.append(["ID", "Date", "Source", "Account", "Debit", "Credit", "Cash class"])
    for t in ([] if blank else doc["transactions"]):
        for l in t["recorded"]:
            j.append(
                [
                    t["id"],
                    t["date"],
                    t["source"],
                    l["account"],
                    Decimal(l.get("debit") or 0),
                    Decimal(l.get("credit") or 0),
                    t.get("flow", "Auto"),
                ]
            )
            for c in j[j.max_row]:
                if isinstance(c.value, str):
                    c.data_type = "s"
    for col in "ABCDEFG":
        j.column_dimensions[col].width = 24
    j.freeze_panes = "B2"
    j.auto_filter.ref = j.dimensions
    for sheet in [ratios, j]:
        sheet.sheet_view.showGridLines = False
        for i, row in enumerate(sheet, 1):
            sheet.row_dimensions[i].height = 22
            for c in row:
                c.fill = PatternFill(
                    "solid",
                    fgColor=(
                        "104C42" if i == 1 else "EDF5EA" if i % 2 == 0 else "FAFAF5"
                    ),
                )
                c.font = Font(
                    name="Calibri", bold=i == 1, color="FFFFFF" if i == 1 else "103D34"
                )
                if sheet == j and i > 1 and c.column in (5, 6):
                    c.number_format = "#,##0.00"
    b = BytesIO()
    w.save(b)
    return b.getvalue()
