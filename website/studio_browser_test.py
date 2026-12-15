"""Run on the built application. CASE_XLSX optionally points at the private case."""

from playwright.sync_api import sync_playwright
import os
from pathlib import Path

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_PATH") or None)
    t = browser.new_page(viewport={"width": 1440, "height": 950})
    t.goto(Path("AuditGuard.html").resolve().as_uri(), timeout=60000)

    def click(label):
        t.get_by_role("button", name=label, exact=True).first.click()
        t.wait_for_selector("body:not(.busy)")

    click("Build statements")
    t.fill("#name", "Synthetic example")
    t.fill("#cash", "50000")
    click("Create company")
    t.locator("#planGrid").get_by_label("Revenue", exact=True).fill("40")
    t.locator("#planStatus").filter(has_text="Unsaved").wait_for()
    t.set_viewport_size({"width": 390, "height": 820})
    assert t.get_by_label("Revenue", exact=True).input_value() == "40"
    t.set_viewport_size({"width": 1440, "height": 950})
    click("Save version")
    click("Enter journal")
    t.select_option("#presets", "equipment_purchase")
    t.locator(".entry input").nth(0).fill("10000")
    t.locator(".entry input").nth(3).fill("10000")
    t.wait_for_selector("#previewJournal table")
    assert "40,000.00" in t.inner_text("#previewJournal")
    assert not t.evaluate("doc().transactions.length")
    click("Review entry")
    click("Confirm educational posting")
    assert float(t.evaluate("r.before.cash")) == 40000
    if os.getenv("CASE_XLSX"):
        click("Import records")
        t.locator("#upload input").set_input_files(os.environ["CASE_XLSX"])
        click("Validate records")
        results = t.inner_text(".sourceResults")
        assert "E32" in results and "E12" in results and "Missing id" not in results
        click("Map 2026 to builder")
        click("Create statement version")
        t.locator("#planFoot").filter(has_text="3,500.00").wait_for()
        assert not t.evaluate("doc().transactions.length")
        assert t.evaluate("book.versions.some(x=>x.doc.transactions.length===1)")
    browser.close()
    print("Studio browser checks passed")
