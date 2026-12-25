# Configuration

The native skill definitions are supplied as source; no live configuration is supplied or changed. The core has no fixed provider, profile, installation path, or permissions. A skill version represents portable behavior only. It never represents identity, permission, authority, or activation; use the approved source and revision to verify the effective instructions.

In Hermes, `skills.external_dirs` adds directories to skill discovery; it does not activate skills. `skills.auto_load` controls automatic skill loading into sessions. Inspection does not change either setting.

For same-name skills, Hermes resolves sources in this order, highest precedence first: trusted project, profile-local, `skills.create_dir`, then `skills.external_dirs`. A name locked against autonomous edits is still subject to this precedence: the lock does not control shadowing. Verify both the winning path and its contents against the approved definition; checking the name alone is not enough. When an approved rename changes a protected name, transfer its protections to the new name and verify that they still work. See the [canonical skill names](../skills/README.md) and the [migration gate](migration.md).

Keep actual roots, permissions, credentials, and session state local. An inert `config.example.yaml` and skill definitions named `SKILL.md` can be tracked outside private roots. Before committing, review the actual index: inventory indexed paths with `git ls-files --stage` and review staged changes with `git diff --cached`. Inspect the indexed contents of examples, including unchanged ones, for real values. Ignore rules do not protect tracked files or stop a force-add. See [installation](installation.md) for the inspection boundary.
