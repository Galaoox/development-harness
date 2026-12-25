---
name: git-operations
description: Make approved Git changes without losing user work.
version: 1.0.0
author: Project contributors, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [git, worktrees, authorization]
    related_skills: [code-review, objective-tracking]
---

# Git operations

## When to use

Use when inspecting repository identity, preparing an explicitly approved Git modification, or verifying a reviewed commit or publication. Staging, committing, fetching or publishing are not implicit in a code task.

## Procedure

1. Confirm the exact worktree, branch, full HEAD, status including untracked paths and effective index. Preserve raw worktree hashes for relevant files and staged-entry hashes, modes and staged diffs separately. Identify dirty/staged changes and ownership before operating; unexpected work is not yours to reset or absorb. Apply [code review](../code-review/SKILL.md) for candidate capture and evidence around tests.
2. Default to deny. An existing explicit Owner standing grant can cover only staging and local commit of the commissioned increment under this rule. Use it only after technical acceptance and only if the recorded grant demonstrably covers the operation and the exact reviewed path/hunk manifest within the commissioned scope. Match the manifest and its accepted candidate to the actual changes. Prove that disjoint changes, including partial hunks, stay untouched and out of the commit. Acceptance alone grants nothing. The standing grant does not cover use of an isolated index, fetch, push, publication, deployment, or any wider action. If the grant or its exact coverage cannot be established, require specific authorization before acting.
3. Inspect the planned staged diff and verify the actual indexed contents before committing, including relevant unchanged or protected files; no unrelated or private changes may enter the commit. For partially staged or disjoint staged work, read [isolated index](references/isolated-index.md) before any modification; preserve partial hunks or stop. Overlapping or unknown ownership is a stop, not permission to re-stage. Avoid force, add-all, reset, and any rewrite not authorized.
4. For an approved commit, confirm effective author and committer and use an English imperative message. Review intended paths and resulting tree after hooks, including parent and byte/entry identities. Check the real worktree and index again for user changes; if hooks or another writer changed the result, stop and report rather than silently editing or publishing it.
5. For separately authorized remote work, confirm remote, target branch and expected revision without accessing credentials. Compare the full freshly fetched SHA for that ref and the approved local commit as appropriate before acting; verify the actual remote result after the authorized operation. Do not assume a stale tracking ref or abbreviated hash is proof. No implicit push, publication or deployment.

## Pitfalls

A clean-looking status does not prove the right branch, HEAD, index flags, or raw bytes. A path can carry both staged and unstaged hunks. Do not let a hook, filter, worktree sharing the index, or unexpected state silently change the approved candidate.

## Verification

Record exact operations, expected and resulting full IDs, affected paths and preserved entries in [objective tracking](../objective-tracking/SKILL.md). Use exit codes and independently compare evidence; if bytes, staged entries, parent or remote SHA disagree, stop. Do not run an unauthorized follow-on operation to make the result look clean.
