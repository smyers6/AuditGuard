# Financial workflow reference

Read `docs/financial-schema.md`, `docs/financial-workflow.md` and the relevant rows of `config/gaap_register.json` from the repository root. These rules require supplied, independently supported fictional facts. Topic pointers are not complete GAAP verification.

Mode `generate` illustrates the initial entry without assuming what was recorded. Mode `review` compares the recorded entry with a conditional expected entry; mode `company` validates opening post-closing balances and constructs simulated adjusted balances. All amounts use Decimal and half-up cents; each entry must balance. Do not treat an explicit omitted entry as permission to post. Evidence confirmations are assertions, not authenticated documents. Cash-flow illustration is restricted; no balancing plug. Unknown tax consequences remain unavailable. All output entries are proposals.

For an unsupported topic, identify the missing recognition, measurement, presentation or disclosure issue, request authoritative research and evidence, and escalate. For supported topics, explain calculations from the engine, distinguish the recognized account's movement from its normal balance, and explain why a proposed audit procedure addresses the selected assertion. Do not claim the procedure was completed. See `docs/financial-limitations.md` for restrictions.
