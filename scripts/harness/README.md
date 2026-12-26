# Harness scripts

The verification helpers read their inputs without modifying them. They support the [evidence and verdict rules](../../docs/architecture.md) and use the standard library; candidate checks also require local Git. They do not run product tests or grant acceptance or execution rights. The offline tests, by contrast, write and clean up synthetic fixtures.

- [verify_candidate.py](verify_candidate.py) captures an authorized Git baseline and compares the exact candidate before and after tests. Follow the [candidate workflow](../../skills/code-review/references/evidence-and-baselines.md).
- [verify_evidence.py](verify_evidence.py) checks current evidence links, hashes, candidate IDs and the independently retained delivery seal. In the [closure workflow](../../skills/objective-tracking/references/handoff-and-evidence.md), declare opaque CSVs with `--attachment CSV` or `--zip-attachment ZIP MEMBER`; undeclared CSVs remain strict matrices. Declarations are sealed with the bytes. Without roles, the seal format is unchanged.
- [review_outcomes.py](review_outcomes.py) optionally matches reviewer-pinned cases to primary observations. It cannot prove provenance or determine product behavior.
- [omp_result.py](omp_result.py) compares a finished phase's local events, matching session and real exit code. Use `--read` for required successful reads and `--tier` for the actual response tier; pass `--proof` with a fresh compared candidate verification and `--candidate` with the independently retained ID. A coherent delivery yields `REVIEW_REQUIRED`, never acceptance. It does not check billing, process ownership or actual test conclusions.
- [test_harness.py](test_harness.py) and [test_outcomes.py](test_outcomes.py) verify synthetic cases offline. Keep all six scripts in this directory.

## Offline checks

**Before running any test commands below**, prepare an authorized, isolated, writable synthetic home and a writable temporary directory for the test processes. Set the process home (`USERPROFILE` on Windows or `HOME` on POSIX) and the temporary directory used by Python (for example, `TMPDIR`) to those locations only for the tests. Keep both away from the checkout and live profiles, configuration, data, and evidence. The test home must be outside any path component named `scratch`, `tmp`, or `temp` because it holds the synthetic delivery proof.

The offline suites can create, move, link, and delete synthetic fixtures under the configured test home and temporary directory. Use locations where those operations are authorized; do not run the tests without isolation.

From this directory:

```sh
python -B -m unittest -v test_harness test_outcomes
python -B -m doctest -v verify_candidate.py verify_evidence.py
```

From the repository root, run the [core inventory and contract tests](../../tests/test_core.py):

```sh
python -B -m unittest discover -s tests -p test_core.py -v
```

From the [estimation scripts directory](../../skills/technical-estimation/scripts/test_validate_estimates.py), run `python -B -m unittest -v test_validate_estimates`. The [paired delivery guide](../../skills/technical-estimation/references/paired-delivery.md) gives the separate command to validate the bundled synthetic CSVs. These checks do not cover router resolution, authorized live sessions, adapters, or runtime parity.
