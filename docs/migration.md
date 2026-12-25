# Migration

Carry forward behavior and responsibility, not host layout, provider-specific names, or private state. Use these source roles to identify what belongs where; this is a functional map, not a source inventory.

| Source responsibility | Portable destination | Depends on |
| --- | --- | --- |
| Work intake, authorization, and handoff | Orchestration and scope validation in [skills](../skills/README.md) | Owner decisions, explicit scope, and acceptance criteria |
| Planning, decision records, and objective status | Planning and decisions; objective tracking | Approved scope; local records and evidence |
| Implementation, inspection, and version-control work | Software engineering, codebase inspection, and Git operations | Authorized checkout and baseline; repository conventions |
| Rule and interface analysis | Business rule tracing and cross-repository contracts | Authoritative rules, interface definitions, and authorized reference access |
| Test-first work, diagnosis, and behavior checks | Test-driven development, systematic debugging, and functional testing | Expected behavior, a reproducible case, and an appropriate test surface |
| Review, verification, and outcome reporting | Code review and [harness scripts](../scripts/harness/README.md) | Candidate, acceptance criteria, and evidence; independence when required |
| Estimates and documentation | Technical estimation and technical documentation | Bounded scope, dependencies, and verified facts; the estimation validator and its tests stay with estimation |
| Host integration and optional domain workflows | [Adapters](../adapters/README.md) and [specializations](../specializations/README.md) | Core workflow contracts, local permissions, and the selected host or domain prerequisites |

## Router plugin switch gate

The current router plugin is separate from the harness. It reads only profile-local skills by exact category and path, matches headings exactly where configured, and rejects reparse points. Keep its roots separate and record them locally. Hermes discovery through `skills.external_dirs` does not make a skill available to this router.

Before any switch:

1. Require an explicit compatible resolver and remap the routes to their intended destinations. Compare with the approved local baseline: check exact names, category paths, required headings, all **11 mappings**, and all **8 protections**. Check each mapping's destination and each protection's behavior, not just the counts. Transfer protections for any renamed names and verify them at the new names.
2. Resolve cross-references and verify the winning path and contents for both Hermes and the router against the approved definitions. Use the [Hermes precedence rules](configuration.md) for Hermes; do not infer router resolution from Hermes discovery or a locked name.
3. In an authorized isolated session, test the approved route and exact heading, and verify intended session activation without unintended automatic loading. Include regression cases where a wrong same-name copy would otherwise win, a translated heading replaces a configured exact heading, and a route encounters a reparse point. The gate must reject the wrong copy, and the router must reject the replacement heading and reparse point. Do not change live settings to run these checks.
4. Run regression checks against the approved baseline and demonstrate rollback to the prior routing and activation behavior before switching. Keep results and rollback details local.
5. Obtain acceptance and separate authorization for the switch. A failed check or missing required evidence prevents the switch; apply the [verdict rules](architecture.md).
