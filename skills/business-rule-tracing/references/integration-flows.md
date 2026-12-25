# Rule integration flows

Read when a rule's decision flows through more than one boundary, is observable later, or a report disagrees with a source.

Follow the business identity from its authoritative input through selection, mapping and versioned decision to stored state, messages, UI or export. At each transition record the grain, version, keys, units, default/null policy and event time. Reconcile accepted and rejected keys and the resulting totals at each boundary, including an example where raw row count differs from distinct entities. Compare a normal case with a partial input, duplicate event, late result and retry, preserving what each consumer is permitted to observe.

Collect only authorized telemetry that locates the first divergence: a case identifier, source version, branch/outcome and state transition at relevant boundaries. Avoid copying sensitive payloads; describe missing observability as a limitation and propose the narrowest useful proof. Report which requirement, input, mapping, persistence or consumer explains the difference, expected against observed results, and any design or ownership decision still open.
