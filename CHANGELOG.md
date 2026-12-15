# Changelog

## 2.0.0 — financial accounting expansion
- Added separate financial transaction, journal correction, ledger, financial statement and workpaper engine.
- Added 620 scenario records, 124 patterns, 10 synthetic company ledgers, partial GAAP register and manual Agent evaluation cases.
- Retained the original AP code, data, policy, output workflow and regression tests; revised Skill routes between both engines.
- Fixed financial rounding of recurring decimals, preserved fractional inventory quantities, and blocked duplicate-source corrections.
- No real posting, audit assurance or authenticated Agent evaluation; source verification is partial.


## 1.0.0 — initial release
- Replaced prompt-only review with deterministic Decimal-based line, matching, history, authorization, vendor, cutoff, credit and risk checks.
- Added JSON/CSV/XLSX inputs and machine-readable and Excel workpaper outputs.
- Retained the payment-profile hold and manager-release rule from the prior Skill.
- Added 120 reproducible synthetic cases across 30 patterns, unit/regression tests, CI configuration and separate manual Agent evaluations.
- Agent execution and hosted CI remain unverified.
- Prepared a publication copy with an MIT license and privacy review.

## Website branch preview

Added a standalone browser build with versioned engagements, imports, local Python accounting, invoice testing, comparison worksheets, Excel output and 2025 TaxGuard handoff. Includes browser tests and Figma Make lifecycle configuration.

## Formula review and source tracing

Added cached XLSX result handling, per-cell diagnostics and overrides, statement drill-downs, journal revision history, live totals, the Source trace export and a GSAP document story based on the manufacturing fixture.
