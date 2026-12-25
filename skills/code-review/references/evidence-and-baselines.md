# Evidence and baselines

Read before reviewing planned Git changes, pinning an execution candidate, transferring between checkouts, or adjudicating incomplete observations.

## Candidate identity

Use [verify_candidate.py](../../../scripts/harness/verify_candidate.py) for each trusted, idle checkout before any planned Git modifications and around testing. From the harness repository, with authorized values and proof storage outside the checkout under review:

```sh
python -B scripts/harness/verify_candidate.py capture --repo "$checkout" --allow "$owned_file" --protect "$protected_file" > "$baseline"
python -B scripts/harness/verify_candidate.py verify --repo "$checkout" --baseline "$baseline" --baseline-id "$baseline_id"
python -B scripts/harness/verify_candidate.py verify --repo "$checkout" --baseline "$baseline" --baseline-id "$baseline_id" --expect "$candidate"
```

1. Repeat `--allow` per exact editable path and `--protect` per additional protected file where applicable. Use `--resume PATH APPROVED_SHA256` only for an explicitly approved dirty regular file at independently verified bytes. Inventory staged, unstaged and untracked work and review applicable ignored or external effects separately. Capture before writing; require `status: PASS` and retain the baseline ID independently of the baseline file.
2. After writing and before tests, run the first verify and retain its full candidate ID independently. Review the complete change set; raw worktree bytes, index entries and status are separate pieces of evidence. Use actual status and staged content as well as raw fingerprints. Capture is not a history of transient changes, a full identity of ignored state, or immunity from an untrusted checkout.
3. Run authorized tests with recorded effective inputs, exact cases, independent observations and exit codes. Run the second verify with `--expect` afterward; require `status: PASS`, `compared: true` and the same candidate. If it changed, investigate, re-pin only after authorized reconciliation, and rerun affected tests. Repeat the capture and comparison for a receiving checkout; never reuse one checkout's ID for another.
4. The helper needs a supported checkout with HEAD; unsupported states, including an unborn checkout, need separate explicit, agreed evidence of index, status, raw paths and starting state. Do not fabricate an identity. If no authorized equivalent exists, the identity gate is blocked.

## Outcome mapping

[review_outcomes.py](../../../scripts/harness/review_outcomes.py) is optional and does not run tests or establish provenance. Define required criterion and variant pairs from the prior agreement, independently of the candidate and author. Pin distinct, reviewer-verified case locators from primary results: attempt, unique run ID, actual case ID (including parameter identity) and verified artifact identity. Map only applicable observations to the current candidate. A duplicate observation cannot cover two outcomes; conflicting records cannot prove PASS. Keep still-applicable prior proof across retries; don't pass stale or unrelated observations. Proven current FAIL on the relevant artifact wins across attempts; when there is no pin, ambiguous artifacts cannot prove failure. `NOT RUN` records a missing execution, not acceptance. Review required independence and actual assertions separately.
