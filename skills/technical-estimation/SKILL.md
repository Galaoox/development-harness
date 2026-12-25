---
name: technical-estimation
description: Estimate bounded work without granting approval.
version: 1.0.0
author: Project contributors, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [estimation, scope, effort]
    related_skills: [scope-validation, planning-and-decisions]
---

# Technical estimation

## When to use

Use to review an estimate, generate a new effort estimate, or price work if specifically asked. Reviewing structure, coverage or effort adequacy does not authorize repricing. An estimate never authorizes execution.

## Procedure

1. Pin objective revision, deliverable, consumer, exclusions, assumptions and approval limits with [scope validation](../scope-validation/SKILL.md). Separate completed or shared existing work from remaining work. Review task outcomes, dependencies, verification and realistic sequencing before adding hours or prices.
2. Read [methodology](references/methodology.md) before generating or recalibrating effort, combining tasks or changing assumptions. Give each task an independently checkable consumer outcome; count shared setup once, explain uncertainties, compare split and combined timing, and distinguish contingency from base effort. Use [planning and decisions](../planning-and-decisions/SKILL.md) for requested scope revisions and explicitly reconcile totals; do not silently alter a supplied estimate.
3. Use [paired delivery](references/paired-delivery.md) when no custom schema is required and paired CSVs are useful. The format is an optional default, not a condition of estimation. The [detailed example](templates/estimate-technical.example.csv) and [summary example](templates/estimate-summary.example.csv) show a synthetic pair. Respect a supplied schema instead and validate its own contract explicitly.
4. Use the [validator](scripts/validate_estimates.py) and its [offline tests](scripts/test_validate_estimates.py) together when delivering or maintaining the default pair. Distinguish validation of structure and arithmetic from review of scope and effort adequacy. When asked to price, keep units and authorized rates separate from estimated hours and make the effect of explicit changes visible.

## Pitfalls

Do not duplicate an existing task under a different title, hide unapproved scope in a reserve, or reprice when asked only to review. Do not present a single number with unstated dependencies or assumptions.

## Verification

Reconcile the estimate to the approved scope revision and check each task, assumed overlap and contingency against the base and total. For paired delivery verify same titles, order and hours, then run the prescribed validator. Report totals and omissions without claiming approval or adequacy from a syntax check.
