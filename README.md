# Development Harness

This repository defines a portable way to scope, deliver, and verify development work. The English core supplies 15 native skills with references, templates, and offline Python checks. It is available for inspection and local testing; nothing is installed or activated.

- [Architecture](docs/architecture.md): responsibilities, verdicts, and approval boundaries.
- [Configuration](docs/configuration.md): discovery, naming, and local policy.
- [Installation](docs/installation.md): inspection without activation.
- [Migration](docs/migration.md): what to carry forward and what must pass before a switch.

Included: [core skills](skills/README.md), [harness checks](scripts/harness/README.md), and the estimated-effort CSV validator with synthetic examples. Pending: [host adapters](adapters/README.md), [specializations](specializations/README.md), router remapping and integration tests. Offline checks do not establish runtime parity. See the [changelog](CHANGELOG.md) for unreleased changes.
