# Boundary comparisons

Read when a narrower change, a no-op, or an existing general mechanism might meet the same need.

1. Record the actual initial state: specific consumer action, UI state before the action, effective config source and typed value at the decision, and whether data is complete, partial, explicitly absent, or unknown. Record the symptoms at the consumer and first divergence. This is the baseline, not a description of an ideal run.
2. Test the supposed existing coverage through that entry with a discriminating input. For example, compare an omitted field to an explicitly empty field while all other values and subscription state match. If the generalized rule handles both as required, a separate mechanism may be unnecessary; if it doesn't, show the outcome that is still wrong.
3. Use the same baseline inputs and expectation for the minimum change and the alternative. Reset or isolate mutable state between attempts; specify which subscribers, downstream consumers and jobs are allowed, and the retry/attempt limits. Confirm no external effect is needed for analysis; otherwise obtain separate permission or use an isolated authorized case.
4. Record comparable observations, what was not reproduced, and the smallest result that would reverse the scope decision. Treat any missing live evidence as a check limitation, not a reason to quietly weaken the functional goal.
