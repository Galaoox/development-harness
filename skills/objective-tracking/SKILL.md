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

Use before concrete work, after interruption or compaction, and at milestones, handoff and closure. Keep one mutable private local current record per actual plan; a consultation alone needs no plan or record. Closure uses a separate frozen record, and simple work still needs all applicable verification. No tracking backend is required.

## Resume before asking

Restore the verified current record, not the last history entry. Reuse still-valid evidence under the same guidance pin; refresh mutable facts about checkout, permissions and processes before relying on them. Keep objective and project IDs separate from guidance and candidate; mark unresolved objective identity provisional and reconcile it with the plan, not a branch or revision. Ask only for what still blocks progress. Reconcile uncertain writes before any retry and never start a duplicate process. A guidance update does not resume work; apply the [update and continuation gate](../development-orchestration/SKILL.md#updating-guidance).

## Procedure

Maintain seven named current fields, with a distinct chronological history of events and superseded decisions:

| Field | What to record |
| --- | --- |
| Objective | Objective ID and approved scope revision, project ID if applicable, consumer, observable result and exclusions; separately, approved guidance source and revision for the assignment. |
| Status | Current state, verdict if known, last verified milestone and blocker. |
| Writer | Responsible writer and process control; when applicable, record model, effort, tier and session directly or by verified reference. |
| Permissions | Approved roots and effects, test scope, notices and delivery limits; separate publication gates. |
| Pending decisions | Decision owner, alternatives, needed approval and what remains safe meanwhile. |
| Exact candidate and evidence | Checkout, full verified candidate identity, covered criteria, artifact links and independent observations. |
| Next safe action and budget | One executable next action within approval, or the precise stop condition, with time and retries remaining. |

The authorized writer checks the previous saved state, updates only changed fields by name, appends a separate history event, then rereads and reconciles with primary evidence. Use [planning and decisions](../planning-and-decisions/SKILL.md) for changes to order or approval. Keep the migration matrix and findings ledger with durable private artifacts. Read [handoff and evidence](references/handoff-and-evidence.md) before transfers, notices or closure; apply [code review](../code-review/SKILL.md) to the exact candidate.

## Pitfalls

Notify only with authorization and a verified record; capture the receipt before announcing delivery. A readable or sealed artifact does not establish a test's validity or outcome.

## Verification

An authorized reader must be able to recover current state, the independently pinned candidate and one next action without session memory. Apply the closure check in the handoff reference; `BLOCKED`, ambiguous current evidence or incomplete proof prevents closure.
