"""Creates a synthetic cached workbook and tests drag/drop through source trace."""

from playwright.sync_api import sync_playwright
import xlsxwriter, openpyxl, os, tempfile, base64
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO

out = Path(tempfile.mkdtemp(prefix="formula-"))
print(out)
buf = BytesIO()
w = xlsxwriter.Workbook(buf, {"in_memory": True})
s = w.add_worksheet("Summary")
s.write_formula("A1", "=Entries!F5", None, 350)
s = w.add_worksheet("Entries")
s.write_row(
    3, 1, ["id", "date", "kind", None, "amount", "source", "condition", "units", "price"]
)
for i in range(3):
    s.write_row(
        4 + i*2,
        1,
        [
            "X" + str(i),
            "2026-06-30",
            "cash_sale",
            None,
            None,
            "SOURCE-" + str(i),
            True,
            7,
            50,
        ],
    )
s.write_formula("F5", "=I5*J5", None, 350)
s.write_formula("F7", "=1/0", None, "#DIV/0!")
s.write_formula("F9", "=I9*J9", None, 1234567)
s.write_blank("XFD1048576",None,w.add_format({"bold":True}))
s.write("K6","  ")
w.close()
path = out / "Formula-Example.xlsx"
with ZipFile(buf) as z, ZipFile(path, "w") as f:
    for k in z.namelist():
        f.writestr(k, z.read(k).replace(b"<v>1234567</v>", b"<v></v>"))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH"))
    t = b.new_page(viewport={"width": 1440, "height": 940})
    t.on("pageerror", lambda e: print(str(e)[:100]))
    t.on("console", lambda e: print(e.text[:100]) if e.type == "error" else None)
    t.goto(Path("AuditGuard.html").resolve().as_uri())
    t.wait_for_selector("header", timeout=60000)
    t.set_default_timeout(6000)

    def click(name):
        t.get_by_role("button", name=name, exact=True).first.click()
        t.wait_for_timeout(300)

    def shot(n):
        t.screenshot(path=out / (n + ".png"))

    click("Create an engagement")
    t.fill("#name", "Manufacturing")
    click("Create company")
    click("Import records")
    data = t.evaluate_handle(
        """s=>{let dt=new DataTransfer();dt.items.add(new File([Uint8Array.from(atob(s),x=>x.charCodeAt(0))],'Formula-Example.xlsx'));return dt}""",
        base64.b64encode(path.read_bytes()).decode(),
    )
    t.dispatch_event("#upload", "drop", {"dataTransfer": data})
    t.select_option("#sheet", "Entries")
    assert t.locator(".sheetcell").count() == 3*8
    assert t.locator('[aria-label="amount row 5"]').input_value() == "350"
    shot("formulas")
    assert "Missing saved result" in t.inner_text(
        "dialog"
    ) and "#DIV/0!" in t.inner_text("dialog")
    t.fill('[aria-label="amount row 9"]', "350")
    click("Validate records")
    assert "Row 7: F7" in t.inner_text("dialog")
    print(t.inner_text("dialog")[:180])
    assert "2 balanced entries · 1 excluded" in t.inner_text("dialog")
    click("Confirm educational posting")
    click("Statements")
    assert float(t.evaluate("r.before.revenue")) == 700
    shot("statements")
    t.locator(".figure").first.click()
    t.wait_for_selector(".trace")
    shot("trace")
    click("X0")
    assert "=I5*J5" in t.inner_text("dialog")
    shot("origin")
    click("Close")
    click("General journal")
    click("Manual journal entry")
    t.fill('[aria-label="Debit"] >> nth=0', "400")
    t.fill('[aria-label="Credit"] >> nth=1', "400")
    assert "Balanced" in t.inner_text("#livebalance")
    click("Close")
    click("Workpapers")
    with t.expect_download() as dd:
        click("Download Excel")
    dd.value.save_as(out / "Test.xlsx")
    tab = openpyxl.load_workbook(out / "Test.xlsx")["Source trace"]
    assert str(tab["D2"].value) == "5" and tab["E2"].value == "F5"
    assert tab["F2"].value == "=I5*J5" and tab["F2"].data_type == "s"
    print(
        "PASS · saved results, edits, exclusions, source trace, live journal, workbook formula safety"
    )
