"""Run with a directory containing the four SEC quarterly archives."""

import sys, zipfile, csv, collections, io
from pathlib import Path
from decimal import Decimal

names = "Wyndham Apple Microsoft Amazon Walmart Target Costco Tesla Ford Coca-Cola Disney Netflix JPMorgan Goldman Berkshire ExxonMobil Pfizer AmericanTower Delta Salesforce".split()
firms = dict(
    zip(
        "1722684 320193 789019 1018724 104169 27419 909832 1318605 37996 21344 1744489 1065280 19617 886982 1067983 34088 78003 1053507 27904 1108524".split(),
        names,
    )
)
seen = set()
freq = collections.Counter()
sample = {}
reports = {}
total = 0


def rows(z, f):
    return csv.DictReader(
        io.TextIOWrapper(z.open(f + ".txt"), encoding="utf8", errors="replace"),
        delimiter="\t",
        quoting=csv.QUOTE_NONE,
    )


for quarter in ["2025q4", "2026q1", "2026q2", "2026q3"]:
    with zipfile.ZipFile(Path(sys.argv[1]) / (quarter + ".zip")) as z:
        sub = {
            r["adsh"]: r
            for r in rows(z, "sub")
            if r["form"] in ["10-K", "10-Q", "20-F", "40-F"]
        }
        tags = collections.defaultdict(set)
        for r in rows(z, "pre"):
            if (
                r["adsh"] in sub
                and r["stmt"] in ["BS", "CF", "IS"]
                and r["inpth"] == "0"
            ):
                tags[r["adsh"]].add((r["stmt"], r["tag"]))
        total += len(tags)
        for key, t in tags.items():
            rec = sub[key]
            cik = rec["cik"]
            seen.add(cik)
            freq.update(t)
            if cik in firms and rec["form"] == "10-K":
                reports[key] = rec
                sample[key] = {}
        for r in rows(z, "num"):
            k = r["adsh"]
            if (
                k in reports
                and not r.get("coreg")
                and not r.get("segments")
                and r["ddate"] == reports[k]["period"]
                and r["uom"] == "USD"
                and r["qtrs"] in ["0", "4"]
                and r["value"]
            ):
                sample[k][r["tag"]] = Decimal(r["value"])
        for k in list(reports):
            if k in tags:
                reports[k]["tags"] = tags[k]
        print(quarter, len(tags), len(seen), flush=True)
out = Path(__file__).parent
with open(out / "frequency.csv", "w") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow(["Statement", "Concept", "Filings"])
    for (s, t), n in freq.most_common():
        if n >= 100:
            w.writerow([s, t, n])
with open(out / "issuers.csv", "w") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow(
        [
            "Company",
            "CIK",
            "Period",
            "Source",
            "BS tags",
            "IS tags",
            "CF tags",
            "Assets USD",
            "Liabilities and equity USD",
            "Net income USD",
            "Operating cash USD",
            "Selected concepts",
        ]
    )
    for k, r in sorted(reports.items()):
        c = r["cik"]
        t = r["tags"]
        d = sample[k]
        w.writerow(
            [
                firms[c],
                c,
                r["period"],
                f"https://www.sec.gov/Archives/edgar/data/{c}/{k.replace('-','')}/{k}-index.html",
                *[sum(a == s for a, b in t) for s in ["BS", "IS", "CF"]],
                *[
                    d.get(x, "")
                    for x in [
                        "Assets",
                        "LiabilitiesAndStockholdersEquity",
                        "NetIncomeLoss",
                        "NetCashProvidedByUsedInOperatingActivities",
                    ]
                ],
                ", ".join(
                    sorted(
                        {
                            b
                            for a, b in t
                            if any(
                                x in b
                                for x in [
                                    "Premium",
                                    "Franchise",
                                    "Deposit",
                                    "Loan",
                                    "Inventory",
                                    "ResearchAndDevelopment",
                                    "Aircraft",
                                    "Subscription",
                                    "Underwriting",
                                    "Rental",
                                    "Royalty",
                                    "InterestIncome",
                                    "OilAndGas",
                                    "ContractLiability",
                                ]
                            )
                        }
                    )[:10]
                ),
            ]
        )
print(
    total,
    len(seen),
    len(sample),
    set(names) - {firms[x["cik"]] for x in reports.values()},
)
