---
name: development-orchestration
description: Coordinate authorized development and acceptance.
version: 1.0.0
author: Project contributors, Hermes Agent
license: NOASSERTION
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [orchestration, authorization, verification]
    related_skills: [objective-tracking, scope-validation, planning-and-decisions, software-engineering, code-review]
---

# Development orchestration

## When to use

Classify the request before mobilizing anyone: a consultation, estimate, diagnosis, plan review, or candidate review is not implementation. Return the requested analysis and any explicit decisions without side effects. An execution request authorizes only the stated scope and effects. Use English for internal work; present decisions, tracking and reports in Spanish unless the user explicitly requests another language. Do not translate code, configuration, UI literals, test identifiers, or machine contracts.

## Current instructions per objective

For concrete work, recover [objective tracking](../objective-tracking/SKILL.md) first, including after compaction or a session change. Retrieve the approved objective revision and its guidance from the recorded source. Compare the full effective instructions and their source identities against that revision; neither a version label nor a keyword hit, recap, or familiar name establishes equivalence. Resolve and read the entire linked section that governs each upcoming decision. Pin the same revision for deferred reading and for the Developer and Verifier. If instructions have changed, record the difference, impact and approvals, and reconcile deliberately before acting. Do not silently switch revisions.

## Procedure

For development of this shared harness itself, an authorized independent design audit is mandatory before implementation, and an authorized independent candidate audit is mandatory before acceptance. After a substantive correction, repeat the candidate audit before acceptance; if the correction changes the design, repeat the design audit before implementing it. Mark the affected gate `BLOCKED` if authorized independent review is unavailable. Consuming projects follow their own approved gates; using this skill never appoints a reviewer automatically.

1. Apply [scope validation](../scope-validation/SKILL.md) to identify the consumer, observable result, existing coverage, exclusions, and what breaks without the work. Use [planning and decisions](../planning-and-decisions/SKILL.md) to keep one proportional plan with design, dependencies, ownership, evidence, rollback, and stop conditions.
2. Read [core gates](references/core.md) before authorizing design execution or accepting a candidate. Use [scope decisions](references/scope.md) before requesting an approval or interpreting a correction; use [software engineering](../software-engineering/SKILL.md) to test the design against failures and alternatives. Where the applicable gates require a design audit, obtain it before implementation; the Developer cannot satisfy the independence requirement.
3. Read [workspaces and corrections](references/workspaces-and-corrections.md) before assigning, resuming, transferring or correcting a write. Use the [work assignment](templates/work-assignment.md) to pin exact source, boundaries, protected changes, caller behavior and test scope. Assign one writer per scope in a fresh session for the objective. Inspect the selected checkout rather than inheriting another worker's authority or assumptions.
4. Apply [code review](../code-review/SKILL.md) before acceptance. Read [migrations and improvements](references/migrations-and-improvements.md) when porting behavior, comparing baselines, or assessing adjacent findings. Apply the applicable candidate and correction audit gates. The Orchestrator checks evidence and decides; a worker's report is not acceptance.

## Decisions and ownership

The Owner decides scope, trade-offs outside delegated authority and permission. The Orchestrator plans, coordinates and accepts or rejects; the Developer implements, tests and makes bounded corrections; the Verifier supplies evidence and a verdict. These roles need not map to profiles or agents. Resolve routine implementation choices within approval. For a material ambiguity, ask one question with a recommendation, alternatives and consequences. Bind a short reply to the original decision; a later correction supersedes it. Silence grants nothing. Do not ask for routine reapproval inside the approved plan.

## Pitfalls

Do not reopen a settled writer, model, route or budget merely because work failed. Do not allow nested delegation, automatic extra reviewers, or a paid fallback. A pause requires an explicit resume; completion and evidence do not authorize staging, commit, publication, deployment or activation.

## Verification

Compare delivered paths, exact source and candidate identities, and independent observations to the approved objective and acceptance criteria. Record omitted checks with reasons and block acceptance when required proof is missing. Retest invalidated evidence after a correction or transfer; leave unrelated accepted proof intact only if it is still applicable. Record the decision and evidence before starting the next objective.
