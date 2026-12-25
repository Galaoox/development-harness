# Handoff and evidence

Read before transferring control, making a delivery notice, or closing an objective.

## Record and transfer

Read the current record and compare checkout, staged and raw state, approved source, processes and ownership. Update the seven current fields by name, append a separate historical event, then reread the saved state. Transfer independently verified candidate IDs and evidence locations, keeping the objective identity and pinned guidance source and revision distinct from the candidate. Do not transfer raw session state or secret data. Reconcile evidence against current scope, candidate and guidance; mark stale evidence inapplicable and refresh any required proof before relying on it. A migration matrix identifies each comparison, variant, setup, expected and observed result, and proof; a findings ledger retains the observed fact, hypothesis, origin, owner, status, impact and refuting check. Keep both in the approved durable local location. Capture authorized notice receipts against the verified record; never retry uncertain delivery without resolving its state.

## Closure check

1. Assemble a final local directory outside temporary trees. Record reviewed full SHA-256 candidate IDs as ordinary text on the current lines and use relative Markdown links there. Matrices are UTF-8 CSV with the unique columns `ID,Evidencia`; use unique row IDs and semicolon-separated local targets in the evidence cell, resolved from that document. Include every mandatory artifact using a current link or `--require`; prose path mentions do not count.
2. Use [verify_evidence.py](../../../scripts/harness/verify_evidence.py). From the repository root, substitute the approved delivery directory, relative record name, actual one-based lines in the saved record that contain current candidate and evidence information, independently retained IDs and mandatory file paths into the command below. Do not put illustrative links anywhere in the delivery record, even inside fenced code blocks: the frozen verifier scans record lines for links and can treat an example as an evidence target. Select only real current record lines with `--current`. Pass additional `--candidate` values after that flag, repeat `--require` per extra file, and repeat `--sha256 HASH FILE` to check separately known artifact hashes.

   ```sh
   python -B scripts/harness/verify_evidence.py --root "$delivery" --record "$record" --current "$decision_line" "$evidence_line" --candidate "$candidate" --require "$required_file"
   ```

3. The first clean result is `UNSEALED`, not `PASS`. Keep its seal outside the delivery. Reopen with identical arguments and append `--expect "$seal"`. Require `compared: true` and the exact retained seal. `WARNING` with a comparison only permits a review of historical links on unselected record lines; prove the warnings do not touch any mandatory or current evidence. `BLOCKED`, changed seals, or incomplete or unreviewed proof prevent closure.
4. Review primary observations and verdicts separately. This tool validates packaging, hashes, links and identities, not the truth, coverage or provenance of tests. Do not mistake a zero exit code without comparison, or a verified archive, for acceptance.
