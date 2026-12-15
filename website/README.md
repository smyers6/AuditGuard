# AuditGuard browser workspace

Download AuditGuard.html to disk and open it in a current desktop Chrome or Edge browser. The page includes Python, the accounting packages and workbook libraries. Allow time for the local runtime to start. A chat or cloud preview that blocks scripts or workers cannot run it. Use the same file path and browser for saved work. Back up before moving the file.

## Five-minute walkthrough

1. Start the walkthrough. The manufacturing ledger contains three supported proposals. The Original tab stays intact when you post activity.
2. Add a fictional cash sale for 250.00 with source DEMO-15. Confirm that the sale is earned, review both lines and confirm educational posting. Open Cash in the general ledger by searching for Cash.
3. Open Adjustments and inspect C01-03. Compare the evidence, recorded accounts and expected accounts. Confirm an eligible educational correction to create an Adjusted tab. Compare shows the parent and selected version. Select Original to include the cash sale in the difference.
4. Run the separate synthetic invoice set in Accounts payable. Inspect an exception, then download Excel from Workpapers. Selected books appear as Unadjusted Trial Balance. Adjusted Trial Balance includes every remaining proposal, even those marked rejected. Use the Applied corrections and Reviewer notes tabs to distinguish actual simulation choices.
5. Open the 2025 subscription sample from TaxGuard. Review and apply both eligible changes. The bundled auditguard-confirmation.json documents the independent fictional tax assumptions for this case only. Export both JSON files. In a separate TaxGuard checkout, run the following command.

```sh
python -m taxguard.integration_demo --report review.json --confirmation confirmation.json
```

## Import contract

Use Import records to download the period-specific CSV template. XLSX can contain multiple worksheets. Choose one at a time. JSON accepts an array of transaction objects or a transactions property. Required columns are id, date (ISO), kind and source. Use a positive amount with at most two decimals for simple models. Set condition to true only with support for the displayed condition. For a recorded difference, provide debit and credit account names. For a compound journal use a recorded array of account, debit and credit objects. Special models need a facts object matching financial/engine.py. Nested cells in CSV and XLSX use JSON text. Use a unique id and source. Keep original source files separately. XLSX formulas are read as text alongside Excel’s last saved values. Recalculate and save in Excel before importing. Cached results can be outdated. A missing result or an Excel error in a mapped data cell excludes that row until you enter a replacement in the import copy. Overrides do not recalculate dependent formulas. Inspect formulas before validating. Active content, macro-enabled workbooks and external relationships are blocked. The Source trace workpaper writes formulas as literal text.

Click an income statement or balance sheet amount for the account contributions, then select a journal reference for the original source. A source row, formula, evidence reference or manually attached document is shown when available. The full workbook is not retained. General journal → Edit lines saves revised entries to a new version and records the reason. Adjusted lines must be revised from their parent.

The landing page follows C01-03 in the fictional manufacturing case. Its preview uses the real engine with only the equipment correction applied. Select the underlined pretax amount to inspect the accounts, journal lines and original evidence. The five stage buttons and arrows control the document at all screen widths. Use the Needs review filter in Transactions to isolate entries with exceptions. No preview changes post to an engagement.

## Build and deployment

From the repository root, use Node 22 or later, npm and Python 3.11 or 3.12. Install requirements in a virtual environment.

```sh
python3 -m pip install -r requirements.txt
npm ci
npm run build
python3 -m http.server 8080 --directory dist
```

Serve dist/index.html on an authorized static host. Allow JavaScript, blob workers and WebAssembly. Serve only dist, with HTTPS and compression. No API keys, user accounts or application server required. Figma Make lifecycle files install dependencies and build the same static export. The Figma environment supplies PORT. Publication and hosting costs are unverified.

## Architecture and limitations

The JS interface keeps independent version snapshots and optional IndexedDB storage. The first change to Original or a parent creates a child. Other edits update the current working copy until you branch. Correcting a recorded entry substitutes the expected lines in a new version and preserves the earlier lines and AJE history separately. The Python worker processes structured data, validates supported entries, runs company_review or review_batch and generates workpapers using openpyxl. Manual journal entries have no model-based accounting assurance. AP invoice tests are separate from the general ledger. The UI does not send records to AI, analytics or a live ledger.

Use synthetic data only. Temporary sessions are the default. Saved data is unencrypted and shared inside the same browser profile and origin. Browser storage limits and file origin behavior vary. Download a backup before clearing storage. Restore accepts trusted backups only and requires rerunning AP checks. Attachments are opaque, not scanned or authenticated. There is no live collaboration or cross-device synchronization. There has been no independent security or accessibility audit.

The common chart has simple industry extensions. Fiscal and reporting boundaries share one date range. Opening lines use the editor. Bulk editing supports an editable import grid and pasted CSV. Reconciliation compares individual reported measures. The sampling utility is systematic and nonstatistical. Cash-flow and retained earnings illustrations include all remaining proposals. Notes are free text. Evidence does not undergo OCR or document interpretation. There is no full ERP mapping, standalone PDF reporting, arbitrary journal spreadsheet normalization, full accounting-standard coverage or audit opinion. The 2025 TaxGuard adapter requires separate human evidence and can reject unsupported mappings. No real payments, filings or tax advice.

## Verification

```sh
python -m unittest discover -s tests
python -m unittest website.test_bridge
python -m pip install playwright
python -m playwright install chromium
python website/browser_test.py
python -m pip install xlsxwriter
python website/formula_browser_test.py
```

A CHROME_PATH override can point at local Chromium. Browser tests write only to a temporary directory. The original regression suite ran before and after integration with 206 passing tests each time. Nine additional bridge tests passed, including reconciliation across statement measures. They cover malformed and oversized inputs, duplicate references, dates, currency, balance, formulas, correction eligibility and sample reconciliation. Local Chromium exercised a two-sheet XLSX import, duplicate exclusion, manual entry, persistence and deletion, AP checks, 12 versions, a second isolated context, adjustment comparison, Excel download and TaxGuard exports. The exported JSON pair passed TaxGuard commit 340a865 for the supplied 2025 fixture. The updated workbook includes an additional Source trace worksheet. Mobile and tablet widths checked were 390, 768, 1024 and 1280 pixels alongside 1440 desktop. These checks do not cover all controls, all browsers, live publication or Agent Skill evaluations.

One native Python run using repeated fictional credit sales with distinct sources took 0.018, 0.154, 0.801 and 2.580 seconds at 100, 1,000, 5,000 and 10,000 records. These are single engine runs, not browser or file processing guarantees. Browser imports are capped at 4 MB, 10,000 rows and 40 columns. Larger copies and exports can use considerable memory. Pagination shows 50 rows at a time.

## Design review

The editable Figma file contains 16 foundation components plus 18 desktop and 18 mobile frames. It is a prototype. The running HTML is the functional reference.

- Taste Skill 952435f supplied fintech palette options. Teal on paper fit the brief. Copy lint targeted the template. Visual checks used actual Chromium captures.
- Impeccable 98f0b42 supplied design guidance. The 4.13.8 detector scanned source with regex checks only. Visual review prompted explicit debit and credit labels, visible focus and mobile improvements.
- Unslop 896748a ran its snapshot utility. Manual review covered spacing, color, the ledger mark, copy, type, layout, details, visuals and motion. The revised phone register displays amount and review status immediately. A real ledger replaced decorative imagery. Motion is limited to control feedback.
- UI UX Pro Max 8b1c526 generated a dense application shell recommendation. The filterable table, navigation and record detail pattern were adopted. Dark OLED colors were rejected to preserve the requested paper surfaces.
- Skill directories were installed as workspace copies from cloned source. No account-wide installation or Figma-native execution is claimed. The 21st.dev plugin repository was inspected. No API_KEY_21ST was available, so no authentication, discovery or component invocation occurred.

## Attribution

AuditGuard uses the repository MIT license. The 2025 case and confirmation are from TaxGuard (see TaxGuard-LICENSE). The offline build bundles Pyodide 0.27.7 (MPL 2.0, https://github.com/pyodide/pyodide/tree/0.27.7), CPython (PSF), openpyxl (MIT) and et_xmlfile (MIT). No design tool source is shipped in this application.

## Editorial frontend

Manrope (SIL OFL 1.1), GSAP 3.13 and ScrollTrigger are packaged from npm for offline use. See https://gsap.com/standard-license/. No server rendering, frontend framework or external UI service is required. The Python worker supplies the accounting figures. The current interface builds with npm ci and npm run build as above.

## Sparse Excel sheets

The first nonblank row is the header. The importer skips whitespace, formatting-only cells, blank rows and columns with no data beneath the header. It applies the size limits to retained rows and columns. A zero, a Boolean or a formula with a missing saved result still counts as content. Excel row numbers and column letters stay attached to source records. Column mapping starts collapsed when all required reference fields are matched. Expand it to review or override assignments.

## Financial report preview

For compact XLSX reports up to 500 retained rows with statement headings or standard percentage formats, the import dialog shows original values before mapping. The preview groups recognized statement headings followed by numeric years, shows Excel references, and surfaces descriptions with dollar amounts or rates for manual review. Expand a number for the saved result and available formula. Mixed units, text dashes, and descriptions require human interpretation. The reader does not post a report or infer missing journals. Use the transaction mapper for structured data.

## Statement studio

1. Open the downloaded HTML in desktop Chrome or Edge. Use fictional records and wait for the offline Python runtime. Choose Build statements, enter a company and period, and select the industry and detail level.
2. Enter incremental signed amounts in Base input. Omitted amounts are blank and partial totals use populated lines. Enter ordinary operating costs as positive and contra balances as negative. Save version before switching screens. Click an account label to change its display name or order. Click a subtotal to hide its immediate input lines. Select a combined number to inspect the contributing amount and journal links.
3. Enter journal launches the manual editor. Select an account pair, verify the date, source and cash class, fill balanced lines and review the before/after impact. Review entry and Confirm educational posting are separate. A draft does not change any balances. A manually created entry is subject to review. Builder combines the base with posted activity. Statements, GAAP review and Workpapers use the underlying ledger only.
4. Compare versions includes the base inputs. New period starts a blank monthly, quarterly or annual version on the first of a month. Carry forward verified opening amounts manually. New period retains the chart and settings. The original date fields also support custom periods.
5. Upload a report and select Validate records. Recognized reports use source checks without ledger IDs. Map a year, verify extracted values and create a separate statement version. Cash and distributions require sign review. The dash convention is called out explicitly. A retained earnings opening balance needs prior-year support. The mapping preserves the original engagement version. Proposed narrative entries are gross event drafts. Avoid posting them on top of amounts the statements already include.
6. Choose the Journal sheet for grouped entries with ID, Date, Account, Debit and Credit. Use Validate journal groups, check exclusions, then confirm. Use Load template inputs for AuditGuard base-input templates without ledger balances. Choose the matching industry and method. Names in exported Excel files are canonical. Excel formulas link combined amounts and statement totals. The journal and ledger values in that export are snapshots, so re-export from the app after changing a journal.
7. A text PDF or English scan up to 20 MB is reviewed one page at a time. Check the original beside extracted text, correct split or merged amounts and confirm OCR. Use a statement heading and consecutive four-digit year labels above the amounts for numeric comparisons. Save the source review before moving to a new page. Complex layouts, text mixed with scanned sections and unusual currency formatting can need transcription. Print / PDF uses browser printing for the visible view. Use Workpapers for the Excel audit report.
8. Sessions start temporary. Choose Save on this device or download an engagement backup before closing. Use a fresh file path for a new build and restore a backup to migrate. See the research notes for assumptions and limitations.

The previous software's transaction field contract still applies to structured event imports. Blank-template exports, the independent builder, and report checks are additional paths. This release does not schedule recurring journals, generate automatic closing journals, offer arbitrary formula overrides or resizable worksheet columns, or infer arbitrary narratives.

## Testing

Run the commands below from the repository root after building. Set CHROME_PATH to a Chromium executable if Playwright browsers are not installed. Set CASE_XLSX to a local private fixture to enable the optional case regression. Do not commit the workbook.

```sh
python -m unittest discover -s tests
python -m unittest website.test_bridge website.test_studio
python website/browser_test.py
python website/layout_test.py
python website/formula_browser_test.py
python website/studio_browser_test.py
```
