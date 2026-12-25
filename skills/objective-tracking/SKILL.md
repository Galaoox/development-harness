---
name: objective-tracking
description: Resume objectives from verified local evidence.
version: 1.0.0
author: Project contributors, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [tracking, evidence, resume]
    related_skills: [planning-and-decisions, code-review]
---

# Objective tracking

## When to use

Use before concrete work, after interruption or compaction, and when verifying a milestone, handoff, or closure. Keep one private local record per plan; this skill does not prescribe a tracking backend.

## Resume before asking

Read the most recent verified current record, not merely the last chronological entry. Restore the objective, approved guidance pin, exact candidate, writer and evidence; reconcile them with the actual checkout, current permissions and active processes. Keep objective and project IDs independent of both the guidance pin and the candidate. If the objective ID is unresolved, mark it provisional and reconcile it with the plan; do not derive one from a branch or methodology revision. Recover available facts before asking only for the decision, permission or missing identity that still blocks progress. Do not start a duplicate process or repeat an uncertain write. A guidance update does not resume an assignment; follow the [update and continuation gate](../development-orchestration/SKILL.md#updating-guidance).

## Procedure

Maintain seven named current fields, with a distinct chronological history of events and superseded decisions:

| Field | What to record |
| --- | --- |
| Objective | Objective ID and approved scope revision, project ID if applicable, consumer, observable result and exclusions; separately, approved guidance source and revision for the assignment. |
| Status | Current state, verdict if known, last verified milestone and blocker. |
| Writer | Responsible writer, model, effort, tier and session if applicable; control of active processes. |
| Permissions | Approved roots and effects, test scope, notices and delivery limits; separate publication gates. |
| Pending decisions | Decision owner, alternatives, needed approval and what remains safe meanwhile. |
| Exact candidate and evidence | Checkout, full verified candidate identity, covered criteria, artifact links and independent observations. |
| Next safe action and budget | One executable next action within approval, or the precise stop condition, with time and retries remaining. |

After a verified milestone, update the fields by name; reread the saved record and reconcile it with primary evidence. Keep the migration matrix and findings ledger alongside durable private artifacts, not in scratch. Use [planning and decisions](../planning-and-decisions/SKILL.md) for changes to objective order and approval. Read [handoff and evidence](references/handoff-and-evidence.md) before transfers, notices, or closure; use [code review](../code-review/SKILL.md) to establish which observations are valid for this candidate.

## Pitfalls

Do not send a notice unless authorized and the record is verified. Capture the delivery receipt and do not announce delivery without it. A current record is not a chronological transcript, and the existence, readability or seal of an artifact is not proof a test was appropriate or passed.

## Verification

Check that another authorized reader can reconstruct the record's current state and independently pinned candidate without session memory. Run the closure evidence check with the actual current line numbers, separately retained candidate IDs and re-opened seal. `BLOCKED` or incomplete proof prevents closure. Keep historical warnings separate from current errors and do not close before resolving any ambiguity about which evidence is current.
