# AuditGuard statement research

## Scope

The SEC [Financial Statement Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) supply structured facts and labels as filed. The analysis used four filing quarters, [2025 Q4](https://www.sec.gov/files/dera/data/financial-statement-data-sets/2025q4.zip), [2026 Q1](https://www.sec.gov/files/dera/data/financial-statement-data-sets/2026q1.zip), [2026 Q2](https://www.sec.gov/files/dera/data/financial-statement-data-sets/2026q2.zip) and [2026 Q3](https://www.sec.gov/files/dera/data/financial-statement-data-sets/2026q3.zip).

The sample includes 23,546 filings by 7,226 distinct CIKs. Quarterly counts were 5,728, 5,684, 6,428 and 5,706. A CIK identifies a filer and can represent a fund or other reporting entity. This is a filing sample, not a census of worldwide listed companies. Filing dates and fiscal periods differ.

Run `python research/sec.py DIRECTORY` with the four downloaded archives. The script selects 10-K, 10-Q, 20-F and 40-F submissions with face-of-statement presentation rows. It counts each concept once per statement type and filing, excluding parenthetical rows. It combines tag names across versions. The frequency table retains tags found in at least 100 filings. Differences in extensions, presentation and tagging mean absence of a concept does not establish absence of a balance.

The issuer file links the annual filing for each of the 20 requested companies. It includes presentation-tag counts and selected consolidated USD facts. Values use the period end in the submission and exclude segmented or co-registrant values. A repeated same-key fact uses the last available occurrence. The software independently compares assets with liabilities plus equity for each of these 20 records. This is a structured-data review, without individual footnote assurance.

## Design decisions

Assets appeared in 23,427 filings and the operating cash-flow tag in 22,399. The primary view therefore makes both balance and cash reconciliation visible. Apple reported inventory and R&D concepts, while JPMorgan reported deposit and lending concepts. Wyndham's [annual report](https://www.sec.gov/Archives/edgar/data/1722684/000172268426000052/a2025annualreport.pdf) separately presents franchise and management fees. The industry profiles add distinct accounts with these uses in mind. Nonprofit labels are a supplemental teaching choice. Profiles use a common underlying ledger and do not reproduce specialized regulated reporting schedules.

## Classification guide

| Entry | Normal input | Statement impact |
|---|---|---|
| Revenue and other income | Positive credit balance | Increases earnings |
| Cost, expense and tax | Positive debit balance | Decreases earnings |
| Assets | Positive debit balance | Contra assets are negative |
| Liabilities and equity | Positive credit balance | Treasury stock is negative |
| Distributions | Positive debit amount | Reduces retained earnings |
| Operating, investing and financing flows | Positive receipts, negative payments | Reconciles ending cash |

Enter a summary amount OR its components. Each editable base row is additive. Use the amount for any residual in a general account when details are also present. Source-reported balances remain separate from ledger entries. Enter only amounts that exclude transactions already posted. The income tax line is entered, never inferred. Tax effects of corrections remain unknown unless entered. Indirect cash starts with net income and uses signed adjustments. The ledger bridge assigns the difference between actual operating cash and earnings to other operating adjustments. A noncash transaction produces no cash flow. Multi-purpose cash entries can require manual classification or separate entries.

## Boundaries

The educational engine uses USD, a common US GAAP-oriented chart and conditional screening. It does not certify US GAAP or IFRS compliance. No foreign exchange conversion, full IFRS presentation, automated consolidation or elimination, detailed EPS/dilution schedules, specialized statutory returns or automatic period roll-forward. Direct and indirect cash schedules rely on user classifications. The direct method groups general ledger operating cash under other operating cash. Source matches are limited to recognized English labels, layouts and patterns. Do not infer completeness from a zero difference. A dashboard or saved file does not constitute an audit opinion.
