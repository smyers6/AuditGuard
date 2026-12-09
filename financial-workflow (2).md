# Financial accounting and workpaper workflow

## Architecture

```mermaid
flowchart TD
  A[Documented synthetic transaction] --> B[Input and journal validation]
  B --> C[Conditional expected entry and recorded entry comparison]
  C --> D[Proposed adjustment or hold / escalate]
  D --> E[Illustrative trial balance and statement effects]
  E --> F[Risk indicators, differences and workpapers]
  F --> G[Human reviewer and independent research]
```

The existing AP control workflow is separate. No automatic integration or double-booking from invoice review into the financial ledger.

## Worked example: company 04, prepaid insurance

Open `examples/financial/company-04/financial_workpaper.xlsx` or run `python -m financial data/financial/companies/company-04.json --mode company --out output/company-04`. Finding C04-04 has fictional source `FICT-DOC-C04-04`. The company paid $12,000 for 12 months of coverage starting October 1; three months elapsed at year-end. The recorded expense was $12,000 (credit cash). Under the supplied facts, consumed coverage is $3,000 and remaining coverage is $9,000. Conditional expected movement is debit insurance expense $3,000 and prepaid insurance $9,000, credit cash $12,000. Proposed AJE-C04-04: debit prepaid insurance $9,000; credit insurance expense $9,000. Cash does not change in the correction; assets and pretax income rise $9,000. Tax consequences are not calculated. Topic 340 is a research pointer, not a verified paragraph conclusion. Source-to-finding-to-adjustment-to-trial-balance traceability is available in the workbook. Inspect the contract and payment evidence, reperform the allocation, and have an independent controller review the adjustment. Recommend a prepaid coverage register and monthly close reconciliation. This is a proposed procedure; no evidence was actually inspected or posted.

## Supported mechanics

- Cash/credit sales and returns, collections, approved allowance/writes/recoveries and bank fees/interest; outstanding checks and deposits in transit require no additional book entry when already recorded.
- Inventory purchases, freight, returns and discounts; perpetual-style cost recognition with externally supported cost or FIFO/periodic weighted-average cost illustrations; restricted lower-of-cost/NRV for FIFO/average; shrinkage. No complete perpetual subledger, LIFO or retail costing.
- Accruals, payable/payroll settlements, prepaids, simple reversals; fixed assets, straight-line depreciation/amortization and simple disposals; debt movements, simple interest and current portion supplied by reviewer; simple equity/dividend transactions; supported warranty estimate arithmetic.
- Revenue: documented earned/unearned status and single uniformly delivered service with same-period start. Human establishes recognition criteria. No full ASC 606 contract allocation or revenue model.
- Journal tests: balance, account identifiers, period, amount threshold, round amount, period end, missing source/explanation/approval, segregation, manual revenue and retained earnings indicators. Repeated date/net entry fingerprints are review indicators, not proof of fraud.
- Illustrative financial statements compare actual supplied ledger to hypothetical acceptance of all supported proposed entries. No closing journal entries, actual approval or restatement. Cash-flow illustration reconciles calculated operating flow to independently categorized cash movements for restricted transaction types; otherwise no statement is generated. Unknown tax effects are blank.
- Materiality uses supplied benchmark × selected rate, then performance and trivial ratios. Gross absolute pretax changes and net pretax change are distinct; reclassifications and qualitative factors still matter. No automatic immateriality conclusion.

## Standards and assertions

The versioned `config/gaap_register.json` provides topic-specific coverage, source, evidence and escalation notes. Verify current authoritative FASB Codification and entity applicability before relying on any rule. Topic names/pointers without current paragraph verification are explicitly labeled. PCAOB references inform proposed audit procedure concepts only and apply in their own jurisdiction; the SEC materiality reference is for its context. These are not interchangeable with GAAP recognition rules. For detailed evidence, see https://pcaobus.org/oversight/standards/auditing-standards/details/AS1105 and https://pcaobus.org/oversight/standards/auditing-standards/details/AS2810. No audit procedures were performed on actual client evidence.
