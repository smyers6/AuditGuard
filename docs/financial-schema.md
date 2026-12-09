# Financial input schema (v2.0.0)

Synthetic USD only. Use `--mode review`, `generate`, or `company`. JSON is canonical. CSV and XLSX are equivalent interchange containers with header `record_type,payload_json`; XLSX sheet name is `FinancialInput`. Each row is `company` (one metadata object without transactions) or `transaction` (one JSON object). Use static cell values; formulas, macros and external links are not supported. See `data/financial/input_examples/`. No arbitrary Excel mapping or ERP export recognition is implied. Output folders must be new or empty.

## Transaction fields

- `id`: unique nonempty string; `kind`: exact transaction code; `date`: ISO YYYY-MM-DD, within the period. `currency`: USD (default USD for a standalone event).
- `source`: unique fictional document identifier; `evidence_confirmed`: Boolean true only if the supplied fictional facts are established. This is not document authentication.
- `facts`: kind-specific data, including positive `amount` for simple entries and required Boolean gate when applicable. The implementation lists all supported kinds and gates in `financial/engine.py`; see the worked inputs in `data/financial/scenarios.json`. No narrative guessing.
- `recorded`: list of `{ "account": "Cash", "debit": "100.00", "credit": "0.00" }` objects. Exactly one positive cent-precision side per line, known account, and equal total debit and credit. Explicit `[]` indicates independently established absence of a ledger entry, not missing information. Omit in initial-entry generation. For timing-only bank reconciling items, use `[]` and `already_recorded: true` to establish no additional book entry.
- Optional `description`, `prepared_by`, `approved_by`, `manual`, `notes` (data only), `prior_period`. Prior-period issues escalate. Journal testing uses supplied metadata, not verified permissions.
- Company-level transaction records combine multiple lines into one accounting event. Distinct documents representing components of one event must be modeled together, not duplicated across records. Duplicate source references escalate conservatively.

## Company fields

`synthetic: true`, `company` fictional name, `currency: "USD"`, `period_start`, `period_end`, `opening_balances` object of account names to signed amounts (debit positive, credit negative; balances must tie and be post-closing), `transactions` list, `materiality_benchmark` numeric input, optional `materiality_rate`, `performance_rate`, `trivial_rate`, `je_threshold` and `additional_accounts` mapping new account names to built-in classification strings (does not redefine built-in accounts or recognition rules). Defaults for threshold ratios are illustrative, not requirements. Nonzero opening P&L/distribution accounts are rejected. The engine does not prove the opening balance is authentic, complete or GAAP-compliant.

Use `financial.engine.COA` for available chart and classes. Assets and expenses typically have debit balances, liabilities/equity/revenue credit balances; contra-asset, contra-equity and contra-revenue movements offset the corresponding categories. Recorded entries are validated against actual signed movements, not forced to normal balances. Cash-flow analysis does not support custom accounts.

## Precision and controls

Numbers may be integer or decimal strings; input supports up to 6 decimal places and bounded amounts, calculated journal amounts round to cents, half up. Units and per-unit costs retain input precision until extended cost rounding. The complete engine reports Decimal amounts as JSON strings. Excel numeric values are display/analysis copies; canonical JSON and Python values are the reconciliation record. Formula cells in generated trial balance sheets check equality, not automatic approvals. Untrusted text is stored literally, and CSV exports neutralize leading formula triggers.
