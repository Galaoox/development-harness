# Bounded work assignment

Fill this from the approved objective, using only portable context required by the assignee. Do not include credentials, personal state or unrelated source material.

| Field | Record before dispatch |
| --- | --- |
| Objective and scope | Approved objective ID and revision, real consumer, exact observable outcome, exclusions and matching non-goals. |
| Approved design | Chosen flow, controlling decisions and dependencies, fallback or rollback, and the alternative this design was compared with. |
| Ownership and roots | Single writer for this scope; exact writable paths, reference-only roots, permitted tools and operations, and proof of checkout ownership. |
| Baseline and protected changes | Source revision, branch, index and worktree identities, protected staged/unstaged/untracked items and whether any dirty file is explicitly accepted for continuation. |
| Candidate | Expected path set and independently retained identity; specify how and when to capture, hand over and compare it. |
| Evidence | Required consumer outcomes, artifacts, exact variant identity, independent audit requirements, and evidence destination. |
| Commands and failure checks | Exact test commands, starting states, expected failure and success, rollback/negative cases, and which effects require separate permission. |
| Limits and stop | Time and retry budget, stop on baseline or scope drift, halt on uncertain writes, and explicit resume or transfer rule. |

Ask the Developer to return exact changed paths, candidate proof, executed commands with exit codes, missing or blocked checks, and remaining risks. For each adjacent finding, ask for the observed location and evidence, affected outcome, hypothesis if any, and the smallest check that could refute it. Keep acceptance with the Orchestrator and mandatory review independent.
