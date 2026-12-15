# AuditGuard AI v2.0.0

**Local financial accounting, proposed adjusting entries, internal controls and audit workpapers.**

Accounts payable teams must reconcile invoices with authorized purchases and receipts, resolve missing documentation, identify duplicates, and protect vendor payment changes. AuditGuard AI is an educational prototype that separates objective accounting validation from agent-generated explanations. It produces structured workpapers and routes decisions to a human reviewer rather than authorizing payments.

**Synthetic data only.** Not an audit opinion, compliance certification, fraud detector, payment system or production-ready accounting application.

## New in v2.0.0 — financial accounting review

AuditGuard now models documented synthetic transactions, compares required and recorded ledger movements, and proposes balanced adjusting entries without posting them. A separate financial engine preserves the original accounts-payable workflow and its policy configuration.

- 55 conditional transaction models, including compound entries, prepayments, depreciation, FIFO/weighted-average cost, inventory valuation, revenue deferral, accruals, debt and equity; 30 named research-only transaction types. These are not 55 independently verified GAAP rules.
- 620 new synthetic cases across 124 independently authored patterns, with five variations per pattern; ten fictional company ledgers; 206 local automated tests, including all 33 original AP tests. See `examples/financial/evaluation.json` and `examples/financial/test_run.txt`.
- 620/620 exact expected status and entry matches; 505/505 applicable expected-entry comparisons; 290/290 proposed corrections; 775/775 nonempty entries balanced; 0/115 expected HOLD/ESCALATE cases bypassed. Ten company ledgers and 60/60 independent company-level checks passed; eight supported cash-flow examples reconciled. These are synthetic regression checks, not externally validated accuracy or assurance.
- Proposed-only adjustment ledger, opening/unadjusted/adjusted trial balances, simplified balance sheet, income statement, retained earnings and restricted indirect cash flows. All proposed adjustments are pending human review. No tax effects are assumed.
- GAAP topic register covering 32 requested topics, with separate audit/materiality references; source verification is partial, and each row identifies limitations. Complex accounting treatments escalate.
- JSON, CSV and XLSX input adapters for a documented financial interchange schema; no live ERP connection. Structured JSON/CSV and case-specific Excel workpapers.

### Run the financial engine

After installing the same Python requirements below, use the repository root and a fresh output directory:

```powershell
python -m financial data/financial/companies/company-01.json --mode company --out output/company-01
python -m financial data/financial/scenarios.json --mode review --out output/financial-review
python -m financial data/financial/scenarios.json --mode generate --out output/initial-entries
python -m evals.financial_eval
```

For Windows, replace `python` with `.\.venv\Scripts\python.exe` if using the virtual environment; on macOS/Linux use `.venv/bin/python`. Try `data/financial/input_examples/input.csv` or `input.xlsx` in company mode. These are structured interchange files, not arbitrary accounting spreadsheets.

Open the generated `financial_workpaper.xlsx`, `review.json`, `findings.csv` and `summary.md`. See [financial workflow](docs/financial-workflow.md), [financial schema](docs/financial-schema.md), [GAAP register](config/gaap_register.json), [limitations](docs/financial-limitations.md), and [pending Agent evals](evals/financial_agent_cases.json). The existing AP command below remains unchanged. Example workbooks, JSON review results, CSV findings and summaries are included for all ten fictional companies, plus the scenario-review workpaper.

Agent example: `Use $auditguard to review data/financial/companies/company-04.json, explain the prepaid insurance correction and prepare workpapers in output/agent-company04.` An authenticated Agent run has not been observed.

## Original AP workflow (retained)

- Three-way, line-level matching with Decimal calculations, cumulative partial receipts/invoices, and configurable tolerances.
- Exact and potential duplicate detection across supplied history and current batch.
- Vendor master, payment-profile change, approval, segregation-of-duties, cutoff, currency, documentation and credit memo controls.
- READY / HOLD / ESCALATE recommendations with risk classification, evidence, assertions, remediation and accountable owner.
- JSON, CSV and XLSX inputs; JSON/CSV output, management summary and six-sheet Excel workpaper.
- Reusable local Codex Skill, automated regression tests, and separate prewritten manual Agent evaluations.

## Quick start (Windows PowerShell)

Install Python 3.10+ from https://www.python.org/downloads/ if needed. Extract this ZIP, then open PowerShell in the `AuditGuard-AI` folder (the directory containing `auditguard/`, `config/`, `data/`). Run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m auditguard data/synthetic.json --out output/demo
.\.venv\Scripts\python.exe -m evals.software_eval
```

If `py` is unavailable, use `python` to create the venv. Commands use the venv interpreter directly; no PowerShell execution-policy change is required. Use a new empty output directory each run. The only external dependency is openpyxl (plus its dependency); installation needs internet unless already cached. Core review thereafter runs locally without an API key, subscription or credentials.

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -v
.venv/bin/python -m auditguard data/synthetic.json --out output/demo
.venv/bin/python -m evals.software_eval
```

To review CSV or XLSX, substitute `data/synthetic.csv` or `data/synthetic.xlsx` and use a different output folder. The nested evidence columns contain JSON text; this is a deliberately documented interchange format, not arbitrary ERP spreadsheets. To regenerate fixtures deterministically, run `python -m tests.generate_data` using the same interpreter. See [data dictionary](docs/data-dictionary.md).

## Agent Skill installation

Open the **extracted repository root** as a local Codex project. The Skill is already at `.agents/skills/auditguard/SKILL.md`. No copy, API key or separate paid integration is required for the Python engine. Start a new agent session; select the Skill using the available Skills picker or explicitly invoke `$auditguard` if supported. Verify the actual Skill path and engine invocation rather than relying on the agent's claim. Install the Python dependencies first. Example prompt:

> Use $auditguard to review the fictional invoices in data/synthetic.json. Use the installed virtual environment Python and save reports to a new directory output/agent-demo. Explain the findings and human escalation requirements without altering the generated decisions.

Codex availability depends on the user's client/account. The core Python workflow does not need Codex. For portable reuse, clone/copy the **whole repository**, not just SKILL.md; the Skill calls the project engine and configuration. Official documentation: [local project Skill path](https://developers.openai.com/api/reference/cli), [Skill structure](https://developers.openai.com/plugins/concepts/skills), [Agent Skill evaluations](https://developers.openai.com/blog/eval-skills), [desktop application](https://chatgpt.com/download/). Documentation reviewed December 2026. No actual Codex session was available in this build environment.

## Architecture

```mermaid
flowchart TD
    A[Structured synthetic evidence] --> B[File adapters and validation]
    B --> C[Deterministic Python controls and Decimal arithmetic]
    C --> D[Structured decisions and control evidence]
    D --> E[JSON, CSV, Excel workpapers]
    D --> F[Agent Skill interpretation]
    E --> G[Human review and approval]
    F --> G
```

Python calculates and determines the recommendation. The Skill reads the resulting workpaper and explains findings; it must not override deterministic results or execute financial actions. Risk is the maximum configured control severity, not a statistical prediction. The AP manager retains payment approval and exception resolution. See [control guide](docs/accounting-controls.md) and [limitations](docs/limitations.md).

## Example results and evidence

The included `examples/demo/` contains reports generated by the Python engine on the 120-record dataset. Open `audit_workpaper.xlsx` for Management, Transactions, Exceptions, Control detail, Control summary and Calculations. `reviews.json` is the machine-readable record; `transactions.csv` is a flat export; `management_summary.md` summarizes counts.

| Synthetic decision | Count |
|---|---:|
| READY (requires manager review) | 20 |
| HOLD (missing/invalid evidence) | 16 |
| ESCALATE (known exception) | 84 |

The default sample uses a December 2026 fictional USD period. The `config/control_policies.json` file sets period, monetary and quantity tolerances, duplicate lookback, partial policy, and fictional owners. Control logic and severity mapping live in `auditguard/controls.py`; only the documented settings are configurable in JSON. Do not change thresholds to suppress exceptions.

## Original AP verification

- 120/120 correct decisions and exact exception-code sets over 30 hand-authored patterns × 4 identities; 120 expected exception labels recovered; 0 unexpected labels; 0/20 clean records falsely flagged; 0/8 critical escalation failures.
- 33 original AP unittest methods passed locally, including a golden-case loop, cross-format parity, arithmetic, batch behavior, configuration, input errors and output formula-injection protections. `examples/software_eval.json` contains actual case-level results; `examples/test_run.txt` records the local test invocation.
- The dataset is deterministic, not independent holdout or real data. Results do not measure real-world accuracy, cost savings or audit assurance.
- **Agent evaluation not run.** Ten prewritten cases and an unfilled results template are in `evals/`; they require actual local Codex sessions. Python tests do not establish agent behavior.
- GitHub Actions configuration is included for Linux/Windows and Python 3.11/3.13; hosted CI has not run. No verified badge or claim of remote test success.

## Repository map

```text
.agents/skills/auditguard/   Skill and control reference
.github/workflows/          CI configuration
 auditguard/                deterministic engine, file adapters, reports, CLI
 config/                    fictional policy
 data/                      120 cases in three formats, expected codes, agent examples
 tests/                     independent fixture specification, generator, automated tests
 evals/                     software metrics and separate pending Agent evals
 examples/                  actual generated reports and local test evidence
 docs/                      controls, data model, limitations, provenance, publishing
```

## License and publication

The project uses the [MIT License](LICENSE). Third-party dependencies retain their own licenses. See [GitHub publication instructions](docs/publish.md). The original academic prototype was preserved separately and is not included in this publication package. No real financial information or personal details are required.

## Browser workspace

See the [offline build, walkthrough, validation results and limitations](website/README.md). The browser runs the same Python engine in a local worker. The original CLI remains independent.
