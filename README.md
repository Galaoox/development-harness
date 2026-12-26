# Development Harness

How do you know an AI-assisted change does what the user asked? Development Harness gives developers and reviewers a portable way to agree on what should happen, make an authorized change, and judge it using evidence from the exact change under review. The method does not depend on a particular AI tool.

## What counts as evidence?

Suppose a table has three rows with IDs `A`, `B`, and `C`. Select `A` and `C`, then download the CSV. Inspect the file produced by the exact change under review: it must contain exactly those two IDs, once each.

- **FAIL:** The downloaded file contains `A` and `B`, or `A` twice. That proven failure takes priority even if another required check lacks evidence.
- **BLOCKED:** No applicable failure is proven, but authorized evidence for a required check is missing, for example because no one had permission to download the file.
- **PASS:** Sufficient evidence from the exact change satisfies every required criterion, including the downloaded IDs.

`NOT RUN` records that a check did not execute and why; it is not a verdict. Acceptance does not authorize publication, deployment, or activation.

```mermaid
flowchart TD
    A["Agree on scope and checks"] --> B["Make the authorized change"]
    B --> C["Review evidence for that exact change"]
    C --> D{"Proven failure?"}
    D -->|"Yes"| E["FAIL"]
    D -->|"No"| F{"All required evidence sufficient?"}
    F -->|"Yes"| G["PASS"]
    F -->|"No"| H["BLOCKED"]
```

The **Owner** decides the goal, scope, and permissions. The **Orchestrator** coordinates the work and decides whether to accept it. The **Developer** makes the authorized change and reports checks and limits. The **Verifier** checks the result against the agreed criteria and reports evidence and a verdict. These are responsibilities, not four required agents. Where independent verification is required, the Developer's own checks cannot replace it. See [Architecture](docs/architecture.md).

## Explore without installing

Start with the [core skills](skills/README.md): read the scope-validation and code-review entries and use the CSV example to identify what evidence you would ask for. The portable core includes 15 native English skills, references, and templates. The [offline Python checks](scripts/harness/README.md) support verification; the repository also includes an estimated-effort CSV validator with synthetic examples. If you run checks, follow the linked isolation instructions for an authorized synthetic home and temporary directory.

The five [opt-in host adapter contracts](adapters/README.md) are documentation only. Selecting one takes an explicit decision per objective. Private settings and evidence stay local; nothing here installs or activates a host integration.

```mermaid
flowchart TD
    A["Portable core"] -->|"Supported by"| B["Offline checks"]
    C["Opt-in adapter docs"] -.->|"Describe host use of"| A
    C -.->|"Do not load or change"| D["Private local settings and evidence"]
```

- [Configuration](docs/configuration.md): discovery, naming, and local policy.
- [Installation](docs/installation.md): inspection without activation.
- [Migration](docs/migration.md): what to carry forward and what must pass before a switch.
- [Optional offline objective bindings](docs/objective-bindings.md): durable release pins, scoped role assignments, and an offline pinned router bridge; not required by the shared method.
- [Offline runtime compatibility lab](docs/runtime-compatibility.md): isolated discovery, router reader, and revision model checks.

[Specializations](specializations/README.md), live router switching, and host verification remain pending. Offline checks do not establish runtime parity. See the [changelog](CHANGELOG.md) for unreleased changes.

## License

Original work is under the [MIT License](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for credits and upstream license notices.
