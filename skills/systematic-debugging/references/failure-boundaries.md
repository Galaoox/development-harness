# Failure boundaries

Read when multiple paths could produce the same missing result or when a repair only affects the last observed symptom.

- **Configuration:** follow a key from source and merge precedence to conversion and actual branching consumer. Compare explicit false/zero/empty to missing/unknown. Check parsed type and runtime value before assuming a reload or code change is needed.
- **Eligibility and dispatch:** establish whether the triggering record existed, whether selected by the real predicate and partition, and whether recording or dispatch occurred. Capture state just before and after the decision and use one case that meets one hypothesis but not the other.
- **Async and transport:** record enqueue, dequeue, dispatch, acknowledgment and committed effect separately. Look for blocked waits or exhausted capacity before concluding a transport fault. A response can succeed while processing fails later; a timeout can arrive after commit. Check pending and downstream state before retry.
- **SQL timing:** separate connection acquisition, execution, transfer, materialization and consumer processing using comparable authorized input. Check query parameters, plan and lock or wait state where authorized; contrast cold and warm runs, and do not attribute end-to-end elapsed time to one query without evidence.

For each observation record times or ordering, business identity, actual competing key or dependency, first divergent boundary and side effects. If it contradicts the hypothesis, retain it with the candidate identity for resume. Change only one factor in the next attempt and stop if a write's result is uncertain.
