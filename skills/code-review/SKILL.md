---
name: code-review
description: Review exact candidates against required outcomes.
version: 1.0.0
author: Project contributors, Hermes Agent, obra/superpowers, MorAlekss
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [review, evidence, verification]
    related_skills: [software-engineering, git-operations, objective-tracking]
---

# Code review

## When to use

Use for a plan audit, a candidate review, or a correction that invalidates earlier review. Choose depth by impact, reversibility, and evidence risk, not file count.

## Procedure

1. Choose text review for genuinely static text with no changed execution contract; inspect full changes and affected links/claims. Use standard review for a bounded behavior or contract change; inspect full changes and test the real consumer. Reinforce where failures can propagate, ownership is unclear, or concurrency, transfers, persistence, or multiple consumers matter: require applicable baseline, adverse cases and independent checks. Self-review is useful but cannot supply mandatory independence.
2. Read [evidence and baselines](references/evidence-and-baselines.md) before planned Git modifications, transfers or tests. Apply [Git operations](../git-operations/SKILL.md) for index and worktree boundaries. Examine actual source and the full candidate, including tests, dirty/staged/untracked changes, protected paths and effective inputs. Use [specialized review](references/specialized-review.md) when logs, serialization, API/UI, persistence, isolated reproduction or performance are material.
3. Compare what was observed with the obligations fixed before seeing conclusions. Use [software engineering](../software-engineering/SKILL.md) to trace the real consumer and adjudicate failure, alternatives and retry. Report each finding with severity and location, the first affected outcome, evidence, and a discriminating correction check.
4. Return bounded fixes to the same authorized writer when eligible. Re-pin the candidate after substantive corrections and retest on transfer; do not blindly rerun an uncertain command or ignore failures by retrying. Update the [objective record](../objective-tracking/SKILL.md) with candidate, evidence and limits.

## Selection sufficiency

Define mandatory criteria and variants independently of author reports, test filters and available logs. Before reading conclusions, derive counterexamples with the input, branch, expected observation and observation that would reject the result. Establish the executed case identity, including parameter values, unique run, loaded artifact and exact candidate. Distinguish duplicate test names, IDs or repeated runs from distinct observations; inspect assertions for the real consumer and meaningful consequences. An apparently broad selection can miss a single required adverse case.

## Pitfalls

A green exit, a matching digest, test discovery, or a worker's completion does not prove the behavior. An unborn Git checkout or unsupported state needs separate explicit evidence; never fabricate a HEAD or treat index and raw bytes as interchangeable.

## Verification

A proven applicable `FAIL` takes priority over gaps. Use `BLOCKED` when mandatory evidence, identity or required independence is missing, and `PASS` only if all mandatory exact evidence satisfies its criteria. `NOT RUN` describes a check, not a verdict. Associate observations and limits with the reviewed candidate and separate acceptance from publication.
