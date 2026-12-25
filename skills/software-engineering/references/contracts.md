# Contracts and effects

Read when changing a producer, consumer, store, control path, or configuration boundary.

1. Tabulate the authoritative owner and revision of each input, effective source/precedence and type, actual key and partition, decision order, output shape, and persistence point. Follow the runtime entry all the way to the consumers, including asynchronous, export or fallback paths where used. Distinguish what is required, observed, and only proposed.
2. Trace a concrete success, then fail at each material boundary before and after dispatch and commit. Note what is externally visible, persisted, still pending, or safe to clean up. Cleanup does not undo a committed effect. On the next retry use the same business identity and compare durable and downstream outcomes, not just a response code.
3. Identify which keys contend and which inputs create independent work. Hold the last item with a barrier, invert completion order and drive the dependent action before and after the observable completion boundary. For each case, state which result wins, how idempotency is enforced and whether stale work is rejected, merged or allowed. Compare duplicate, late, missing and partial data under the same policy.
4. Locate the real consumer of each contract change and a negative control that would fail on the old behavior or incompatible shape. Record authoritative transitions, valid alternatives, ordering invariants and rollback limits. A state inferred from a log without checking its consumer is not an observed outcome.
