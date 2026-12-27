# Workspaces and corrections

Read before allocating any writable workspace and before resuming, correcting or handing off a candidate.

- Verify the root, worktree, branch, revision, index and dirty/untracked state. Separate write scope from reference-only sources; preserve raw identities and protections for prior work. Do not overwrite work with unclear ownership or scope. An isolated workspace needs approval and proof of its exact inputs.
- For a bounded correction, reuse the writer only if inputs, approvals, route, tools and budget still match. Send the failed consumer case, evidence, allowed paths and stop limits, not unrelated private context. Never overlap writers. Release ownership or transfer only after the previous writer and descendants stop and the checkout, candidate and stop or rollback effects are reconciled.
- Resume a pause only explicitly. After interruption, check processes, receipts and end state; resolve whether an uncertain write occurred before attempting anything again. Reconcile drift per path and stop if ownership is unclear.
- Transfer the independently pinned candidate and applicable proof; retest the receiving checkout against the required criteria, including any evidence invalidated by the transfer. Do not repeat commands blindly to fill a gap.
