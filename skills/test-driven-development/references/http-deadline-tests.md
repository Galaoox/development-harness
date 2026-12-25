# HTTP deadline tests

Read when a request deadline, cancellation or downstream dispatch changes.

Drive the real request handler with synthetic input using a controllable transport, clock or cancellation signal. Gate downstream work with barriers rather than sleeping. First let the full request succeed; then force expiry (a) before dispatch and (b) after one item is dispatched while a later item is blocked. Record which calls reached each boundary and whether the worker observed cancellation. A timeout response does not guarantee that a remote operation stopped or was undone.

Assert the observed status, partial response contract, calls not made and persisted downstream effects after cleanup. Release the gated work and verify how late completion is handled. Retry with the same identity and verify the promised deduplication, repetition or rejection; vary the last-item order when completion or cancellation is shared. Teardown should release all barriers and fail fast if expected dispatch never occurs. Keep a negative case where ignoring the deadline or dropping a downstream check would actually fail.
