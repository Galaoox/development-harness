# Distinguishing rule cases

Read when changing a classification, numeric calculation, cutoff or fallback.

1. Build a base case with a known classification. Copy its business grain and effective configuration, then change a single discriminating field per case. State which ordered branch you predict and what observation would reject that prediction.
2. Distinguish explicit null, omitted, zero, malformed, out-of-range and ambiguous values. Show when to reject, default, defer, or take an alternate branch; assert the consumer actually observes that difference. For unit conversions, check values on each side of rounding and conversion thresholds in their original and effective units.
3. Compare just before, exactly on, and just after each relevant time boundary using effective timezone and precision. If records tie, vary stable decision keys or event order so a non-deterministic tie-break cannot pass accidentally. Use a case with overlapping rules to prove their order.
4. Record both the input and the business result at the consuming boundary. Mark any rule/implementation discrepancy and name its owner; do not fold a proposed choice back into the historical requirement.
