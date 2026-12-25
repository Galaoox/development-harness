# Hermes

## Source responsibility

Carry forward the resolution and explicit application of approved skills, not the local Hermes profile or the separate router. The Orchestrator selects this adapter for an objective; the Developer and any separately appointed Verifier consume only the pinned instructions relevant to their assignments. Dependencies are an authorized Hermes installation, a known effective profile, readable approved source and revision, and, if the objective uses the router, its separately approved mapping and baseline. This contract stays outside discovery and does not configure the host.

## Preflight

Before sending an objective prompt, identify the effective profile and approve the full source revision and instructions, not just a skill name or version label. Compare the intended selection with the effective roots in [Hermes configuration](../../docs/configuration.md): trusted project > local profile > `skills.create_dir` > `skills.external_dirs`. Inspect missing or unreadable roots, disabled or locked names, and all same-name copies. A lock protects against autonomous editing, not shadowing. Compare the actual winning path and raw bytes with the approved definition, and verify required protections independently. Stop if any unresolved root or setting prevents that comparison.

## Execution procedure

1. Verify discovery, automatic loading, and application separately. `skills.external_dirs` contributes to discovery; `skills.auto_load` governs automatic loading. Neither discovery nor an index link proves application. Where local supplements are required, verify that the required local adapter was automatically loaded. Where supplements are required, the Orchestrator must consult the private supplement registry in the required automatically loaded local adapter on every applicable entry, even a direct qualified read. Resolve the pair from that registry by exact qualified shared name and local supplement path, and read both definitions and the relevant references once before work. A bare local entry must invoke the shared entry first without a loop; it cannot stand in for that entry.
2. Use a fresh session for a new objective. On explicit resume, recover the current objective and recheck effective profile, pinned revision, loaded instructions and scope. Repeat source verification after any late hook or change that can affect the instructions; if it cannot be checked before work, stop. Follow [current instructions per objective](../../skills/development-orchestration/SKILL.md#current-instructions-per-objective) for stable guidance across deferred reads, handoffs and both assigned roles. Verify that the Developer and Verifier apply the relevant permitted constraints without exposing the profile. Apply the [update and continuation gate](../../skills/development-orchestration/SKILL.md#updating-guidance) before adopting any new guidance, including when continuing the same objective.
3. If separately authorized, exercise the [router switch gate](../../docs/migration.md#router-plugin-switch-gate) in isolation. Test exact profile-local category paths and headings, reparse rejection and the stale same-name negative. Prove the router's resolution separately; a skill visible through Hermes external directories does not prove router availability.

## Evidence

Keep local records of the effective profile and session, selected revision, relevant roots, winning and shadowed paths, byte comparisons, disabled/locked state, automatic loading and actual application. For router work, record route/path and heading observations, the rejection cases and rollback evidence separately. This does not authorize changes to configuration, identity or automatic learning; keep those local. One authorized writer acts; no nested delegation or implicit reviewer. An independent Verifier reports `PASS`, `FAIL` or `BLOCKED`; the Orchestrator decides, and publication requires separate authorization.

## Failure and recovery

If a same-name stale project copy wins over the approved external copy, stop before the objective prompt or suspend work if a late hook exposed the mismatch. Distinguish it with the resolved path and byte mismatch, even if the name and lock match. Separately, a translated heading or a route through a reparse point must be rejected by the router; capture the exact heading or path boundary and the rejection, not a Hermes discovery result. Reconcile the approved local binding and recheck before any authorized resume. Where supplements are required, stop the affected step if the required local adapter or supplement is missing, or if the registry or applicable mapping is missing or ambiguous. A missing reference or different winning bytes also blocks the affected step; do not fall back. Changes to a protected local adapter require a separate explicit Owner unlock; do not accept integration until the required sources and application are verified. Unresolved selection or missing required proof is `BLOCKED`.

## Rollback

Deselect the objective's local binding and, only if separately authorized and changed, restore the prior local mapping and activation behavior. Verify the restored resolution and loaded state; do not edit core, migrate state or enable another binding automatically.
