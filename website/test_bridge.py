"""Run with python -m unittest website.test_bridge from the repository root."""

import unittest, json
from website.bridge import run, read, prepare, sheets, encode, company_review
from io import BytesIO
import openpyxl


class BrowserBridge(unittest.TestCase):
    def setUp(self):
        self.d = read("data/financial/companies/company-01.json")
        self.t = dict(
            id="XX",
            date="2026-01-02",
            kind="cash_sale",
            amount="12.30",
            source="X",
            condition=True,
        )

    def test_invalid(self):
        for k, v in [
            ("amount", "-1"),
            ("amount", "1.234"),
            ("amount", "NaN"),
            ("currency", "EUR"),
            ("date", "2026-02-30"),
            ("date", "2027-01-01"),
            ("id", "C01-01"),
            ("condition", False),
            ("source", ""),
            ("debit", "X"),
        ]:
            with self.subTest(k=k, v=v):
                self.assertTrue(prepare(self.d, [self.t | {k: v}])["errors"])

    def test_import(self):
        rows = prepare(self.d, [self.t, self.t])
        self.assertEqual(len(rows["errors"]), 1)
        self.d["transactions"] += rows["valid"]
        r = company_review(self.d)
        self.assertEqual(str(r["before"]["cash"]), "88012.30")
        self.assertEqual(r["before"]["accounting_equation_difference"], 0)

    def test_compound(self):
        rec = [
            dict(account="Cash", debit=2),
            dict(account="Receivables", debit=4),
            dict(account="Revenue", credit=6),
        ]
        t = self.t | dict(kind="manual", recorded=rec)
        self.assertTrue(prepare(self.d, [t])["valid"])
        rec[-1]["credit"] = 7
        self.assertTrue(prepare(self.d, [t])["errors"])

    def test_csv_json(self):
        self.assertEqual(
            sheets("t.csv", encode(b"id,date\n1,2026-01-01"))["CSV"][1][0], "1"
        )
        self.assertEqual(
            sheets("t.json", encode(json.dumps([self.t]).encode()))["JSON"][1][0], "XX"
        )
        with self.assertRaises(ValueError):
            sheets("a.json", encode(b"{}"))

    def test_xlsx(self):
        w = openpyxl.Workbook()
        w.active.append(["id"])
        w.create_sheet("Records").append(["source"])

        def parse():
            b = BytesIO()
            w.save(b)
            return sheets("input.xlsx", encode(b.getvalue()))

        self.assertEqual(len(parse()), 2)
        w.active.append(["=1+2"])
        self.assertIsNone(parse()["Sheet"][1][0])
        b = BytesIO()
        w.save(b)
        result = run(dict(op="parse", name="a.xlsx", raw=encode(b.getvalue())))
        self.assertEqual(result["audit"]["Sheet"][0]["problem"], "Missing saved result")
        self.assertEqual(result["audit"]["Sheet"][0]["formula"], "=1+2")

    def test_traces(self):
        for d in run(dict(op="init"))["samples"]:
            for proposed in (False, True):
                for key in (
                    "cash",
                    "assets",
                    "gross_profit",
                    "pretax_income",
                    "equity_including_recorded_income",
                    "accounting_equation_difference",
                ):
                    run(dict(op="trace", doc=d, proposed=proposed, measure=key))

    def test_sparse_sheet(self):
        w = openpyxl.Workbook()
        sh = w.active
        sh["B4"], sh["D4"], sh["F4"] = "amount", "flag", "unused"
        sh["B9"], sh["D9"] = 0, False
        sh["D10"] = "   "
        sh["B17"] = "=B9+1"
        sh["XFD1048576"].number_format = "0.00"
        b = BytesIO()
        w.save(b)
        x = run(dict(op="parse", name="sparse.xlsx", raw=encode(b.getvalue())))
        self.assertEqual(x["positions"]["Sheet"], dict(rows=[4,9,17],columns=["B","D"]))
        self.assertEqual(x["sheets"]["Sheet"], [["amount","flag"],[0,False],[None,None]])
        self.assertEqual(x["audit"]["Sheet"][0]["cell"], "B17")
        self.assertEqual(x["audit"]["Sheet"][0]["column"], 0)

    def test_oversize(self):
        with self.assertRaises(ValueError):
            sheets("big.csv", encode(b" " * 4000001))

    def test_corrections(self):
        r = company_review(self.d)
        for i, f in enumerate(r["findings"]):
            if f["adjustment"]:
                self.d["transactions"][i]["recorded"] = run(
                    dict(op="apply", doc=self.d, index=i)
                )
            else:
                with self.assertRaises(ValueError):
                    run(dict(op="apply", doc=self.d, index=i))
        self.assertEqual(company_review(self.d)["before"], r["after"])

    def test_all_samples(self):
        for d in run(dict(op="init"))["samples"]:
            r = run(dict(op="review", doc=d))
            self.assertEqual(r["totals"]["debit"], r["totals"]["credit"])
