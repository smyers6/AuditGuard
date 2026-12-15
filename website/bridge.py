from financial.engine import *
from auditguard.controls import review_batch
from auditguard.io import dumps, loads, write_sheet
from financial.report import write
import json, openpyxl, et_xmlfile
from pathlib import Path
from io import BytesIO, StringIO
from zipfile import ZipFile
from base64 import b64encode, b64decode
from tempfile import TemporaryDirectory
import csv


def read(path):
    return loads(
        (
            Path(path) if Path(path).exists() else Path(__file__).parent / path
        ).read_text()
    )


def encode(b):
    return b64encode(b).decode()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sparse_rows(sheet):
    """Use the pinned openpyxl reader before it pads rows to the saved dimensions."""
    from openpyxl.worksheet._reader import WorkSheetParser

    book = sheet.parent
    with sheet._get_source() as source:
        yield from WorkSheetParser(
            source,
            sheet._shared_strings,
            data_only=book.data_only,
            epoch=book.epoch,
            date_formats=book._date_formats,
            timedelta_formats=book._timedelta_formats,
        ).parse()


def compact_sheet(sheet, cached, audit, positions):
    from openpyxl.utils import get_column_letter

    data, used, cells = [], set(), []
    for (ri, row), (saved_ri, saved_row) in zip(
        sparse_rows(sheet), sparse_rows(cached), strict=True
    ):
        check(ri == saved_ri, "Workbook row mismatch")
        values = {}
        for cell, saved in zip(row, saved_row, strict=True):
            col = cell["column"]
            val = saved["value"]
            if isinstance(val, (float, int)) and not isinstance(val, bool):
                style = sheet.parent._cell_styles[cell.get("style_id", 0)]
                if style.numFmtId in (9, 10):
                    positions.setdefault("percent", []).append(
                        get_column_letter(col) + str(ri)
                    )
            formula = cell["data_type"] == "f"
            error = saved["data_type"] == "e"
            if formula or error:
                expression = (
                    getattr(cell["value"], "text", cell["value"]) if formula else ""
                )
                problem = (
                    str(val)
                    if error
                    else ("Missing saved result" if val is None else "")
                )
                cells.append(
                    dict(
                        cell=get_column_letter(col) + str(ri),
                        row=ri,
                        column=col,
                        formula=str(expression),
                        value=val,
                        problem=problem,
                    )
                )
                if problem:
                    val = None
            elif val is None or (isinstance(val, str) and not val.strip()):
                continue
            values[col] = val.date().isoformat() if hasattr(val, "date") else val
            if data or formula or error or isinstance(val, (int, float)):
                used.add(col)
            if len(used) > 40:
                return []
        if values:
            data.append((ri, values))
            if len(data) > 10001:
                return []
    if not data:
        return []
    if len(data) == 1:
        used.update(data[0][1])
    if len(used) > 40:
        return []
    cols = sorted(used)
    index = {n: i for i, n in enumerate(cols)}
    for c in cells:
        if c["column"] in index:
            c["column"] = index[c["column"]]
            audit.append(c)
    positions.update(
        rows=[r for r, _ in data], columns=[get_column_letter(n) for n in cols]
    )
    return [[row.get(n) for n in cols] for _, row in data]


def sheets(name, raw, audit=None, positions=None):
    if positions is None:
        positions = {}
    if audit is None:
        audit = {}
    data = b64decode(raw)
    check(len(data) <= 4000000, "4 MB maximum")
    ext = name.lower().split(".")[-1]
    if ext == "xlsx":
        with ZipFile(BytesIO(data)) as z:
            check(
                len(z.namelist()) <= 300
                and sum(x.file_size for x in z.infolist()) <= 16000000,
                "Workbook too large",
            )
            for k in z.namelist():
                check(
                    not any(
                        token in k.lower()
                        for token in (
                            "vba",
                            "activex",
                            "macrosheets",
                            "embeddings/",
                            "connections.xml",
                            "querytables/",
                            "externallinks/",
                        )
                    )
                    and "externalLinks" not in k
                    and ".." not in k
                    and not k.endswith(".bin"),
                    "Embedded content blocked",
                )
                s = z.read(k).lower().replace(b"\0", b"")
                check(
                    b"<!doctype" not in s
                    and b"<!entity" not in s
                    and b"macroenabled" not in s
                    and b"oleobject" not in s
                    and b"externallink" not in s,
                    "External references or entities blocked",
                )
                if k.lower().endswith(".rels"):
                    from xml.etree.ElementTree import fromstring

                    for rel in fromstring(z.read(k)):
                        check(
                            rel.get("TargetMode", "").lower() != "external",
                            "External references blocked",
                        )
        cached = openpyxl.load_workbook(
            BytesIO(data), read_only=True, data_only=True, keep_links=False
        )
        book = openpyxl.load_workbook(BytesIO(data), read_only=True, keep_links=False)
        result = {}
        try:
            for sh in book:
                audit[sh.title] = []
                positions[sh.title] = {}
                result[sh.title] = compact_sheet(
                    sh, cached[sh.title], audit[sh.title], positions[sh.title]
                )
        finally:
            cached.close()
            book.close()
        return result
    s = data.decode("utf-8-sig")
    if ext == "csv":
        return {"CSV": list(csv.reader(StringIO(s)))}
    check(ext == "json", "Use CSV, XLSX or JSON")
    rows = loads(s)
    if isinstance(rows, dict):
        rows = rows.get("transactions", [])
    check(
        isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows),
        "Expected JSON array of records",
    )
    keys = list(dict.fromkeys(k for r in rows for k in r))
    return {"JSON": [keys] + [[r.get(k) for k in keys] for r in rows]}


def prepare(d, rows):
    coa = COA | d.get("additional_accounts", {})
    seen = {t["id"] for t in d["transactions"]}
    refs = {t["source"] for t in d["transactions"]}
    out = []
    errors = []
    check(0 < len(rows) <= 10000, "Supply 1–10,000 rows")
    for i, x in enumerate(rows, 2):
        try:
            check(not x.get("source_error"), x.get("source_error", "Invalid source"))
            t = {k: v for k, v in x.items() if v not in ("", None)}
            for k in ("id", "kind", "date", "source"):
                check(
                    k in t and isinstance(t[k], (str, int)) and str(t[k]).strip(),
                    "Missing " + k,
                )
                t[k] = str(t[k]).strip()
            check(
                t["id"] not in seen and t["source"] not in refs,
                "Duplicate reference or source",
            )
            check(t.get("currency", "USD") == "USD", "USD required")
            check(
                day(d["period_start"]) <= day(t["date"]) <= day(d["period_end"]),
                "Date outside period",
            )
            facts = t.get("facts", {})
            if isinstance(facts, str):
                facts = loads(facts)
            check(isinstance(facts, dict), "Facts must be an object")
            if "amount" in t:
                v = money(t["amount"])
                check(v > 0 and q(v) == v, "Enter positive dollars and cents")
                facts["amount"] = str(v)
            gate = GATES.get(t["kind"])
            if gate and str(t.get("condition", "")).lower() == "true":
                facts[gate] = True
            rec = t.get("recorded")
            if isinstance(rec, str):
                rec = loads(rec)
            if t.get("debit") or t.get("credit"):
                check(not rec, "Choose journal lines or account pair")
                rec = [
                    dict(account=t.get("debit"), debit=facts["amount"]),
                    dict(account=t.get("credit"), credit=facts["amount"]),
                ]
            if "amount" in facts:
                amount = money(facts["amount"])
                check(
                    amount > 0 and amount == q(amount),
                    "Expected positive cent precision",
                )
            if not rec:
                rec = expected_entry(t["kind"], facts)[0]
            check(signed(rec, coa), "No posting generated")
            t.update(
                recorded=rec,
                facts=facts,
                evidence_confirmed=True,
                currency="USD",
                manual=True,
            )
            out.append(t)
            seen.add(t["id"])
            refs.add(t["source"])
        except Exception as e:
            number = x.get("origin", {}).get("row", i) if isinstance(x, dict) else i
            errors.append(f"Row {number}: {e}")
    return dict(valid=out, errors=errors)


def run(a):
    op = a["op"]
    d = a.get("doc")
    from financial import studio

    if op == "sourceReview":
        from financial.source_review import audit_source

        return audit_source(a["rows"], a["loc"], a["cells"], a.get("scale", 1))
    if op == "studioCompare":
        one = studio.model(a["old"], a["prior"])["values"]
        two = studio.model(d, a["plan"])["values"]
        out = []
        for k in dict.fromkeys([*two, *one]):
            x = one[k] * int(a["prior"]["scale"]) if one.get(k) != None else None
            y = two[k] * int(a["plan"]["scale"]) if two.get(k) != None else None
            if x != None or y != None:
                out.append([k, x, y, y - x if x != None and y != None else None])
        return out
    if op == "studioImpact":
        one = studio.model(d, a["plan"])
        two = studio.model(
            dict(d, transactions=d["transactions"] + [a["entry"]]), a["plan"]
        )
        return dict(
            ratios=[
                [
                    k,
                    x,
                    (
                        two["ratios"][k] - x
                        if x != None and two["ratios"][k] != None
                        else None
                    ),
                    two["ratios"][k],
                ]
                for k, x in one["ratios"].items()
                if x != None or two["ratios"][k] != None
            ],
            before=one["values"],
            after=two["values"],
            changes={
                k: (v or ZERO) - (one["values"][k] or ZERO)
                for k, v in two["values"].items()
            },
            unknown=two["unknown"],
        )
    if op == "studio":
        return studio.model(d, a["plan"])
    if op == "studioExcel":
        return encode(studio.excel(d, a["plan"], a.get("blank", False)))
    if op == "init":
        samples = [
            read(f) for f in sorted(Path("data/financial/companies").glob("*.json"))
        ] + [read("auditguard-source.json")]
        original = company_review(samples[0])
        corrected = deepcopy(samples[0])
        corrected["transactions"][2]["recorded"] = original["findings"][2]["expected"]
        return dict(
            story=dict(
                checks=[dict(status=f["status"]) for f in original["findings"]],
                before=original["before"],
                after=company_review(corrected)["before"],
                tb=original["unadjusted_tb"],
                finding=original["findings"][2],
                opening=original["opening"],
                ledger=original["ledger"],
            ),
            profiles={
                k: {
                    detail: studio.catalog(k, detail)
                    for detail in ("Standard", "Detailed")
                }
                for k in studio.industry
            },
            samples=samples,
            coa=COA,
            kinds=KINDS,
            gates=GATES,
            special=sorted(SPECIAL),
            topics=TOPICS,
            tax=read("auditguard-confirmation.json"),
            preview=company_review(samples[0])["ledger"][:4],
        )
    if op == "parse":
        audit = {}
        positions = {}
        return dict(
            sheets=sheets(a["name"], a["raw"], audit, positions),
            audit=audit,
            positions=positions,
        )
    if op == "prepare":
        return prepare(d, a["rows"])
    if op == "ap":
        rows = loads(a["text"]) if a.get("text") else read("data/synthetic.json")
        check(
            isinstance(rows, list) and 0 < len(rows) <= 500,
            "Use a JSON array of 1–500 invoice records",
        )
        return review_batch(rows, read("config/control_policies.json"))
    if op == "opening":
        bal = signed(a["rows"], COA | d.get("additional_accounts", {}))
        company_review(dict(d, opening_balances=bal))
        return bal
    if op == "reverse":
        t = d["transactions"][a["index"]]
        return lines(
            {
                k: -v
                for k, v in signed(
                    t["recorded"], COA | d.get("additional_accounts", {})
                ).items()
            }
        )
    r = company_review(d)
    if op == "trace":
        measure = a["measure"]
        proposed = a.get("proposed", False)
        coa = r["chart_of_accounts"]
        balances = r["adjusted_tb" if proposed else "unadjusted_tb"]
        sources = []
        for item in balances:
            account = item["account"]
            weight = effects({account: Decimal(1)}, coa)[measure]
            if not weight:
                continue
            postings = [
                dict(l, index=i)
                for i, t in enumerate(d["transactions"])
                for l in t["recorded"]
                if l["account"] == account
            ]
            if proposed:
                postings += [
                    dict(l, index=i, proposal=True)
                    for i, f in enumerate(r["findings"])
                    for l in f["adjustment"] or []
                    if l["account"] == account
                ]
            sources.append(
                dict(
                    account=account,
                    amount=weight * item["signed_balance"],
                    weight=weight,
                    opening=d["opening_balances"].get(account, 0),
                    postings=postings,
                )
            )
        amount = r["after" if proposed else "before"][measure]
        check(sum(x["amount"] for x in sources) == amount, "Trace does not reconcile")
        return dict(amount=amount, accounts=sources)
    if op == "xlsx":
        with TemporaryDirectory() as folder:
            write(folder, r, read("config/gaap_register.json"))
            wb = openpyxl.load_workbook(Path(folder) / "financial_workpaper.xlsx")
            write_sheet(
                wb,
                "Selected version",
                ["Version", "Company", "Scope"],
                [
                    [
                        a.get("version", "Working"),
                        d["company"],
                        "Educational only. Unadjusted TB = selected books. Adjusted TB = all remaining proposals, including rejected.",
                    ]
                ],
                {3: 70},
            )
            write_sheet(
                wb,
                "Applied corrections",
                ["Entry", "Source", "Account", "Debit", "Credit"],
                [
                    [
                        h["id"],
                        h["source"],
                        l["account"],
                        float(l["debit"]),
                        float(l["credit"]),
                    ]
                    for h in a.get("history", [])
                    for l in h["lines"]
                ],
            )
            write_sheet(
                wb,
                "Reviewer notes",
                ["Reference", "Note"],
                list(a.get("notes", {}).items()),
                {2: 75},
            )
            write_sheet(
                wb,
                "AP results",
                ["Invoice", "Vendor", "Decision", "Flags"],
                [
                    [
                        x["invoice_id"],
                        x["vendor_id"],
                        x["status"],
                        ", ".join(x["exception_codes"]),
                    ]
                    for x in a.get("ap", [])
                ],
                {4: 65},
            )
            write_sheet(
                wb,
                "Source trace",
                [
                    "Reference",
                    "Source",
                    "File and sheet",
                    "Row",
                    "Cell",
                    "Formula (text)",
                    "Saved value",
                    "Problem",
                    "Override",
                ],
                [
                    [
                        t["id"],
                        t["source"],
                        t.get("batch", "Manual or fixture"),
                        t.get("origin", {}).get("row", ""),
                        c.get("cell", ""),
                        c.get("formula", ""),
                        str(c.get("value", "")),
                        c.get("problem", ""),
                        str(c.get("override", "")),
                    ]
                    for t in d["transactions"]
                    for c in (t.get("origin", {}).get("cells") or [{}])
                ],
                {3: 40, 6: 48},
            )
            stream = BytesIO()
            wb.save(stream)
            return encode(stream.getvalue())
    if op == "apply":
        f = r["findings"][a["index"]]
        check(
            f["adjustment"] and f["status"] == "PROPOSED ADJUSTMENT",
            "No eligible adjustment",
        )
        return f["expected"]
    r["totals"] = {
        k: sum(x[k] for x in r["unadjusted_tb"]) for k in ("debit", "credit")
    }
    for t, f in zip(d["transactions"], r["findings"]):
        f["amount"] = sum(money(l.get("debit", 0)) for l in t["recorded"])
    return r


def dispatch(s):
    return dumps(run(loads(s)))
