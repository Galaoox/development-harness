---
name: planning-and-decisions
description: Keep one plan aligned with decisions and evidence.
version: 1.0.0
author: Project contributors, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [planning, decisions, dependencies]
    related_skills: [scope-validation, objective-tracking]
---

# Planning and decisions

## When to use

Use at intake, at an objective transition, or when an investigation or review uncovers a fact that changes the design, sequencing, or acceptance criteria.

## Procedure

1. Carry forward the consumer, observable benefit, exclusions and proof from [scope validation](../scope-validation/SKILL.md). In the same plan, order objectives by dependencies and pin approved scope, design, owners, rollback and stop bounds.
2. Record discoveries with owner, origin, evidence or hypothesis, alternatives, proposed scope, status, impact and the smallest distinguishing check. Reconcile duplicates and rejected options in place; keep one current next action.
3. Choose maintain, expand, redefine, split, replace, dismiss or defer. The disposition describes the plan; a separate permission determines whether anyone may execute it. Use [decision cases](references/decision-cases.md) when timing, retries, or adverse outcomes could reverse the choice. Record the recommended disposition, who decides and which check would change that decision.

## Impact of decisions on the plan

- Before an objective: use [objective tracking](../objective-tracking/SKILL.md) to carry forward verified inputs and decisions; refresh changed or mutable dependencies, checkout facts and permissions.
- During design: trace discoveries into the current objective, earlier findings, and downstream assumptions. Update the existing decision with the evidence and reason. Do not silently narrow a user benefit to make an alternative fit.
- After implementation: distinguish intentional change from drift. Identify which checks the change invalidates and rerun just those or their agreed replacements; do not discard valid proof or use stale proof for changed inputs.
- Before the next objective: reconcile unresolved blockers and deferred decisions with their owners. Amend order or dependencies in the same plan, and confirm whether the new scope needs approval.

## Pitfalls

Planning is not dispatch. A forecast, accepted estimate, rejected idea or silence grants no execution permission. Stop when a material scope, dependency or adverse outcome remains undecided.

## Verification

Make it possible to reconstruct what was decided, by whom, using which case and evidence, and which approved action is next. Check that current and later objectives still produce the original benefit or explicitly record the Owner's approved change.
