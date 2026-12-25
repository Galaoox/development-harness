# Migrations and improvements

Read before a compatibility port or when proposing an improvement uncovered during a migration.

1. Freeze baseline A: identify the exact source, starting state, inputs, environment, consumer, and evidence. Discover current flows independently before reconciling with historical reports. Characterize A before changing it, including observable outcomes and known limitations. Do not treat protocol, routing or ownership inferred from a name as fact.
2. Build compatibility candidate B separately from improvements. Keep the behavior and responsibility contract; use only authorized portable sources. Compare A/B with the same inputs, initial state, boundaries, limits, variants and evidence. Note any departure in the matrix; investigate unexplained differences, including missing evidence.
3. Isolate proposed improvements in C only when justified by an observed failure, a demonstrated gap, or an approved goal. Compare B/C for the intended change and A/C for cumulative parity and intentional differences. Use equivalent conditions: same subscriptions or consumers, comparable data, order and attempts, isolated side effects and stated tolerances. If one comparison is impossible, record the gap and its effect on acceptance. Do not make a performance claim without measurement.

## Continuous investigation and review

For each objective, flow, and finding, proportionally check functional, architectural, algorithmic, data/resource and operational consequences. Trace the real caller and downstream sinks before accepting a migration or labeling a finding unrelated. Fill the matrix with one row per case and pair: baseline IDs, setup, trigger, expected parity or difference, observations, evidence locations, applicable limits and verdict. Review its coverage against the agreed cases, not just rows someone ran. Record adjacent findings with the observed fact, hypothesis, owner, affected outcome and smallest refuting check. Reconcile discoveries against the current plan before the next objective; an improvement needs a scope decision, not just a promising measurement.
