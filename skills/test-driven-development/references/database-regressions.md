# Database regressions

Read when changing a query, persistence rule, grouping, date predicate or mapping.

1. Make an offline synthetic dataset with one qualifying row, an adjacent nonqualifying row, and competing keys where joins or grouping can double count. Drive the actual query path through a representative consumer. Use the supported semantics for the database under test; do not claim dialect parity from a substitute that treats these cases differently.
2. Vary one discriminator at a time: SQL NULL versus zero and no row, matching units versus converted units, just before/on/after an inclusive date boundary using the effective time zone, and tied timestamps with different keys. Select cases where the suspected predicate produces a different output, and assert exact key membership, values, totals or rejection instead of row count alone.
3. Where persistence changes, fail between statements or commit and cleanup with a controlled barrier. Read the resulting state through the consumer, retry the original identity, and assert no duplicate or wrong partition effect. Roll back or discard isolated fixtures. Record differences that cannot be reproduced offline rather than broadening read or write scope.
