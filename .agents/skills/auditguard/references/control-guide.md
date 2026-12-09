# Control interpretation and human decision rights

These rules are illustrative fictional policies, not required audit procedures or a statement of GAAP compliance. Assertions are indicative links to financial reporting risks; a finding is not proof of a misstatement or fraud.

| Code | Test / control objective | Human response |
|---|---|---|
| INPUT, DOCUMENTS | Typed required fields and complete prior-history assertion; no guessing | AP clerk obtains or corrects evidence; no payment recommendation |
| REFERENCES | Vendor, PO, receipt and item identity | Manager reconciles source documents |
| MATH | Decimal line and total recalculation, stated line sum, discount/sign checks | Resolve financial discrepancies |
| PRICE, QUANTITY | PO unit price and cumulative invoiced quantity versus PO and receiving snapshot | Reconcile all receipts and invoices; investigate overbilling |
| DUPLICATE | Same normalized vendor/invoice ID; or same vendor, PO, currency, amount and kind within date window | Investigate both exact and potential matches; not proof of duplicate |
| VENDOR | Active vendor and matching trusted master identity | Verify vendor master independently |
| PAYMENT_PROFILE | Invoice profile token differs from trusted master token | Critical: documented independent verification via existing contact AND manager release approval; never use the new invoice contact |
| AUTHORIZATION | Approved PO and net PO value within approval limit | Verify authorization and limits |
| SEGREGATION | Preparer differs from invoice and PO approvers | Obtain independent review |
| CUTOFF | Posting in configured period, source dates no later than posting, prior-period receipt flag for invoices | Review accruals, cutoff and documentation; do not post |
| CURRENCY | USD only; no implicit conversion | Resolve currency discrepancy |
| CREDIT_REVIEW, CREDIT_AMOUNT | Human review of negative credit and cumulative original-invoice amount/quantity limit | Verify reference, prior credits and proper accounting; do not net or post |

Risk × ambiguity: low-risk complete records may receive a review recommendation, incomplete evidence triggers HOLD, and known high/critical exceptions trigger ESCALATE even when information is missing. Human payment authorization remains required in every case. Severity is a categorical policy maximum (Low/Medium/High/Critical), not a probability or quantitative financial-loss estimate.
