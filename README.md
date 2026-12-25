# Development Harness

This repository defines a portable way to scope, deliver, and verify development work. The English core supplies 15 native skills with references, templates, and offline Python checks. It is available for inspection and local testing; nothing is installed or activated.

- [Architecture](docs/architecture.md): responsibilities, verdicts, and approval boundaries.
- [Configuration](docs/configuration.md): discovery, naming, and local policy.
- [Installation](docs/installation.md): inspection without activation.
- [Migration](docs/migration.md): what to carry forward and what must pass before a switch.
- [Optional offline objective bindings](docs/objective-bindings.md): durable release pins, scoped role assignments, and an offline pinned router bridge; not required by the shared method.
- [Offline runtime compatibility lab](docs/runtime-compatibility.md): isolated discovery, router reader, and revision model checks.

Included: [core skills](skills/README.md), [harness checks](scripts/harness/README.md), the estimated-effort CSV validator with synthetic examples, and five [opt-in host adapter contracts](adapters/README.md). The adapters are documentation only; selecting one requires an explicit decision per objective. Pending: [specializations](specializations/README.md), live router switching and host verification. Offline checks do not establish runtime parity. See the [changelog](CHANGELOG.md) for unreleased changes.
