
# AuditGuard AI v2.0.0

An open-source AI Agent Skill and Python accounting engine designed to support financial accounting, GAAP-oriented screening, internal control testing, and audit documentation.

## Overview

AuditGuard AI combines deterministic Python calculations with AI-assisted accounting analysis to identify potential financial misstatements, generate proposed correcting journal entries, reconcile financial statements, and produce structured Excel audit workpapers.

The project is designed for accounting students, educators, and developers exploring the intersection of accounting, auditing, automation, and artificial intelligence.

## Key Features

### Financial Accounting
- Automated debit and credit generation
- Compound journal entry validation
- Proposed correcting and adjusting journal entries
- General ledger processing
- Unadjusted and adjusted trial balances
- Simplified financial statement generation
- Financial statement impact analysis

### GAAP-Oriented Screening
- Reference library covering 32 ASC topics
- Revenue recognition screening
- Inventory valuation analysis
- Fixed asset capitalization and depreciation
- Prepaid expense adjustments
- Accrued liability identification
- Credit loss allowance calculations
- Debt classification screening
- Escalation of complex accounting matters

### Audit and Internal Controls
- Three-way invoice matching
- Duplicate invoice detection
- Vendor master validation
- Segregation of duties testing
- Payment-profile change escalation
- Purchase authorization testing
- Accounting-period cutoff screening
- Configurable materiality calculations
- Financial statement assertion mapping
- Suggested audit procedures

### Automated Workpapers
- Excel workbooks containing up to 28 worksheets
- General ledger and trial balance documentation
- Proposed adjusting entries
- GAAP findings register
- Financial statement analysis
- Summary of audit differences
- Internal control exceptions
- Materiality analysis
- Management recommendations
- Human review requirements

## Development and Testing Results

| Metric | Result |
|---|---:|
| Combined synthetic scenarios | 740 |
| Financial accounting scenarios | 620 |
| Accounts payable scenarios | 120 |
| Financial accounting scenario patterns | 124 |
| Automated software tests passed | 206 |
| Conditional transaction models | 55 |
| Fictional company datasets | 10 |
| Proposed correcting entries evaluated | 290 |
| Maximum financial workpaper worksheets | 28 |

## Synthetic Financial Accounting Evaluation

| Evaluation | Result |
|---|---:|
| Expected scenario outcomes | 620/620 |
| Expected journal entry matches | 505/505 |
| Correcting entry matches | 290/290 |
| Nonempty journal entries balanced | 775/775 |
| Independent company-level checks | 60/60 |
| Company trial balance reconciliations | 10/10 |
| Supported cash flow reconciliations | 8/8 |
| Original accounts payable regression tests | 33/33 |

These results reflect synthetic software testing within the supported accounting models. They do not establish comprehensive GAAP compliance or real-world audit accuracy.

## Example Accounting Workflow

A fictional company pays $12,000 for an annual insurance policy and incorrectly records the entire amount as an expense.

After three months, AuditGuard calculates:

- Appropriate insurance expense: $3,000
- Remaining prepaid insurance: $9,000
- Expense overstatement: $9,000
- Asset understatement: $9,000

### Proposed Adjusting Journal Entry

| Account | Debit | Credit |
|---|---:|---:|
| Prepaid Insurance | $9,000 | |
| Insurance Expense | | $9,000 |

### Financial Statement Impact

| Account or measure | Adjustment |
|---|---:|
| Total assets | +$9,000 |
| Operating expenses | -$9,000 |
| Pretax income | +$9,000 |
| Cash | No change |

The accounting engine calculates the proposed correction and generates supporting documentation for human review.

## Fictional Company Examples

The repository includes ten synthetic accounting environments:

1. Manufacturing
2. Retail
3. Software subscriptions
4. Professional services
5. Restaurants
6. Wholesale distribution
7. Construction services
8. E-commerce
9. Technology equipment
10. Transportation

These examples demonstrate accounting transactions, intentional misstatements, proposed adjustments, trial balance reconciliation, and financial statement analysis.

## System Architecture

Financial transaction data
    -> Python accounting calculations
    -> Accounting exception screening
    -> Proposed adjusting journal entries
    -> Adjusted trial balance
    -> Financial statement impact analysis
    -> Excel audit workpapers
    -> Human review

Python performs supported deterministic calculations. The AI Agent Skill provides contextual interpretation, accounting research guidance, and professional recommendations.

## Technology

- Python
- Decimal arithmetic
- JSON
- CSV
- Excel
- OpenPyXL
- Agent Skills
- Automated software testing
- GitHub Actions

## Agent Skill

AuditGuard AI includes a reusable Agent Skill supporting accounting and audit workflows.

Example requests:

- Determine the appropriate debit and credit for this transaction.
- Review this fictional journal entry for accounting errors.
- Calculate a proposed correcting journal entry.
- Analyze potential GAAP departures.
- Generate supporting Excel audit workpapers.
- Quantify the financial statement impact of an adjustment.
- Identify relevant financial statement assertions.
- Recommend appropriate audit procedures.

Consult the repository documentation and SKILL.md for installation and usage instructions.

## Responsible Use

AuditGuard AI is an educational prototype.

It does not:

- Provide independent audit assurance.
- Issue audit opinions.
- Certify GAAP compliance.
- Replace professional accounting judgment.
- Approve or post journal entries.
- Authorize financial transactions.
- Automatically modify financial records.

Complex accounting matters require additional authoritative research and professional review.

## Testing Limitations

The automated software tests and synthetic accounting evaluations have been executed locally.

Independent professional accounting validation, authenticated Agent Skill evaluations, and hosted GitHub Actions verification remain separate validation activities.

## Privacy and Security

All public example company datasets are synthetic.

The project is designed to avoid exposing confidential accounting records, personal information, or credentials. Users should not upload confidential client or employer information without appropriate authorization.

## Roadmap

Future development may include:

- Expanded lease accounting calculations
- Deferred tax accounting
- Additional GAAP rule verification
- More comprehensive cash flow analysis
- Expanded accounting software integration
- Interactive web interface
- Additional Agent Skill evaluation
- Independent professional accounting validation

## License

Distributed under the MIT License.

See LICENSE for additional information.

## Disclaimer

AuditGuard AI is intended for educational, research, and software development purposes. All accounting recommendations and proposed adjustments require appropriate human review.
