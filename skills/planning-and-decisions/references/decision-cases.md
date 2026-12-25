# Decision cases

Read when a choice changes dependencies, failure handling, or the observable benefits of a plan.

| Situation | Compare | Disposition and next check |
| --- | --- | --- |
| An existing consumer already handles an omitted value | Run the same entry with omission, explicit empty and populated data; observe the effective branch and output. | Maintain or dismiss only if the expected consumer behavior already holds. Keep the distinguishing failure if any case diverges. |
| A response times out after a downstream write | Distinguish before dispatch, after dispatch and after commit; retry the same identity and check effects, not just the response. | Redefine the retry contract or defer it with an owner; never replace it with a timing guess. |
| One task combines independent rollout boundaries | Compare shared setup and migration order on both rollout and rollback, including old consumers. | Split when each objective can be verified independently; expand only with permission if both boundaries must change. |
| A simpler design delays secondary work | Compare the current and proposed ordering with the last item held; compare primary benefit and adverse outcomes. | Replace only when the requirement permits the difference. If it requires all items complete, do not silently scope that out. |

For each row you use, pin the evidence and authority, expected differences, impact on later objectives, and a next safe action. Keep rejected alternatives and the conditions under which they should be reconsidered. Record timing as order and boundaries first; measure elapsed time only when the decision requires it and conditions are comparable.
