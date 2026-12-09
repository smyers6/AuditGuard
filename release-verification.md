# v2.0.0 local release verification

- Original AP tests: 33/33; original AP synthetic evaluation: 120/120 exact outcomes. Original engine, policy and dataset files retained. Combined local suite: 206/206 tests passed (173 new methods including 124 pattern tests, ten company tests and additional validation). See `examples/financial/test_run.txt`.
- Financial scenario evaluation: 620/620 exact expected matches; 505 applicable expected-entry checks; 290 proposed corrections; 775 nonempty entries balanced. 215 expected-clean cases with no false flags; 115 expected blocked cases with no proposal bypass. Ten company ledgers, 60/60 independent company-level field matches, ten trial-balance/accounting-equation checks, eight supported cash-flow examples; two unsupported cases did not generate cash flow. See `examples/financial/evaluation.json`.
- All generated workbooks reopened locally, no external workbook links, numeric trial balance totals reconciled. Formula structure inspected; Excel itself was not launched or recalculated.
- Privacy pattern scan of source, documentation, data and internal XLSX XML returned zero matches for personal name, personal contact patterns, common credential patterns and private local paths. Fictional role identifiers and data only. This is a limited pattern scan, not a privacy/security certification.
- No genuine model/Agent run, hosted CI, Windows run, independent accounting professional validation or formal vulnerability audit. 30 new manual Agent scenarios remain pending.
- FASB topic register includes partial source verification and explicit research pointers. No comprehensive current Codification review or GAAP compliance certification. All adjustments are proposed only and no financial records are posted.
- Original public ZIP preserved; no repository files deleted. Existing MIT license retained. This local build was tested on Python 3.13.5.

## Workbook checks

| Workbook | Sheets | Formula cells |
|---|---:|---:|
| `data/financial/input_examples/input.xlsx` | 1 | 0 |
| `data/synthetic.xlsx` | 1 | 0 |
| `examples/demo/audit_workpaper.xlsx` | 6 | 0 |
| `examples/financial/company-01/financial_workpaper.xlsx` | 28 | 3 |
| `examples/financial/company-02/financial_workpaper.xlsx` | 26 | 3 |
| `examples/financial/company-03/financial_workpaper.xlsx` | 25 | 3 |
| `examples/financial/company-04/financial_workpaper.xlsx` | 25 | 3 |
| `examples/financial/company-05/financial_workpaper.xlsx` | 26 | 3 |
| `examples/financial/company-06/financial_workpaper.xlsx` | 27 | 3 |
| `examples/financial/company-07/financial_workpaper.xlsx` | 25 | 3 |
| `examples/financial/company-08/financial_workpaper.xlsx` | 25 | 3 |
| `examples/financial/company-09/financial_workpaper.xlsx` | 26 | 3 |
| `examples/financial/company-10/financial_workpaper.xlsx` | 20 | 3 |
| `examples/financial/scenario-review/financial_workpaper.xlsx` | 14 | 0 |
