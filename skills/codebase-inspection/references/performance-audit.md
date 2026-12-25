# Performance and scale inspection

Read when investigating volume, data access patterns, cold-start latency or potential regressions.

1. Identify the actual entry and dependencies, the work done per business key and where data is materialized. Count raw calls, rows or objects and distinct entities separately; state selection, partition, units and input range. Look for repeated reads, large scans, paging, redundant transforms and serialization only on paths that actually execute. Keep the inventory read-only and use authorized bounded access.
2. Separate static observations from runtime claims. For a measurement authorized elsewhere, record candidate, environment, work completed, distribution of inputs, effective data, concurrency and cache/setup state. Compare cold and warm runs separately and use the same consumer entry, timing boundaries and equivalent work. Isolate startup, query, transfer and consumer processing, and state whether waits or failures were part of the measurement.
3. Report which dependency or consumer is affected and what observation would disprove it, such as measuring calls when input size doubles while distinct keys stay fixed. Counts and theoretical scaling are not cost estimates or evidence of end-to-end latency. Limit conclusions to the observed setup, or mark a missing runtime check instead of inventing a value.
