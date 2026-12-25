---
name: scope-validation
description: Confirm the consumer and the minimum useful scope.
version: 1.0.0
author: Project contributors, Hermes Agent
license: NOASSERTION
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [scope, consumers, authorization]
    related_skills: [planning-and-decisions, business-rule-tracing]
---

# Scope validation

## When to use

Use when a request is ambiguous, a proposed change overlaps existing behavior, or a new dependency, environment, or side effect may change the scope.

## Procedure

1. Name the affected user or consumer and trace its actual entry to the observable outcome. Show what breaks if nothing changes. Separate confirmed behavior from an assumption and from the capability that cannot be validated live today.
2. Inspect existing generic coverage at the actual entry. Check UI state, subscriptions and configured versus effective behavior, including precedence, effective value type, defaults, and what changes with partial data versus missing or unknown data. Use [boundary comparisons](references/boundaries.md) when these states or different environments can explain the symptom.
3. Compare no change, the smallest viable solution and a credible alternative on the same consumer failure. Carry forward only the behavior required to satisfy the approved result. Record excluded paths, protected effects and whether live testing is separately permitted.
4. Pass material trade-offs and new effects to [planning and decisions](../planning-and-decisions/SKILL.md). When the disputed requirement is a business rule, use [business rule tracing](../business-rule-tracing/SKILL.md) to distinguish policy from implementation before changing anything.

## Pitfalls

An unavailable environment is a validation limit, not proof that a feature is unnecessary or unsupported. An analysis-only or estimate request must not cause a write, external effect, subscription change, or scope expansion.

## Verification

State the failing input or action, baseline, initial state and isolation, active subscriptions, allowed attempts, and expected difference. Check that the comparison reaches the same consumer and gives it comparable input. Call out unverified live behavior separately, and stop for permission where a comparison itself would cause an unapproved effect.
