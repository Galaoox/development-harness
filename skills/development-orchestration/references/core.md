# Core gates

Read this before moving an objective from design to execution, from delivery to acceptance, or from correction to re-review.

For development of this shared harness itself, require an authorized independent design audit before implementation and an authorized independent audit of the exact candidate before acceptance. After each substantive correction, repeat the candidate audit; if the correction changes the design, repeat the design audit before implementing the revised design. If the required authorized independent reviewer is unavailable, mark the gate `BLOCKED` and do not proceed past it. Other projects using the harness follow their own approved gates. This policy does not appoint reviewers automatically.

| Gate | Orchestrator action | Stop when |
| --- | --- | --- |
| Intake | Confirm the Owner, request type and approved boundaries. Use the existing scope and proof; do not turn analysis into dispatch. | Material permission or scope is unresolved. |
| Design | Compare no change, the smallest viable change and a credible alternative on the same failure. Use the plan's rollback and proof. | An unresolved design defect or missing required audit prevents implementation. |
| Execution | Establish one bounded writer in a fresh session for this objective, with the exact checkout, baseline and control of processes and protected work. | Root, revision, protected work or permissions differ, or a stop limit is reached. |
| Delivery | Compare actual paths, tests, candidate identity and independent observations, including all required variants. A smoke check is not a candidate audit. | Proven failure, missing proof, stale candidate or missing required independence. |
| Correction | Reconcile ownership, dependencies and candidate state. Return bounded defects to the same writer where eligible. | Remedy crosses scope or writer control is unresolved. |
| Closure | Record the verdict, evidence and next safe action. Evaluate what changed for the next objective. | Evidence is incomplete or independent acceptance remains pending. |

Do not appoint reviewers or consume paid services without approval. If one person fills multiple roles, keep observations and author actions distinct; self-review cannot satisfy a mandatory independent gate. Acceptance never approves publication. Use the separate permission gates even if the operation would be routine.
