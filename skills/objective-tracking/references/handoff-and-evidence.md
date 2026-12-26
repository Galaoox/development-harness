# Handoff and evidence

Read before transferring control, making a delivery notice, or closing an objective.

## Record and transfer

Reconcile the verified current record with checkout, staged and raw state, pinned guidance, ownership and processes. Transfer independently pinned candidate IDs, evidence locations and applicable criteria, not raw session or secret data. Mark stale evidence inapplicable and refresh required proof. Record notice receipts against the verified state; reconcile uncertain delivery before retrying.

In durable local storage keep the migration matrix (comparison, variant, setup, expected and observed result, proof) and findings ledger (fact, hypothesis, origin, owner, status, impact, refuting check).

## Closure check

1. Freeze a closure record and its evidence in a final local directory outside temporary trees; do not seal the mutable tracking note. From independent review, retain the required artifacts, variants, proof and full SHA-256 candidate IDs. Write the reviewed IDs as ordinary text and use relative Markdown links on the real current lines. Prose path mentions do not count. Do not include illustrative links, even in fences: the verifier scans record lines for links.
2. Run [verify_evidence.py](../../../scripts/harness/verify_evidence.py) from the repository root. Pass the actual one-based current lines, independently retained IDs and mandatory files. Repeat `--require FILE` for extra mandatory files and `--sha256 HASH FILE` for separately known hashes.

   ```sh
   python -B scripts/harness/verify_evidence.py --root "$delivery" --record "$record" --current "$decision_line" "$evidence_line" --candidate "$candidate" --require "$required_file"
   ```

   CSVs are strict UTF-8 matrices by default, including inside ZIP: unique `ID,Evidencia` columns and row IDs, with semicolon-separated local targets relative to the matrix. For reviewed opaque CSVs (such as an estimate pair or a business export), repeat `--attachment CSV` for standalone files or `--zip-attachment ZIP MEMBER` for exact archive/member pairs. Use canonical paths with `/`, relative to the delivery root and, for members, the archive root. Each declaration requires that artifact. Don't also pass `--require` for a standalone CSV attachment: that requires a matrix. You may link it or supply its hash with `--sha256`; use `--require` for the archive itself when needed. No role is inferred from CSV content.
3. The first clean result is `UNSEALED`. Retain its seal outside the delivery and reopen with identical arguments plus `--expect "$seal"`. Require `compared: true` and the exact seal. A compared `WARNING` is for unselected historical links only; confirm they touch no mandatory or current evidence. `BLOCKED`, a changed seal or incomplete proof prevents closure.
4. Review primary observations and the verdict separately. Packaging, hashes, links and identities do not establish test truth, coverage or provenance. Neither a zero exit without comparison nor a verified archive is acceptance.
