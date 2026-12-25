---
name: systematic-debugging
description: Isolate and explain the first failing boundary.
version: 1.0.0
author: Project contributors, Hermes Agent, obra/superpowers
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [debugging, diagnostics, failures]
    related_skills: [test-driven-development, objective-tracking]
---

# Systematic debugging

## When to use

Use when a symptom has an unknown cause, a regression differs by environment, or a previous repair did not fix the real outcome.

## Procedure

1. Record exact symptom and expected result, caller, environment/revision, inputs, effective config and first failing boundary known so far. Recover previous observations and falsified leads through [objective tracking](../objective-tracking/SKILL.md) before resuming. Do not run commands or make changes outside permission.
2. Reproduce only within the allowed setup and attempt budget; otherwise record the evidence you have and what remains unknown. Trace a working and failing case through the same entry, branch selection, dispatch, persistence and next retry. Read [failure boundaries](references/failure-boundaries.md) when config, eligibility, asynchronous behavior, transport or SQL timing might explain the same symptom.
3. Form alternative explanations. Choose one distinguishing variable and predict which result would disprove a hypothesis. Run an isolated observation, record actual result, and keep falsified leads so the next session does not restart them. Locate why the first divergence occurs before patching it.
4. When a correction is approved, use [test-driven development](../test-driven-development/SKILL.md) for the failing consumer and verify recovery and downstream effects after the change. After three failed repairs, or earlier if budget is exhausted, stop repairing and reassess the design and assumptions with the decision owner.

## Pitfalls

Do not mistake missing work for ineligible work, declared config for the effective value, transport success for successful processing, or elapsed wait for slow execution. Do not repeat an uncertain write or suppress a diagnostic to make the symptom disappear.

## Verification

Relate the original symptom to the boundary, concrete evidence, one discriminating case, and its caller-visible outcome. Show what changed and what didn't, including retries and side effects. Label hypotheses and evidence gaps explicitly.
