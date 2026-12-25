# Core gates

Read this before moving an objective from design to execution, from delivery to acceptance, or from correction to re-review.

For development of this shared harness itself, require an authorized independent design audit before implementation and an authorized independent audit of the exact candidate before acceptance. After each substantive correction, repeat the candidate audit; if the correction changes the design, repeat the design audit before implementing the revised design. If the required authorized independent reviewer is unavailable, mark the gate `BLOCKED` and do not proceed past it. Other projects using the harness follow their own approved gates. This policy does not appoint reviewers automatically.

| Gate | Orchestrator action | Stop when |
| --- | --- | --- |
| Intake | Identify the request type, Owner, consumer and observable result. Record the approved revision and boundaries, including whether the request is analysis-only. | Material permission or scope is unresolved. |
| Design | Compare the current path, smallest viable change and credible alternative on the same failure. Record exclusions, rollback and evidence. When independent design audit is required, have an authorized reviewer challenge the full design before execution. | The audit identifies an unresolved material defect or required reviewer is unavailable. |
| Execution | Assign one bounded writer with its own session for this objective, exact checkout and baseline. Account for active processes and protected changes. | Root, revision, protected work or effective permissions differ, or a stop/attempt limit is reached. |
| Delivery | Independently inspect actual paths, tests, exact candidate and required observations; include all approved candidate states. Get the required independent candidate audit, not just the writer's smoke checks. | Proven failure, missing proof, stale candidate or unavailable required independence. |
| Correction | Return bounded defects to the same writer where eligible. Recheck dependencies and exact candidate; renew required independent review after substantive changes. | Remedy crosses scope or prior writer control cannot be established. |
| Closure | Record the verdict, evidence and next safe action. Evaluate what changed for the next objective. | Evidence is incomplete or independent acceptance remains pending. |

Do not appoint reviewers or consume paid services without approval. If one person fills multiple roles, keep observations and author actions distinct; self-review cannot satisfy a mandatory independent gate. Acceptance never approves publication. Use the separate permission gates even if the operation would be routine.
