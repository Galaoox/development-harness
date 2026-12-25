---
name: technical-documentation
description: Document verified behavior and its boundaries.
version: 1.0.0
author: Project contributors, Hermes Agent
license: NOASSERTION
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [documentation, contracts, evidence]
    related_skills: [codebase-inspection, business-rule-tracing]
---

# Technical documentation

## When to use

Use for as-built project or rule documentation, interface and flow explanations, or review of an existing technical description. Default to an exact committed revision; if explicitly asked to document a candidate, identify that uncommitted source and distinguish it from the current committed behavior.

## Procedure

1. Pin source, revision, audience and requested scope. Use [codebase inspection](../codebase-inspection/SKILL.md) for the actual entry and authoritative owner; for rules use [business rule tracing](../business-rule-tracing/SKILL.md) to separate policy, implementation and proposed changes. Reconcile claims to stable paths, symbols, config keys and linked contracts at the pinned revision.
2. Use the [API and worker template](templates/project-api-worker.md) when an interface drives background work; use the [functional rule template](templates/rule-functional-flow.md) when explaining rule paths. Open with the consumer and observable outcome; show primary, alternate and failure flows, boundaries, side effects and evidence. Include negative claims only if bounded by evidence (such as what won't be persisted before validation).
3. Localize the visible deliverable by default into Spanish, including headings, captions, diagrams and labels, unless a different language is requested. Preserve code, identifiers, contract literals, UI strings and test names verbatim.
4. Read the [review checklist](references/review-checklist.md) before submitting or publishing. Review source anchors and evidence and verify diagram/rendering claims where relevant. Keep evidence, findings and open decisions in a review record tied to the reviewed revision and deliverable, even when the reader’s template excludes them. Keep material limitations visible to readers and do not present unverified behavior as fact. Request separate approval for publication or release; a documentation assignment cannot authorize either.

## Pitfalls

Do not describe a design proposal or running environment assumption as committed fact. Do not assert guarantees from a missing code path or infer consumer behavior from the schema alone. Do not propagate local values or credentials into examples.

## Verification

Reconcile each material claim against its source and actual consumer; verify links and diagram paths from the deliverable. Separate observed guarantees, limitations and untested flows. Share or publish only when authorized.
