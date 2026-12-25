---
name: test-driven-development
description: Drive changes with real consumer regressions.
version: 1.0.0
author: Project contributors, Hermes Agent, obra/superpowers
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [testing, regression, design]
    related_skills: [software-engineering, systematic-debugging]
---

# Test-driven development

## When to use

Use when adding or repairing observable behavior that can be checked through a representative caller. For an unclear failure, locate the cause with [systematic debugging](../systematic-debugging/SKILL.md) first.

## Procedure

1. **RED:** Start with a small test of the real calling path against isolated offline data. Run it unchanged and verify it failed for the expected behavioral reason, not import, fixture, setup, selection or environmental failure. If the code already exists, do not delete or falsify it to manufacture RED. Use a meaningful passing characterization to preserve existing behavior and note what baseline comparison is unavailable.
2. **GREEN:** The selected writer makes the minimum change that satisfies the tested outcome and other approved contracts. Run the same case again. Use a decisive negative control that would detect an incorrect branch or unauthorized side effect, not a test of setup.
3. **Refactor:** Once behavior passes, simplify with [software engineering](../software-engineering/SKILL.md) and rerun affected tests after the final change. Keep evidence observable and stable. Read [database regressions](references/database-regressions.md) for query logic and [HTTP deadline tests](references/http-deadline-tests.md) for timeout and cancellation paths.

## Pitfalls

Do not narrow the test to a helper that the consumer bypasses, count repeated labels as distinct cases, or assert only a response when durable effects matter. Use race barriers or controlled clocks rather than sleeps. No live data, unexplained retries, or unrelated changes to achieve green.

## Verification

Record the actual RED cause or passing characterization, GREEN at the same entry and data, and final checks of the change and caller. Show effects that must not occur and the boundary variants required by the request. Preserve failing evidence until the corrected exact candidate is reviewed.
