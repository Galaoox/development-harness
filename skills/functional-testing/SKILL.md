---
name: functional-testing
description: Test business actions and record their outcomes.
version: 1.0.0
author: Project contributors, Hermes Agent
license: LicenseRef-Internal
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [functional-testing, evidence, consumers]
    related_skills: [business-rule-tracing, objective-tracking]
---

# Functional testing

## When to use

Use to advise on, prepare, execute or report a test of a business action. Classify which phase is asked for; advice, preparation and reporting are not permission to execute. Distinguish autonomous authorized execution from accompanied execution where a person performs or approves steps.

## Procedure

1. Use [business rule tracing](../business-rule-tracing/SKILL.md) to identify the action, business identity, consumer, primary result, alternatives and failure. Specify expected UI/API and persisted effects in the permitted scope, including effects that must not occur.
2. Read [execution](references/execution.md) before choosing an environment, performing a test step, retrying or interpreting effects. Agree synthetic setup, identities, starting state, limits, who drives which step, and safe restoration. Run only authorized steps and avoid duplicating uncertain writes.
3. Preserve primary evidence with the actual case, observer, candidate, environment and action. In reporting-only work link existing evidence rather than rerunning. Use the [functional note](templates/functional-note.md) to deliver an editable Spanish report by default, including headings and labels. Keep test identifiers, statuses and machine or UI literals exactly as observed; use another human-facing language only on request.
4. Use [objective tracking](../objective-tracking/SKILL.md) for handoff and verification of durable evidence. Keep prior evidence and add corrected observations without overwriting what actually happened.

## Pitfalls

A skipped step is not a failure or a permission to rerun. An unavailable environment is not proof of behavior. Do not turn cleanup into a second business action or assume a timeout canceled a write.

## Verification

Reread the editable deliverable, reopen permissions-appropriate evidence links and check what was observed against precise case and candidate identities, statuses and omissions. Report actual and expected results separately, including restoration and anything left unverified.
