---
name: development-orchestration
description: Coordinate authorized development and acceptance.
version: 1.0.0
author: Project contributors, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [orchestration, authorization, verification]
    related_skills: [objective-tracking, scope-validation, planning-and-decisions, software-engineering, code-review]
---

# Development orchestration

## When to use

Consultation, planning, diagnosis, estimation and review are not dispatch. Read what governs the requested action, then return the analysis or decision without unauthorized effects. Do not prepare an assignment or select a writer just to discuss a plan. Execution is limited to approved scope and effects.

Use English for internal work; present decisions, tracking and reports in Spanish unless the user explicitly requests another language. Do not translate code, configuration, UI literals, test identifiers, or machine contracts.

## Current instructions per objective

Recover [objective tracking](../objective-tracking/SKILL.md) first before concrete work and after interruption, compaction or a session change. Pin the approved guidance source and full revision separately from the objective, project and candidate. Verify effective sources and bytes, not just names, labels or recaps. The Developer and Verifier use the same pin, including for deferred reads and handoffs. Reuse applicable reads and verified facts while valid; refresh changed or mutable facts that control the next action.

Apply required local supplements on every applicable entry, including a direct qualified read. Where local supplements are required, verify that the required local adapter was loaded at startup and consult its private supplement registry. Match the exact qualified shared name and supplement path; stop the affected step if the registry or applicable mapping is missing or ambiguous. Read the pinned shared entry, supplements and linked sections relevant to the action before acting. A delegating local entry invokes the exact shared entry first as its sole shared method, retaining stricter requirements without reciprocal re-entry. Stop if the required adapter was not loaded or any required source is absent, unreadable or shadowed; do not substitute guidance. Verify that assignees apply the pertinent constraints without passing on private configuration. Guidance itself grants no authority.

### Updating guidance

1. Only the Owner may request a guidance update. An authorized assistant may run the Git update only on the Owner’s explicit request, never on a schedule. Do not update during active work. Close the prior assignment first: reconcile its actual effects and evidence and end active ownership, including any writer processes.
2. Verify the approved source checkout, remote, branch and upstream, a clean index and worktree, and no active assignment or writer. Update from the approved upstream by fast-forward only. Then verify the resulting full revision, resolved sources and bytes, including required references and local requirements. Stop on a failed prerequisite or mismatch; there is no fallback.
3. An update is not permission to execute. The Owner must explicitly request continuation in a fresh chat, even for the same work. Restore objective tracking and have the Orchestrator record the differences and reconcile effective instructions, effects, evidence, remaining budget and approvals before adopting the verified revision for the same scope. Do not act on stale evidence or within revoked scope. A pause, material conflict or changed behavior requires an explicit applicable Owner decision before action. Do not seek routine reapproval when the existing authorization still applies.

## Procedure

1. Use [scope validation](../scope-validation/SKILL.md) to define the consumer, benefit, exclusions and proof once. Carry those into [planning and decisions](../planning-and-decisions/SKILL.md); scale depth to actual risk, not file count.
2. Read [core gates](references/core.md) before authorizing execution, correcting a candidate or accepting it, including its independent design and exact candidate audit requirements. Use [scope decisions](references/scope.md) for approvals and corrections and [software engineering](../software-engineering/SKILL.md) to challenge designs. For ports, baseline comparisons or adjacent findings, read [migrations and improvements](references/migrations-and-improvements.md).
3. Before assigning, resuming, transferring or correcting a write, apply [workspaces and corrections](references/workspaces-and-corrections.md). Use the eight-field [work assignment](templates/work-assignment.md) for actual handoffs only. Inspect the selected checkout; do not inherit another worker's authority or assumptions.
4. Before acceptance, apply [code review](../code-review/SKILL.md) to the exact candidate. The Verifier supplies evidence and a verdict; the Orchestrator decides. A worker's report is not acceptance.

## Decisions and ownership

The Owner decides scope, trade-offs outside delegated authority and permission. The Orchestrator plans, coordinates and accepts or rejects; the Developer implements, tests and makes bounded corrections; the Verifier supplies evidence and a verdict. These roles need not map to profiles or agents. Resolve routine implementation choices within approval. For a material ambiguity, ask one question with a recommendation, alternatives and consequences. Bind a short reply to the original decision; a later correction supersedes it. Silence grants nothing. Do not ask for routine reapproval inside the approved plan.

## Pitfalls

Failure does not reopen settled execution choices or budget. No nested delegation, automatic extra reviewers or paid fallback. A pause requires explicit resume. Completion, evidence and technical acceptance alone authorize no Git write, publication, deployment or activation. Apply [Git operations](../git-operations/SKILL.md) before staging or committing.

## Verification

Compare delivered paths, source and candidate identities, and independent observations to the approved criteria. Record omitted checks and reasons; missing required proof blocks acceptance. Retest invalidated evidence and record the decision before the next objective.
