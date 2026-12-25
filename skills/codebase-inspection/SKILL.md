---
name: codebase-inspection
description: Inspect a selected checkout without changing it.
version: 1.0.0
author: Project contributors, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [inspection, inventory, dependencies]
    related_skills: [software-engineering, git-operations]
---

# Codebase inspection

## When to use

Use for a read-only inventory, impact assessment, audit reconciliation, or a question about how a consumer actually reaches a behavior.

## Procedure

1. Confirm selected checkout, branch, exact revision, status, access and exclusions. Use [Git operations](../git-operations/SKILL.md) to distinguish worktree state from the index and commit. Do not change or build a reference checkout without separate permission.
2. Discover the actual entry paths by following runtime bindings, effective configuration, client calls, schemas and test entry points. Identify authoritative source and owners, version, dependencies and consumers, including deferred work and data access. Use independent discovery first, then compare with a supplied audit; reconcile omissions and disagreement instead of repeating its conclusions.
3. Record inclusion and exclusion criteria, anchors and revision. Distinguish references from actual calls, row counts from distinct business identities, and scale measures from cost. Use [software engineering](../software-engineering/SKILL.md) for impact across contract and persistence boundaries. Read [performance audit](references/performance-audit.md) if scale, data access or runtime overhead is at issue.

## Pitfalls

A matching symbol or dependency list is not an executed path. A count of code, joins, requests or records is not a latency, capacity, or cost claim. Respect data access permission; do not load real records or infer effective runtime values from an example.

## Verification

Show the actual path, owners, relevant version and bounded impact using stable anchors. State where inventory is incomplete, what the counts measure and what they exclude, and what would disprove a hypothesis. Do not assert runtime behavior or performance you did not observe.
