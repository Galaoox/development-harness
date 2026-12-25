# Offline objective bindings

[`scripts/objective_bindings.py`](../scripts/objective_bindings.py) is a Python 3.12+ standard-library library. It pins objectives to approved release bytes and checks role assignments without a host, router, Git checkout, or live file loader. It is independent of the earlier [runtime lab](runtime-compatibility.md). Importing the module does not open or create a store.

## Trust and ownership

- The owner supplies a private **absolute** SQLite path outside the checkout on a local filesystem, with a trusted existing parent directory. The library does not infer permissions or approval. Each store has one `StoreIdentity`: an installation epoch UUID, one `Scope` (opaque profile ID, plan UUID, opaque repository ID), and a separate unique store UUID. Retain the identity independently of the database. Do not put local paths, prompts, credentials, or payloads in identifiers.
- Use one coordinator in one process. Its SQLite connection holds exclusive ownership until `close()` or context exit. Threads can share that coordinator; do not fork with it open, use a network filesystem, or manipulate the database while it is open. No distributed or multiprocess writers are supported.
- The owner supplies a `Registry` and the current `Anchor(sequence, digest)` from independent trusted approval evidence. Never make an anchor by rehashing untrusted input at admission or by reading it from the store. The persisted anchor is only a lower bound. Neither branch labels nor Git HEAD authorize a release. All changes used by a running coordinator must go through `update_authority`; trusted callers supply the current independent anchor at each operation. A changed anchor that has not been installed is not accepted. The library does not watch external files or detect a caller withholding an authority change.
- `Registry` version 1 has an increasing positive sequence, the exact scope, approved `(full commit, manifest SHA-256)` pairs, an optional selected commit, and revoked commits. Use lowercase hexadecimal full Git object IDs (40 or 64 digits) and 64-digit SHA-256 values. Duplicate commits in either list are invalid. Revocation wins over approval; the selection must be approved and not revoked. `registry_digest` is a canonical encoding helper for the approval owner. It covers the version, sequence, scope, approval map, selection, and sorted revocations, independent of list order.
- A selection change, including selecting an older release, affects only new enrollments. An existing pin stays on its exact commit and manifest and can be used while approved. Revocation or removal invalidates affected executions and grants, even if that release is later reapproved. A jump over registry sequences invalidates all active grants because an intervening revocation could have been missed. Reopening never restores grants.

## Snapshot format

Supply a `Snapshot` with the exact manifest bytes, exact routing map bytes, and a dictionary of relative paths to immutable `bytes`. The library takes its own read-only file map, not copies of the file bytes. It validates the entire snapshot at enrollment, resume, and role admission, including files outside a role's assignment. Role reads return verified in-memory bytes, not paths to reopen. Routing reuses the verification from resume as described below.

The version 1 manifest is UTF-8 JSON with exactly these top-level keys:

| Key | Value |
| --- | --- |
| `version` | Integer `1`. |
| `repository` | The exact scope repository ID. |
| `commit` | The full pinned commit ID. |
| `routing_sha256` | SHA-256 hex digest of the raw routing map bytes. The library does not interpret routes. |
| `files` | Complete map of paths to objects with exactly `size` (nonnegative byte count) and `sha256` (SHA-256 hex digest of raw file bytes). |

Encode with keys sorted throughout, separators `(',', ':')`, and no BOM or trailing newline. Paths are slash-relative, with ASCII letters, digits, dots, hyphens and underscores in components. Traversal, empty components, trailing dots, Windows device names, and case or file/directory aliases are rejected. Only paths for regular files belong in the manifest; supply their bytes from an already reviewed snapshot. The library cannot prove filesystem file types or archive/acquisition provenance.

## Use the coordinator API

The following functions take **already approved** inputs from a trusted owner. Initialize once with a newly allocated identity; reopen only with the independently retained identity and anchor. `Enrollment` includes scope, the trusted unique request UUID, and the exact expected revision. A retry of that whole request can recover the original still-open, approved pin even after selection changes. Reusing the ID with a different request does not repin it. Keep the returned `Binding` in private tracking for explicit resume.

```python
from scripts.objective_bindings import Assignment, Coordinator, Role


def provision_and_enroll(path, identity, registry, expected_anchor, request, snapshot):
    with Coordinator.initialize(path, identity, registry, expected_anchor) as owner:
        return owner.enroll(request, snapshot, expected_anchor)


def resume(path, identity, registry, expected_anchor, binding, pinned_snapshot,
           session_id, turn_id, assigned_path, review):
    with Coordinator.open(path, identity, registry, expected_anchor) as owner:
        execution = owner.resume(binding, session_id, turn_id, pinned_snapshot, expected_anchor)
        slot = Assignment(execution, Role.VERIFIER)
        grant = owner.grant(slot, (assigned_path,), pinned_snapshot, expected_anchor)
        packet = owner.handoff(slot, grant, pinned_snapshot, expected_anchor)
        # review receives only the assigned bytes and returns a bytes payload.
        reviewed_result = review(packet.files)
        return owner.admit_result(slot, grant, reviewed_result, pinned_snapshot, expected_anchor)
```

`resume` is also the first start and the way to rebind execution to a new session or turn, never to a different release. It does not enroll a missing objective. It issues a fresh generation even for identical session and turn UUIDs. Call `suspend` before compaction or interruption, then resume explicitly. `close_objective` permanently tombstones the pin and its request ID. `close()` only closes the coordinator.

The trusted coordinator alone assigns paths to Developer or Verifier. Every grant-backed read, handoff and result checks the entire expected assignment (store, scope, objective, revision, execution generation, session, turn and role), the active grant, current approval, and the supplied bytes. A session or task hint is never an identity. Do not hand an assignee the coordinator API or full snapshot. An opaque grant is not transferable between assignments and is not for serialization or logging. Result admission consumes its grant under the same lock as approval updates; a result admitted first is not undone by a later revocation. A denial does not return a packet or accepted result. The library neither executes nor authorizes subsequent host actions, and it does not persist result payloads, prompts, project paths, tokens or secrets.

## Offline pinned router integration

[`RouterBridge`](../scripts/router_bridge.py) adapts the existing coordinator to a compatible router's optional `register(ctx, resolver=...)` entry point. It is not a host adapter or a second approval store. The bridge accepts only the exact 11 approved `(path, title)` pairs encoded in `APPROVED_ROUTING`, as canonical UTF-8 JSON (sorted keys, compact separators, no trailing newline; `null` is the whole file). Those bytes must already be in the independently approved snapshot. A route reading a heading includes the exact heading and its section. Handoff reads the adapter README as advisory documentation, never as a native `skill_view` source. No profile allowlist, local substitute or unpinned manual lookup is used in bound mode.

For a trusted owner driving the offline hooks:

1. Supply the existing coordinator and a function returning the current independent anchor (or `None` when unavailable). Install authority changes through `Coordinator.update_authority` as usual. Resume the pinned objective, then call `bridge.bind(execution, snapshot, session_id=..., turn_id=...)` with the same `Snapshot` object **before** restoring or building prompt context. The owner explicitly associates the exact external IDs with the execution UUIDs; neither chat text nor routing hints establish that association. A binding failure must stop that host flow outside the router's advisory hooks.
2. Retain and pass the *original* opaque `routing_ticket` to `pre_llm_call`, `pre_api_request` and `post_tool_call`. Do not acquire another execution's ticket for a pending callback or put tickets in history, tool arguments, logs or persistent state. To observe a successful native read, the trusted loader must attest its original pinned source and exact tool call ID with `bridge.attest_read(...)`, then pass that proof as `read_provenance`. Never build this proof from a tool's reported name, path or text. Neither the bridge nor `skill_view` observation provides a loader or permission to read a file.
3. Call `suspend` **before** compaction or interruption. After explicit resume, bind a new ticket even if the external IDs and release bytes are unchanged. An obsolete callback must keep its obsolete ticket and be denied. The router does not reuse history or classifier hints between executions in bound mode. Hook denial means no router guidance or observation; it does not stop a host from assembling or submitting its own prompt or from running a tool. The host must enforce any such denial itself.

The coordinator keeps a reference to the exact immutable `Snapshot` fully verified at `resume`, without copying file bytes. Routing admission rejects a different object even if its bytes are identical. It checks the current anchor, approval, execution generation and deadline without hashing the snapshot again. The coordinator releases its reference when the generation is replaced or invalidated, or the coordinator closes. Outstanding tickets and read proofs can keep the snapshot in memory longer; discard them once callbacks have drained.

Routing checks use the same coordinator lock as suspend and revocation. The router stages ledger writes in a transaction, checks the original execution, current approval, and deadline under admission, and releases the coordinator lock before SQLite commits. Denied writes roll back. The 250 ms observation deadline applies to authorization, not callback return or durability. An authorized record can commit after the deadline or suspension, but it remains historical evidence for the original generation only, not a grant.

A committed claim does not authorize classifier dispatch, and a recorded offer does not authorize delivery. Both decisions use a fresh admission after the corresponding commit, with a nonwaiting activation check and a deadline check. The decision inside admission is the ordering point relative to suspension and revocation. Suspension or revocation before dispatch admission prevents the call; after admission it cannot retract the authorized dispatch, even if transport has not started yet. Transport and content matching run outside the coordinator lock. A separate delivery admission suppresses any result that has since become stale. A reservation can remain without a result if it outlives its execution.

The host must recheck current authorization immediately before using returned guidance. Neither SQLite ledger participates in the other's transactions. Tickets and read proofs are process-local and are not available through native production callbacks in this increment.

Selection and rollback go through the trusted registry: selecting A again affects new enrollments, not existing B pins. To return to default router mode in an offline fixture, suspend bound work, turn routing off and drain its callbacks, then register without the resolver. Keep the ledger and local allowlist intact and require separate opt-in. This does not authorize a live switch; see the [migration gate](migration.md#router-plugin-switch-gate).

Run the cross-checkout check explicitly with a compatible router checkout, using an existing scratch directory outside both checkouts for temporary data:

```text
python -I -B -X utf8 tests/runtime/router_integration.py PATH_TO_ROUTER_CHECKOUT
```

The check uses the real hooks and coordinator, a fake classifier and a synthetic profile. Standalone harness discovery does not require a router checkout. Neither check proves native host ticket plumbing, pre-prompt enforcement, tool-loader provenance, or runtime parity.

## Recovery and limits

A missing, mismatched, invalid, corrupt or known-restored store is not a new store. Stop work; if a restore is known or suspected, close the coordinator and quarantine the database and any SQLite sidecars manually. `open(..., known_restored=True)` refuses to proceed. Check independent ownership, approval and objective evidence; if starting over is authorized, use a new epoch and store UUID and explicitly initialize at a new private path. Never reuse the old identity to replace a missing database. There is no automatic backup restoration, repair, reconstruction, or privileged detection of an indistinguishable rollback. SQLite's normal transaction recovery is not evidence that a restored copy is current.

This library does not establish host pre-prompt checks, actual instruction loading, host locks, project notes, runtime parity, or publication approval. These remain independent integration gates.
