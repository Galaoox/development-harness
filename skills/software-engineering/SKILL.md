---
name: software-engineering
description: Design and verify changes through real consumers.
version: 1.0.0
author: Project contributors, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [engineering, contracts, design]
    related_skills: [scope-validation, test-driven-development, code-review]
---

# Software engineering

## When to use

Use for a code change or technical design where a consumer contract, implementation boundary or failure recovery needs to be preserved or changed deliberately.

## Procedure

1. Confirm the consumer, owned scope, authoritative implementation and starting revision with [scope validation](../scope-validation/SKILL.md). Read [contracts](references/contracts.md) whenever data, ordering, concurrency, configuration or effects cross a boundary.
2. Investigate all five levels in proportion to risk. Read [design and readability](references/design-and-readability.md) for structural changes or procedure ports; read [testing strategy](references/testing-strategy.md) when selecting evidence, checking identity or comparing performance.
3. Implement only the approved change, including affected producers, consumers and assertions. Use [test-driven development](../test-driven-development/SKILL.md) for reproducible regressions and [code review](../code-review/SKILL.md) for exact candidate verification.

## Five levels of investigation

| Level | Inspect |
| --- | --- |
| Functional | Real entry, intended outcomes, rejected inputs and failure behavior at affected consumers. |
| Architectural | Ownership, interface and version boundaries, dependencies and ordering, recoverability when a dependency fails. |
| Algorithmic | Decision keys, order, invariants, competing states and complexity under representative inputs. |
| Data/resource | Source of truth, units, precision, time, memory and I/O, partitioning, persistence, and contention. |
| Operational | Effective config, exposure, observability, retries, rollback, time/attempt bounds and what the next run actually sees. |

## Critical investigation per objective

Trace source and effective input to the decision, producer, consumer, persistent state and recovery. Follow success, partial failure and the next retry with the same identity. Separate the transaction or commit point from cleanup; delay the last item, invert completion order and exercise dependent or concurrent work with controlled barriers. Identify actual competing keys and timing boundaries; state who owns authoritative state and how stale work is handled. Add only mechanisms that the failing case needs.

## Execution model and alternatives

Compare leaving behavior alone, removing an unnecessary mechanism and the simplest credible correction before optimizing. State the strongest case against the chosen design and the case that discriminates it. When performance or ordering is a requirement, preserve comparable semantics, inputs, concurrency and work completed; document limits rather than claiming unmeasured parity. Before any auxiliary model input, verify the allowed exposure, effective destination and fallback: no implicit transmission, delegation or alternate provider.

## Pitfalls

Do not replace an observable contract with an implementation assertion or silently assume a transaction covers external effects. Avoid incidental caches, allocation and copies unless the consumer case requires them. Do not change a port's semantics just to make its new interface tidy.

## Verification

Run the smallest authorized checks covering the real consumer, adverse cases and retry/ordering obligations. Record exact case identity, environment and evidence. For uncovered behavior, state why, affected outcomes and whether the gap blocks acceptance.
