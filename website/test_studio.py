import unittest, csv, os
from decimal import Decimal as D
from pathlib import Path
from io import BytesIO
import openpyxl
from website.bridge import run, encode
from financial.studio import industry, catalog, model, excel
from financial.source_review import audit_source, interpret


def example():
    return dict(
        company="Orchard Works",
        period_start="2026-01-01",
        period_end="2026-12-31",
        synthetic=True,
        currency="USD",
        materiality_benchmark="100000",
        transactions=[],
        opening_balances={},
        additional_accounts={},
    )


def event(i, a, b, value):
    return dict(
        id=f"JE-{i}",
        source=f"DOC-{i}",
        date="2026-01-31",
        kind="manual",
        recorded=[dict(account=a, debit=value), dict(account=b, credit=value)],
    )


def sample():
    d = example()
    d["transactions"] = [
        event(i, a, b, v)
        for i, (a, b, v) in enumerate(
            [
                ("Cash", "Common stock", 50000),
                ("Equipment", "Cash", 10000),
                ("Inventory", "Cash", 20000),
                ("Cash", "Revenue", 36000),
                ("COGS", "Inventory", 15000),
                ("Rent expense", "Cash", 6000),
                ("Depreciation expense", "Accumulated depreciation", 1500),
                ("Dividends", "Cash", 2000),
            ],
            1,
        )
    ]
    return d


class Studio(unittest.TestCase):
    def test_profiles(self):
        for name in industry:
            d = example()
            d["additional_accounts"] = catalog(name, "Detailed")
            m = model(d, dict(profile=name))
            self.assertTrue(all(x["value"] is None for x in m["rows"]))

    def test_zero(self):
        v = model(example(), dict(values={"Revenue": "0"}))["values"]
        self.assertEqual(v["Net income"], 0)
        self.assertIsNone(v["Cash"])

    def test_both_methods(self):
        for method in ["Direct", "Indirect"]:
            m = model(sample(), dict(method=method))["values"]
            for k, n in {
                "Net income": 13500,
                "Retained earnings": 11500,
                "Total assets": 61500,
                "Cash": 48000,
                "Operating cash": 10000,
                "Investing cash": -10000,
                "Financing cash": 48000,
                "Balance difference": 0,
                "Cash difference": 0,
            }.items():
                self.assertEqual(m[k], n, k)

    def test_preview(self):
        d = example()
        p = run(
            dict(
                op="studioImpact",
                doc=d,
                entry=event(1, "Equipment", "Cash", 10000),
                plan={},
            )
        )
        self.assertEqual(p["changes"]["Investing cash"], -10000)
        self.assertEqual(p["changes"]["Net income"], 0)
        self.assertFalse(d["transactions"])

    def test_unbalanced(self):
        d = sample()
        d["transactions"][0]["recorded"][0]["debit"] = 1
        with self.assertRaises(ValueError):
            model(d, {})

    def test_sign(self):
        a = audit_source(
            [
                ["Balance sheet", 2024, 2025],
                ["Accounts payable", 200, 100],
                ["Deferred revenue", 10, 20],
                ["Change in current liabilities", 0, 90],
            ],
            dict(rows=[1, 2, 3, 4], columns=list("ABC")),
            [],
        )
        self.assertIn("expected -90", a["issues"][0]["message"])

    def test_scan(self):
        a = audit_source(
            [["Balance sheet", 2024, 2025], ["Total assets", 100150]],
            dict(rows=[1, 2], columns=list("ABC")),
            [],
        )
        self.assertEqual(a["issues"][0]["level"], "Check extraction")

    def test_mixed(self):
        n = interpret(
            "Sold 40,000 components at $3000 each COGS $2500/unit", "A2", 1000, 2026
        )
        self.assertEqual(n["compare"]["product sales"], 120000)
        self.assertEqual(n["lines"][2]["debit"], 100000000)

    def test_export(self):
        for blank in [True, False]:
            w = openpyxl.load_workbook(BytesIO(excel(sample(), {}, blank)))
            self.assertEqual(
                w.sheetnames, ["Income", "Balance", "Cash flows", "Ratios", "Journal"]
            )
            self.assertEqual(w["Journal"].max_row, 1 if blank else 17)
            self.assertEqual(w["Income"]["D5"].data_type, "f")

    def test_sec(self):
        with open("research/issuers.csv") as f:
            records = list(csv.DictReader(f))
        self.assertEqual(len(records), 20)
        for r in records:
            result = audit_source(
                [
                    ["Balance sheet", int(r["Period"][:4])],
                    ["Total assets", r["Assets USD"]],
                    ["Total liabilities and equity", r["Liabilities and equity USD"]],
                ],
                dict(rows=[1, 2, 3], columns=["A", "B"]),
                [],
            )
            self.assertEqual(result["checks"], 1)
            self.assertEqual(result["issues"], [])

    @unittest.skipUnless(os.getenv("CASE_XLSX"), "Optional external case workbook")
    def test_case(self):
        import openpyxl

        data = Path(os.environ["CASE_XLSX"]).read_bytes()
        a = run(dict(op="parse", name="case.xlsx", raw=encode(data)))
        k = next(iter(a["sheets"]))
        w = openpyxl.load_workbook(BytesIO(data), data_only=True)
        count = 0
        for s in w:
            pos = a["positions"][s.title]
            for row in s:
                for c in row:
                    if type(c.value) in [int, float]:
                        self.assertEqual(
                            a["sheets"][s.title][pos["rows"].index(c.row)][
                                pos["columns"].index(c.column_letter)
                            ],
                            c.value,
                        )
                        count += 1
        self.assertEqual(count, 168)
        self.assertEqual(len(a["audit"][k]), 83)
        audit = audit_source(a["sheets"][k], a["positions"][k], a["audit"][k])
        self.assertEqual(len(audit["notes"]), 8)
        self.assertTrue({"E12", "E32"} <= {r["ref"] for r in audit["issues"]})
        d = example()
        d["additional_accounts"] = catalog("General", "Detailed")
        m = model(
            d,
            dict(
                scale=1000,
                values={k: str(x["value"]) for k, x in audit["inputs"]["2026"].items()},
            ),
        )
        self.assertEqual(m["values"]["Balance difference"], 3500)
