# Codex CLI

## Source responsibility

Carry forward independent design and candidate review, not execution. For development of the shared harness, the Orchestrator obtains an authorized independent design audit before implementation and an independent audit of the exact candidate before acceptance. After each substantive correction, audit the new candidate; if the correction changes design, audit that design before implementing it. Consuming projects use their own approved gates. This optional binding serves an independent Verifier, not the Developer or an automatically appointed reviewer. See the [core gates](../../skills/development-orchestration/references/core.md) and [code review](../../skills/code-review/SKILL.md).

## Preflight

Require an approved installed CLI, documented isolation controls for that version, a neutral working directory, and an authorized input boundary. Establish a fresh ephemeral, packet-only, read-only audit with no ambient project instructions, auditor tools, or external services. Confirm effective isolation rather than trusting the requested flags or a neutral directory by itself. Do not import a raw profile or session. Never bypass mandatory policy; if that policy or the available controls prevent packet-only isolation, do not launch and report `BLOCKED`.

Prepare the packet locally, separate from the live checkout and unrelated state. Inventory its exact inputs with SHA-256, including authorized untracked candidate files, and tie the packet to the approved full revision and the independently pinned baseline or exact candidate. Include only approved material: applicable guides and references from that revision, scope, design or full candidate representation, exclusions, acceptance criteria, and existing primary evidence. Use [evidence and baselines](../../skills/code-review/references/evidence-and-baselines.md) to reconcile the representation with the actual checkout. Omitted mandatory input blocks the audit; do not grant broader access to compensate.

## Execution procedure

1. Start a fresh isolated session for each design, candidate or correction audit. Confirm the selected objective, gate, exact packet inventory and effective constraints. Permit static review only: no product or test execution, writes, file or shell tools, nested reviewers, or external lookups. The audit cannot replace the writer's tests or change the one-writer assignment.
2. For design, challenge exclusions, dependencies, threat cases, stop and rollback conditions. Compare current behavior, the proposed change and a credible alternative on the same cases. For candidate, trace each mandatory criterion to the exact change and applicable primary observations; check for scope drift, missing cases, stale evidence and unintended effects. Send any bounded correction to the authorized writer through the Orchestrator, not through the Verifier.
3. Retain the full approved revision for references, handoff, and resumption. On a required re-audit, re-pin corrected inputs and include the prior findings; start a fresh ephemeral audit, not a resumed session with ambient history. Preserve evidence from an older candidate only where its applicability is independently established.

## Evidence

Keep packet inventory, baseline or candidate ID, gate, observed isolation, process exit and stop, and observed tool events locally. Require a matching `turn.completed` and a substantive verdict with findings, criteria, limitations and a distinguishing check for each material defect. A completion event or exit code alone is not a verdict. The independent Verifier reports `PASS`, `FAIL` or `BLOCKED`; the Orchestrator decides. Publication is separately authorized.

## Failure and recovery

If the turn completes but the log shows an undeclared tool call, stop and reject that audit. Its tool events distinguish it from a packet-only review. If the event is present with no substantive verdict, or the inventory omits an authorized untracked candidate file, the gate is `BLOCKED`. Reconcile input and process evidence before an authorized fresh audit; do not reuse a tainted verdict or relax mandatory policy.

## Rollback

Deselect the local audit binding and keep the record of the interrupted or superseded audit. This does not waive any required independent gate or move review to another provider. Do not change core, migrate state or authorize publication.
