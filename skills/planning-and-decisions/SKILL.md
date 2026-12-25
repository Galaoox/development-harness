---
name: planning-and-decisions
description: Keep one plan aligned with decisions and evidence.
version: 1.0.0
author: Project contributors, Hermes Agent
license: NOASSERTION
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

1. Begin with the consumer and observable goal, then order objectives by dependencies. Pin their approved scope, design choices, exclusions, owners, evidence, rollback and stop bounds. Use [scope validation](../scope-validation/SKILL.md) to expose assumptions and boundaries first.
2. For each discovery, record owner, origin, evidence or hypothesis, alternatives, proposed scope, status, impact, next action and the smallest distinguishing check. Merge duplicates into their original record; reconcile disagreements and rejected options in place rather than starting parallel plans.
3. Choose maintain, expand, redefine, split, replace, dismiss or defer. The disposition describes the plan; a separate permission determines whether anyone may execute it. Use [decision cases](references/decision-cases.md) when timing, retries, or adverse outcomes could reverse the choice. Record the recommended disposition, who decides and which check would change that decision.

## Impact of decisions on the plan

- Before an objective: recheck its inputs, prior decisions, current checkout assumptions, dependencies, and permissions against [objective tracking](../objective-tracking/SKILL.md).
- During design: trace discoveries into the current objective, earlier findings, and downstream assumptions. Update the existing decision with the evidence and reason. Do not silently narrow a user benefit to make an alternative fit.
- After implementation: distinguish intentional change from drift. Identify which checks the change invalidates and rerun just those or their agreed replacements; do not discard valid proof or use stale proof for changed inputs.
- Before the next objective: reconcile unresolved blockers and deferred decisions with their owners. Amend order or dependencies in the same plan, and confirm whether the new scope needs approval.

## Pitfalls

Do not turn a forecast, an accepted estimate, a rejected idea, or silence into execution permission. Don't carry a resolved decision as a new unresolved duplicate. Stop when a material scope, dependency or adverse outcome remains undecided.

## Verification

Make it possible to reconstruct what was decided, by whom, using which case and evidence, and which approved action is next. Check that current and later objectives still produce the original benefit or explicitly record the Owner's approved change.
