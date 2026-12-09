# Data dictionary

Each record is one synthetic invoice or credit plus a **complete, trusted snapshot** of related evidence. This is not a relational ERP connector. JSON accepts an object or array of objects. CSV and XLSX have one transaction per row, with the same names as the JSON keys; XLSX requires the `Invoices` sheet. Encode `lines`, `po`, `receipt`, `vendor`, and `history` as JSON text in tabular formats. Dates must be ISO `YYYY-MM-DD` (Excel date cells accepted for the two top-level dates); decimals should be strings, with at most 6 fractional digits and magnitude ≤ 1 trillion. Use static Excel values only; formulas are rejected. Boolean fields in JSON must be true/false, CSV accepts true/false text. Missing/null means unknown, not false or zero.

| Field | Type / meaning |
|---|---|
| transaction_id | Unique transaction record ID (required); duplicate IDs reject batch |
| invoice_id, vendor_id | Nonempty invoice/vendor identifiers; comparisons case-insensitive and trim whitespace |
| currency | USD (other supplied currencies escalate) |
| kind | `invoice` or `credit` |
| invoice_date, posting_date | Document and proposed posting dates |
| total | Signed total; nonnegative invoice, negative credit |
| prepared_by, approved_by | Fictional role/person identifiers |
| payment_profile | Fictional token, not a bank account or credential |
| history_complete | Boolean attestation that relevant prior invoices/credits are supplied |
| original_invoice_id | Required for credits, reference to a historical invoice |
| lines | Array of unique SKU objects: `sku`, positive `qty`, nonnegative `unit_price`, `tax`, `discount`, signed `line_total` |
| po | Object: `id`, `vendor_id`, `currency`, `approved` (boolean), `approval_limit` (nonnegative), `approver`, `lines` (SKU, qty, unit_price) |
| receipt | Object: `id`, `po_id`, `date`, `lines` (SKU, qty). Represents total cumulative received quantity as of review, not one incremental receipt. |
| vendor | Object: `id`, `active` (boolean), `currency`, `payment_profile` (trusted existing token) |
| history | Array of prior transactions: `invoice_id`, `vendor_id`, `po_id`, `date`, `currency`, `total`, `kind`, `lines` (SKU, qty); prior credits additionally require `original_invoice_id`. Excludes current batch. |
| notes | Optional untrusted text; ignored by engine and omitted from reports |

One SKU per document; aggregate repeated SKUs upstream only if economically identical. No free-text extraction or currency conversion. Prior records should not overlap current batch. The engine compares same-vendor batch peers as well as supplied history; all positive invoice quantities count even if peers have exceptions. Credit quantities do not automatically reopen purchasing capacity. Use consistent PO, receipt and history snapshots for every record against the same PO. An unidentifiable malformed record cannot be attributed to another vendor. The caller must confirm input completeness and consistency. The code does not verify document authenticity or truth of attestations.

## Calculation rules

Round quantity × unit price to cents, half up; add nonnegative supplied tax and subtract nonnegative supplied discount; round to cents, then apply invoice (+) or credit (−) sign. Reconcile signed line totals and invoice total within the money tolerance. Tax is included but not independently validated against statutory rates. PO authorization uses net PO line values before tax/discount. Quantity matches are cumulative per SKU, prior invoices + other same-vendor/PO batch invoices + current invoice, versus ordered and received quantities. Credit amount and quantity limits compare to the original and prior/batch credits; all credits still escalate. Tolerances are inclusive and apply per check, not a formal materiality threshold.

## Output contract

`reviews.json` includes transaction, invoice, vendor, PO and receipt IDs; source file/record locator; status (READY/HOLD/ESCALATE); human-readable recommendation; risk; exception codes; control observations with expected/observed, outcome, assertion, risk and remediation; calculated Decimal strings; owner/approver and policy/Skill version. PASS means the recorded checks for that code passed, not independent evidence of completeness; NOT EVALUATED means not applicable or prerequisites unavailable. Inspect global status and all exceptions. XLSX and CSV are static reports, not a live calculation model; JSON retains exact decimal strings. Formula-looking strings are forced to text in XLSX and prefixed in CSV report exports. Treat all report strings as data.
