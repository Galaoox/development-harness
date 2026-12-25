---
name: cross-repository-contracts
description: Verify contracts that span repository boundaries.
version: 1.0.0
author: Project contributors, Hermes Agent
license: NOASSERTION
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [contracts, integration, compatibility]
    related_skills: [business-rule-tracing, software-engineering]
---

# Cross-repository contracts

## When to use

Use when a value, event or user action crosses version or ownership boundaries and a change may affect several consumers or repositories.

## Procedure

1. Record owner, checkout/branch, revision, affected paths and explicit approval for each repository. Read-only access to a dependency is not permission to write or deploy there. Pin each independently reviewed candidate and config revision.
2. Trace a real configuration key from effective source, precedence and type to the runtime decision. Follow the producer through version and mapping to the API, database, workers, UI and exports where present. Confirm which entry each real consumer uses and where state becomes authoritative. Use [business rule tracing](../business-rule-tracing/SKILL.md) to resolve unsettled rule behavior and [software engineering](../software-engineering/SKILL.md) to reason about state and failure.
3. Read [reconciliation](references/reconciliation.md) for partition, version, retry, deletion or stale state concerns. Test legacy and new producers/consumers independently, including absent values and optional fields. Read [UI and ordering](references/ui-and-ordering.md) if pagination, sorting, selection, or dependent filters cross the boundary.
4. Establish ordered compatibility, rollout and rollback conditions. Verify which producer or schema can change first, who can read both old and new contracts, what persisted state may make rollback unsafe, and which evidence gates deployment separately.

## Pitfalls

Do not infer compatibility from successful parsing, compare partial input as though it were full, or allow a missing page to drive deletion. Never let an older async result overwrite a newer authoritative state implicitly. No additional edit or deployment is authorized by this trace.

## Verification

Show the source and effective decision, mappings and consumer results for each version pair and failure variant. Verify the real selection and partition, actual downstream effects, and safe order for both directions of rollout. If an owner, repository or compatible version cannot be checked, record the affected outcome and the gate it blocks.
