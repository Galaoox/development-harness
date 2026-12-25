# Testing strategy

Read when selecting checks, reviewing reported test results, or measuring a change.

Write each required outcome as an input, caller, branch, expected observation and what would refute it. Pin the actual run, case and parameter, loaded artifact and exact candidate. Confirm selection by inspecting test identities and the real call path; duplicate names or casing are not independent proof. Use fixtures that reach the consuming boundary and assert visible consequences and missing side effects, including downstream state. Use barriers or controllable clocks for adverse order and deadline cases, and reset isolated state before a retry on the same identity.

For a performance claim, first check behavioral equivalence, scope and amount of completed work. Compare the same input distribution, active dependencies/subscriptions, concurrency, resource bounds and measurement method; separate startup/cold from warm runs, then collect comparable repeated measurements of actual work. Use a small controlled experiment before any agreed end-to-end measurement and document noise, changed conditions and confidence limits. Do not infer runtime parity from a test count or omit slower failure or retry paths from an applicable claim.

Run only approved commands and variants. Record whether missing coverage is not applicable, deferred, or required and blocked. Re-run affected checks on transfer or after material change; keep prior proof only for unchanged inputs and conditions.
