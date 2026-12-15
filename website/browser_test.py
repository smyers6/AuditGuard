"""Run from repository root after build. Optional CHROME_PATH selects a local browser."""

import os, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path

p = sync_playwright().start()
b = p.chromium.launch(executable_path=os.getenv("CHROME_PATH") or None)
out = Path(tempfile.mkdtemp(prefix="auditguard-test-"))
print("Test artifacts", out)


def session():
    t = b.new_page(viewport={"width": 1440, "height": 940})
    t.set_default_timeout(45000)
    t.goto(Path("AuditGuard.html").resolve().as_uri())
    t.wait_for_selector("header")
    return t


t = session()


def shot(name):
    t.wait_for_timeout(250)
    t.screenshot(path=out / (name + ".png"), full_page=True)


def click(s):
    if t.locator("#jumpPage").is_visible() and s in t.evaluate("nav") and not t.locator("dialog[open]").count():
        t.select_option("#jumpPage",s)
        t.wait_for_timeout(300)
        return
    t.get_by_role("button", name=s, exact=True).first.click()
    t.wait_for_timeout(300)


import openpyxl, json
from pathlib import Path

t.on("dialog", lambda d: d.accept("Working") if d.type=="prompt" else d.accept())


def fill(k, v):
    t.locator("#" + k).fill(v)


def assertgood():
    msg = t.locator("#notice").inner_text()
    if msg:
        print("notice", msg)


shot("landing")
click("Create an engagement")
fill("name", "Prairie Print")
fill("cash", "21000")
click("Create company")
shot("empty")
click("Import records")
shot("upload")
w = openpyxl.Workbook()
w.active.append(["Notes"])
s = w.create_sheet("Entries")
s.append(["id", "date", "kind", "amount", "source", "condition", "currency"])
s.append(["A", "2026-03-13", "cash_sale", 325.10, "ABC", True, "USD"])
s.append(["A", "2026-03-13", "cash_sale", 325.10, "ABC", True, "USD"])
w.save(str(out / "in.xlsx"))
t.locator("dialog input[type=file]").set_input_files(str(out / "in.xlsx"))
t.select_option("#sheet", "Entries")
shot("mapping")
click("Validate records")
print(t.locator("dialog").inner_text()[:350])
click("Confirm educational posting")
click("+ Add transaction")
fill("amount", "750")
fill("source", "B2")
t.check("#gate")
shot("entry")
click("Review entry")
click("Confirm educational posting")
print(t.evaluate("r.before"))
assert float(t.evaluate("r.before.revenue")) == 1075.1
click("Temporary session")
click("Save on this device")
t.reload()
t.wait_for_selector("dialog[open]", timeout=40000)
shot("library")
click("Open")
assert float(t.evaluate("r.before.revenue")) == 1075.1
print("save passed")
click("Engagements")
click("Delete")
assert t.evaluate("books.length") == 0
click("Close")
click("Start walkthrough →")
click("End tour")
for j, name in enumerate(t.evaluate("nav")):
    click(name)
    if name == "Accounts payable":
        click("Run synthetic invoice set")
        t.wait_for_timeout(900)
        print("AP", t.evaluate("v.ap.length"))
    shot(str(j) + "-" + name.replace(" ", "-").replace("&", "and"))
    assertgood()
for w in [1280, 1024, 768, 390]:
    t.set_viewport_size({"width": w, "height": 850})
    click("Transactions")
    shot(str(w))
    print(w, t.evaluate("document.body.scrollWidth"))
click("+ Add transaction")
shot("phone-entry")
click("Close")
click("TaxGuard")
click("Open 2025 subscription case")
for i in range(2):
    click("Adjustments")
    t.locator("td button").first.click()
    click("Apply to new version")
click("TaxGuard")
print(t.locator("main").inner_text()[:380])
for i, a in enumerate(
    t.evaluate(
        "r.adjusted_tb.filter(x=>+x.signed_balance&&['expense','revenue'].includes(x.classification)).map(x=>x.account)"
    )
):
    m = json.load(open("website/auditguard-confirmation.json"))["tax_account_mapping"][
        a
    ]
    fill("cat" + str(i), m["category"])
    fill("proof" + str(i), m["evidence"])
fill("paid", "1000")
with t.expect_download() as d:
    click("Export TaxGuard files")
d.value.save_as(out / "review.json")
with t.expect_download() as d:
    click("Download confirmation")
d.value.save_as(out / "confirmation.json")
print("TAX EXPORTED")
click("Close")
t.set_viewport_size({"width": 1440, "height": 940})
t.locator(".brandbutton").click()
click("Explore a sample")
t.locator(".sample").first.click()
t.wait_for_selector(".strip")
shot("register")
click("Adjustments")
t.locator("td button").first.click()
shot("adjust")
click("Apply to new version")
shot("compare")
assert t.evaluate("book.versions[0].history.length===0 && v.history.length===1")
click("Workpapers")
with t.expect_download() as d:
    click("Download Excel")
d.value.save_as(out / "workpaper.xlsx")
wb = openpyxl.load_workbook(out / "workpaper.xlsx")
assert wb["Applied corrections"].max_row > 1
for i in range(10):
    click("+ Version")
assert t.evaluate("book.versions.length") >= 12
other = session()
assert other.evaluate("books.length") == 0
print("Independent session passed")
b.close()
p.stop()
