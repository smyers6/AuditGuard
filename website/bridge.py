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


def sheets(name, raw):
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
                    "vba" not in k.lower()
                    and "externalLinks" not in k
                    and ".." not in k
                    and not k.endswith(".bin"),
                    "Embedded content blocked",
                )
                s = z.read(k).lower().replace(b"\0", b"")
                check(
                    b"<!doctype" not in s
                    and b"<!entity" not in s
                    and b'targetmode="external"' not in s,
                    "External references or entities blocked",
                )
        book = openpyxl.load_workbook(BytesIO(data), read_only=True, keep_links=False)
        result = {}
        for sh in book:
            check(
                (sh.max_row or 0) <= 10001 and (sh.max_column or 0) <= 40,
                "Sheet exceeds 10,000 records or 40 columns",
            )
            rows = []
            for row in sh:
                check(len(rows) < 10001 and len(row) <= 40, "Sheet too large")
                check(
                    all(c.data_type != "f" for c in row),
                    "Remove formulas before importing",
                )
                rows.append(
                    [
                        (
                            c.value.date().isoformat()
                            if hasattr(c.value, "date")
                            else c.value
                        )
                        for c in row
                    ]
                )
            if rows:
                result[sh.title] = rows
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
            errors.append(f"Row {i}: {e}")
    return dict(valid=out, errors=errors)


def run(a):
    op = a["op"]
    d = a.get("doc")
    if op == "init":
        samples = [
            read(f) for f in sorted(Path("data/financial/companies").glob("*.json"))
        ] + [read("auditguard-source.json")]
        return dict(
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
        return sheets(a["name"], a["raw"])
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
