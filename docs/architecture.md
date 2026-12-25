# Architecture

| Role | Responsibility |
| --- | --- |
| Owner | Decides objectives, authorized scope, and trade-offs; resolves decisions outside delegated authority. |
| Orchestrator | Coordinates scoped work, collects evidence, and accepts or rejects the result against the agreed criteria. |
| Developer | One Developer implements each authorized scope and reports changes, checks, and limitations. |
| Verifier | Checks the result against the acceptance criteria and records evidence. This is a responsibility, not necessarily a separate person or agent. |

When independent verification is mandatory, someone other than the Developer must verify the scope. If an independent Verifier is unavailable, acceptance is `BLOCKED`; the Developer's checks do not replace it.

| Verdict | Meaning |
| --- | --- |
| `PASS` | Evidence satisfies the applicable acceptance criteria. |
| `FAIL` | Evidence shows that an applicable criterion was not met. |
| `BLOCKED` | A required prerequisite, access, or independent check is unavailable, preventing a verdict on compliance. |

`NOT RUN` describes a check that did not execute; it is not a verdict. Record why it did not run. A required check that cannot run blocks acceptance when no authorized equivalent is available.

A proven failure on the reviewed candidate takes priority over evidence gaps. A passing verdict requires evidence for every mandatory criterion on that exact candidate; test exits and identity checks alone do not establish acceptance.

The [core skills](../skills/README.md) define the workflow and the [offline checks](../scripts/harness/README.md) support verification. They do not select a provider, prescribe a second agent, or grant access or execution rights. Use English internally and Spanish for user-facing decisions, tracking and reports unless another language is requested. Preserve machine-facing literals.

Approval and acceptance are not publication. Staging, committing, publishing, deploying, or enabling anything requires its own authorization. Keep permissions, credentials, session state, and private evidence local. See [configuration](configuration.md) for discovery boundaries and [migration](migration.md) for the switch gate.
