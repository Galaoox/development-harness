# Migration

Carry forward behavior and responsibility, not host layout, provider-specific names, or private state. The native English core and offline Python checks below are supplied. Five opt-in [host adapter contracts](../adapters/README.md) are supplied as Markdown only. Host integration, specialization implementations, router remapping, and integration tests are pending. The table below maps responsibilities. The [portable source inventory](#portable-source-inventory) at the end records how sanitized source groups and members were carried forward or deferred. Neither replaces the router switch gate.

Use the [migration procedure](../skills/development-orchestration/references/migrations-and-improvements.md) to freeze and characterize the approved baseline, isolate compatibility changes, and compare justified improvements separately. Offline core and adapter documentation tests do not demonstrate runtime parity, activate a host, or satisfy the router switch gate.

| Source responsibility | Portable destination | Depends on |
| --- | --- | --- |
| Work intake, authorization, and handoff | Orchestration and scope validation in [skills](../skills/README.md) | Owner decisions, explicit scope, and acceptance criteria |
| Planning, decision records, and objective status | Planning and decisions; objective tracking | Approved scope; local records and evidence |
| Implementation, inspection, and version-control work | Software engineering, codebase inspection, and Git operations | Authorized checkout and baseline; repository conventions |
| Rule and interface analysis | Business rule tracing and cross-repository contracts | Authoritative rules, interface definitions, and authorized reference access |
| Test-first work, diagnosis, and behavior checks | Test-driven development, systematic debugging, and functional testing | Expected behavior, a reproducible case, and an appropriate test surface |
| Review, verification, and outcome reporting | Code review and [harness scripts](../scripts/harness/README.md) | Candidate, acceptance criteria, and evidence; independence when required |
| Estimates and documentation | Technical estimation and technical documentation | Bounded scope, dependencies, and verified facts; the estimation validator and its tests stay with estimation |
| Host integration (contracts supplied; live proof pending) and optional domain workflows (pending) | [Adapters](../adapters/README.md) and [specializations](../specializations/README.md) | Core workflow contracts, local permissions, and the selected host or domain prerequisites |

## Router plugin switch gate

The current router plugin is separate from the harness. It reads only profile-local skills by exact category and path, matches headings exactly where configured, and rejects reparse points. Keep its roots separate and record them locally. Hermes discovery through `skills.external_dirs` does not make a skill available to this router.

Before any switch:

1. Require an explicit compatible resolver and remap the routes to their intended destinations. Compare with the approved local baseline: check exact names, category paths, required headings, all **11 mappings**, and all **8 protections**. Check each mapping's destination and each protection's behavior, not just the counts. Transfer protections for any renamed names and verify them at the new names.
2. Resolve cross-references and verify the winning path and contents for both Hermes and the router against the approved definitions. Use the [Hermes precedence rules](configuration.md) for Hermes; do not infer router resolution from Hermes discovery or a locked name.
3. In an authorized isolated session, test the approved route and exact heading, and verify intended session activation without unintended automatic loading. Include regression cases where a wrong same-name copy would otherwise win, a translated heading replaces a configured exact heading, and a route encounters a reparse point. The gate must reject the wrong copy, and the router must reject the replacement heading and reparse point. Do not change live settings to run these checks.
4. Run regression checks against the approved baseline and demonstrate rollback to the prior routing and activation behavior before switching. Keep results and rollback details local.
5. Obtain acceptance and separate authorization for the switch. A failed check or missing required evidence prevents the switch; apply the [verdict rules](architecture.md).

## Portable source inventory

Stable source aliases refer to the approved extraction snapshot, not host paths. Each row names the source group, target skill, flow, consumers and dependencies. Each member below belongs to exactly one treatment. The private source key, originals and environment details remain outside the repository. This is a responsibility map, not proof of runtime parity. The six shared harness scripts retain their names under `scripts/harness/`; the [script guide](../scripts/harness/README.md) describes the evolved closure and phase checks. Packages without attachment roles retain the legacy seal format; keep prior evidence and the approved baseline for rollback.

| Source | Destination | Flow | Consumers | Dependencies |
| --- | --- | --- | --- | --- |
| S01 | [development-orchestration](../skills/development-orchestration/SKILL.md) | Coordinate authorized development and acceptance. | Orchestrator, Owner | scope decisions, revision pin, writer, independent reviewer where required |
| S02 | [scope-validation](../skills/scope-validation/SKILL.md) | Confirm the consumer and the minimum useful scope. | Orchestrator, Owner | consumer entry, existing path, scope bounds |
| S03 | [planning-and-decisions](../skills/planning-and-decisions/SKILL.md) | Keep one plan aligned with decisions and evidence. | Orchestrator, Owner | agreed outcomes, ledger of findings, decision authority |
| S04 | [objective-tracking](../skills/objective-tracking/SKILL.md) | Resume objectives from verified local evidence. | Orchestrator, Verifier | approved local record, durable evidence, verify_evidence.py |
| S05 | [software-engineering](../skills/software-engineering/SKILL.md) | Design and verify changes through real consumers. | Developer, Orchestrator | consumer contracts, actual failure paths, agreed design |
| S06 | [code-review](../skills/code-review/SKILL.md) | Review exact candidates against required outcomes. | Verifier, Orchestrator | baseline, exact candidate, verify_candidate.py, optional review_outcomes.py and omp_result.py for worker evidence |
| S07 | [test-driven-development](../skills/test-driven-development/SKILL.md) | Drive changes with real consumer regressions. | Developer, Verifier | test runner, representative caller, offline fixtures |
| S08 | [systematic-debugging](../skills/systematic-debugging/SKILL.md) | Isolate and explain the first failing boundary. | Developer, Orchestrator | reproduction, effective state, permitted diagnostics |
| S09 | [functional-testing](../skills/functional-testing/SKILL.md) | Test business actions and record their outcomes. | Verifier, Owner | authorized environment, business identity, cleanup, durable proofs |
| S10 | [business-rule-tracing](../skills/business-rule-tracing/SKILL.md) | Trace business decisions from source to consumer. | Orchestrator, Developer | rule version, input grain, consumer, authorized references |
| S11 | [cross-repository-contracts](../skills/cross-repository-contracts/SKILL.md) | Verify contracts that span repository boundaries. | Developer, Verifier | producer, consumer versions, deployment sequence, permitted checkouts |
| S12 | [technical-estimation](../skills/technical-estimation/SKILL.md) | Estimate bounded work without granting approval. | Orchestrator, Owner | agreed scope, reserve rules, detailed and short CSVs, validate_estimates.py and its tests |
| S13 | [technical-documentation](../skills/technical-documentation/SKILL.md) | Document verified behavior and its boundaries. | Orchestrator, Owner | committed revision, verified sources and templates, review gate |
| S14 | [codebase-inspection](../skills/codebase-inspection/SKILL.md) | Inspect a selected checkout without changing it. | Orchestrator, Developer | authorized checkout, measurement conditions, data access inventory |
| S15 | [git-operations](../skills/git-operations/SKILL.md) | Make approved Git changes without losing user work. | Orchestrator, Developer | explicit permission, Git identity, original index and worktree, remote for publication |

### Member treatment

- **Core contract consolidation**: S01-01, S01-02, S01-03, S01-06, S01-10, S01-11, S02-01, S02-02, S02-03, S02-04, S03-01, S03-02, S04-01, S04-02, S05-01, S05-02, S05-03, S05-05, S06-01, S06-02, S06-03, S06-04, S06-06, S06-09, S06-10, S07-01, S07-02, S07-03, S08-01, S08-02, S08-03, S08-04, S08-05, S09-01, S09-02, S09-03, S10-01, S10-03, S10-04, S10-05, S10-06, S10-07, S10-08, S10-09, S10-10, S10-11, S10-12, S10-13, S10-14, S10-15, S10-16, S10-17, S11-01, S11-03, S11-04, S11-05, S11-06, S11-07, S11-08, S11-09, S12-01, S12-03, S12-04, S12-05, S12-06, S12-07, S13-01, S13-02, S13-03, S13-04, S13-05, S13-06, S13-07, S13-08, S14-01, S14-03, S14-04, S14-05, S15-01, S15-02.
- **Excluded private host specifics or agent metadata**: S01-05, S01-07, S05-06, S06-11, S08-06, S08-07, S10-02, S11-02, S12-02.
- **Frozen**: S12-08, S12-09.
- **General gates in core, backend deferred**: S01-04, S01-08, S01-09, S04-03, S05-04.
- **Platform checks deferred**: S06-05, S06-07, S06-08, S14-02.
- **Replaced with synthetic pair**: S12-10, S12-11.

The frozen classification records the extraction snapshot. Since that snapshot, the portable [estimate validator](../skills/technical-estimation/scripts/validate_estimates.py) and its [offline tests](../skills/technical-estimation/scripts/test_validate_estimates.py) have evolved: no-reserve mode rejects the conventional `Uncertainty reserve` title in either CSV instead of treating it as base effort.
