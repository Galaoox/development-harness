# Specialized review

Read when a review touches a logger, serializer, UI or API surface, persistent state, reproduction environment or performance claim.

| Surface | Independent case |
| --- | --- |
| Logs and diagnostics | Trigger the real failure and associate the entry with its caller and outcome. Distinguish an attempted action from committed work. Inspect exposure and confirm secret or unrelated values are not disclosed. |
| Serialization and API | Feed valid, invalid, absent and default values through actual encoder/decoder and endpoints. Assert type, shape, status and meaningful consumer behavior, including old clients where relevant. |
| UI | Exercise the actual entry, effective selection and loaded state; assert the user-visible result, the alternate flow, and failure or pending behavior. Check backend input, not just a label. |
| Persistence | Observe records and downstream effects after commit, rollback and cleanup separately. Retry the same identity with a delayed or stale completion and check the persisted result. |
| Isolated reproduction | Freeze the revision and fixture, record starting state and consumers/subscriptions, change one factor, and enforce attempt and side-effect limits. Report an unavailable dependency rather than substituting invented evidence. |
| Performance | Confirm that the same outcomes and amount of work are measured. Control input, startup state, concurrency and timing; compare observed distributions, not one convenient elapsed time. |

Inspect changed test selection and assertions independently of the author's conclusions. Return each mismatch with the exact candidate, observed case, expected result and next discriminating check. If the surface requires a mandatory case not run here, show the resulting coverage gap.
