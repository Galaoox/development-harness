---
name: business-rule-tracing
description: Trace business decisions from source to consumer.
version: 1.0.0
author: Project contributors, Hermes Agent
license: NOASSERTION
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [business-rules, data, reconciliation]
    related_skills: [cross-repository-contracts, functional-testing]
---

# Business rule tracing

## When to use

Use to explain a decision, investigate a discrepancy, or compare the declared rule with what a real consumer receives.

## Procedure

1. Begin with one concrete synthetic example before implementation detail: for a cutoff inclusive at midnight, compare a record exactly at the cutoff with one immediately after it at the same precision. State the expected decision and where the user sees it. Then locate the authoritative source/version and distinguish the requirement, the implementation and the desired change.
2. Read [rule source](references/rule-source.md) for precedence, decision grain, read-only SQL and historical reconstruction. Trace ordered branches through the real entry and the consumer. Identify business keys and applicable units, clocks and time zones. Compare inclusive boundaries and ties at the actual stored precision.
3. Read [rule cases](references/rule-cases.md) when values can be absent or ambiguous. Build distinguishing inputs for null, zero, missing, invalid or ambiguous data, and compare outcomes independently of changed calculations. Read [integration flows](references/integration-flows.md) if a decision is exported, persisted or consumed elsewhere; apply [cross-repository contracts](../cross-repository-contracts/SKILL.md) when change or version ownership is split.
4. Document actual, required and proposed outcomes, the authoritative revision, observed effects, open decisions, and limits. With permission, use [functional testing](../functional-testing/SKILL.md) to confirm the real business action.

## Pitfalls

Do not present an observed branch, a query projection, or a current configuration as the authoritative historical requirement. Unknown is not zero, missing is not always false, and a count of joined rows does not establish a count of business entities. Avoid unbounded reads or writes.

## Verification

Retain the smallest contrasting cases and observable proof for each material branch, including ties and failure. Reconcile downstream identity and aggregates with the source and show what cannot be reconstructed or verified. Record the outcome, unresolved decision and owner rather than guessing precedence.
