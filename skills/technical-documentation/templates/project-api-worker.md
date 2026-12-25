# API and worker flow

Fill from the pinned artifact and sources, not assumptions. Localize headings, captions and prose in the delivered document; keep route, key, status and test literals unchanged.

## Consumers and revision

Identify the committed revision or explicitly requested candidate, the consumer, user action and observable result. Record the API entry and transport contract, worker entry, authoritative owners, and stable source anchors. Distinguish scope and unsupported behavior.

## Request, processing and completion

Describe the effective input and validation, accepted contract and response, durable boundary, and how the worker claims the job and produces the result. Draw the actual path from consumer to handler to queue or store, worker and final observer, labeling each transition with its version or effect. Distinguish acknowledgment from committed outcome and describe the alternative path if no job is created.

## Failure, retry and evidence

Trace invalid requests, failed dispatch, partial processing and retries using the same identity. Record what did not happen as well as visible effects that did; include any restrictions on cancellation or rollback. State material limitations; do not describe unverified behavior as fact. Link evidence to source anchors and cases where the reader’s format allows. Keep findings, unverified paths, open decisions, and reviewer and publication status in the [review record](../references/review-checklist.md) even if the visible document omits them.
