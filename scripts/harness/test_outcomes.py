"""Offline acceptance regressions; run with python -B scripts/harness/test_outcomes.py."""
from dataclasses import replace
import unittest

from review_outcomes import Case, Observation, Outcome, review


A = Outcome('delivery', 'normal')
B = Outcome('delivery', 'retry')
CANDIDATE = 'candidate-1'
FIRST = Case('attempt-1', 'run-1', 'case-a', 'loaded-image-1')
SECOND = replace(FIRST, case='case-b')
SELECTION = {A: FIRST, B: SECOND}
GOOD_A = Observation(A, FIRST, CANDIDATE, 'PASS')
GOOD_B = Observation(B, SECOND, CANDIDATE, 'PASS')


class OutcomesTest(unittest.TestCase):
    def check(self, expected, per_outcome, required, selected, *observations):
        result = review(required, selected, observations, candidate=CANDIDATE)
        self.assertEqual(expected, result.status, result)
        self.assertEqual(per_outcome, result.outcomes, result)

    def test_same_evidence_different_prior_agreements(self):
        self.check('PASS', {A: 'PASS'}, [A], {A: FIRST}, GOOD_A)
        self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], {A: FIRST}, GOOD_A)
        self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], SELECTION, GOOD_A)

    def test_genuine_cases_and_alternative_solution(self):
        self.check('PASS', {A: 'PASS', B: 'PASS'}, [A, B], SELECTION, GOOD_A, GOOD_B)
        # An alternative implementation is judged against the same obligations,
        # using the reviewer-pinned identities for its real checks.
        alternative = 'candidate-alt'
        alt_cases = {outcome: replace(case, attempt='alt-attempt', run='alt-run', artifact='alt-image')
                     for outcome, case in SELECTION.items()}
        result = review([A, B], alt_cases, [
            Observation(outcome, case, alternative, 'PASS') for outcome, case in alt_cases.items()
        ], candidate=alternative)
        self.assertEqual(('PASS', {A: 'PASS', B: 'PASS'}), (result.status, result.outcomes))

    def test_swapped_case_references_and_wrong_criterion(self):
        self.check('BLOCKED', {A: 'BLOCKED', B: 'BLOCKED'}, [A, B],
                   {A: SECOND, B: FIRST}, GOOD_A, GOOD_B)
        self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], SELECTION,
                   GOOD_A, replace(GOOD_B, outcome=replace(B, criterion='different-rule')))

    def test_alias_with_changed_attempt_artifact_or_variant(self):
        alias = replace(FIRST, attempt='attempt-2', artifact='alias-image')
        self.check('BLOCKED', {A: 'BLOCKED', B: 'BLOCKED'}, [A, B], {A: FIRST, B: alias},
                   GOOD_A, replace(GOOD_B, case=alias))
        self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], {A: FIRST, B: alias}, GOOD_A)
        self.check('BLOCKED', {A: 'BLOCKED', B: 'BLOCKED'}, [A, B], SELECTION,
                   GOOD_A, replace(GOOD_A, outcome=B))

    def test_stale_and_wrong_identity_components(self):
        for stale in (replace(GOOD_B, candidate='candidate-0'),
                      *(replace(GOOD_B, case=replace(SECOND, **{key: 'other'}))
                        for key in ('attempt', 'run', 'case', 'artifact'))):
            with self.subTest(stale=stale):
                self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], SELECTION, GOOD_A, stale)

    def test_not_run_failure_and_missing_evidence_are_distinct(self):
        self.check('BLOCKED', {A: 'PASS', B: 'NOT RUN'}, [A, B], SELECTION,
                   GOOD_A, replace(GOOD_B, status='NOT RUN'))
        self.check('FAIL', {A: 'BLOCKED', B: 'FAIL'}, [A, B], SELECTION,
                   replace(GOOD_B, status='FAIL'))
        self.check('FAIL', {A: 'PASS', B: 'FAIL'}, [A, B], SELECTION,
                   GOOD_A, replace(GOOD_B, status='FAIL'))
        self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], SELECTION,
                   GOOD_A, replace(GOOD_B, status='SKIP'))

    def test_separate_current_failure_overrides_selected_pass(self):
        for case in (SECOND, replace(SECOND, run='run-2')):
            failed = replace(GOOD_A, case=case, status='FAIL')
            for observations in ((GOOD_A, failed), (failed, GOOD_A, failed)):
                with self.subTest(case=case, observations=observations):
                    self.check('FAIL', {A: 'FAIL'}, [A], {A: FIRST}, *observations)

    def test_separate_stale_or_unrelated_failures_do_not_override(self):
        failed = replace(GOOD_A, case=SECOND, status='FAIL')
        for unrelated in (replace(failed, candidate='candidate-0'),
                          replace(failed, outcome=B),
                          replace(failed, outcome=replace(A, criterion='other-rule')),
                          replace(failed, case=replace(SECOND, artifact='other-image')),
                          replace(failed, case=replace(SECOND, case=''))):
            with self.subTest(unrelated=unrelated):
                self.check('PASS', {A: 'PASS'}, [A], {A: FIRST}, GOOD_A, unrelated)
        earlier = replace(failed, case=replace(SECOND, attempt='attempt-0', run='run-0'))
        for observations in ((earlier, GOOD_A), (GOOD_A, earlier)):
            self.check('FAIL', {A: 'FAIL'}, [A], {A: FIRST}, *observations)
        self.check('BLOCKED', {A: 'BLOCKED'}, [A], {A: FIRST},
                   replace(failed, status='PASS'))

    def test_missing_pin_does_not_hide_current_failure_or_grant_pass(self):
        failed = replace(GOOD_A, status='FAIL')
        self.check('FAIL', {A: 'FAIL'}, [A], {}, failed)
        self.check('FAIL', {A: 'FAIL', B: 'PASS'}, [A, B], {B: SECOND}, failed, GOOD_B)
        self.check('BLOCKED', {A: 'BLOCKED'}, [A], {}, GOOD_A)
        self.check('BLOCKED', {A: 'BLOCKED'}, [A], {}, replace(GOOD_A, status='NOT RUN'))
        for field in ('attempt', 'run', 'case', 'artifact'):
            invalid = replace(failed, case=replace(FIRST, **{field: ''}))
            with self.subTest(field=field):
                self.check('BLOCKED', {A: 'BLOCKED'}, [A], {}, invalid)

    def test_missing_pin_cannot_resolve_multiple_artifacts(self):
        failed = replace(GOOD_A, status='FAIL')
        for status in ('PASS', 'FAIL', 'NOT RUN'):
            other = replace(GOOD_A, case=replace(SECOND, artifact='other-image'), status=status)
            with self.subTest(status=status):
                self.check('BLOCKED', {A: 'BLOCKED'}, [A], {}, failed, other)

    def test_separate_conflicting_failure_blocks_but_does_not_prove_failure(self):
        for case in (SECOND, replace(SECOND, attempt='attempt-0', run='run-0')):
            failed = replace(GOOD_A, case=case, status='FAIL')
            genuine = replace(failed, case=replace(case, case='case-c'))
            for contradiction in (replace(failed, status='PASS'),
                                  replace(failed, candidate='candidate-0')):
                for observations in ((contradiction, failed), (failed, contradiction)):
                    for selected in ({A: FIRST}, {}):
                        with self.subTest(observations=observations, selected=selected):
                            self.check('BLOCKED', {A: 'BLOCKED'}, [A], selected,
                                       GOOD_A, *observations)
                            self.check('FAIL', {A: 'FAIL'}, [A], selected,
                                       GOOD_A, *observations, genuine)

    def test_resume_preserves_only_exact_evidence(self):
        resumed = replace(SECOND, attempt='attempt-2', run='run-2')
        selected = {A: FIRST, B: resumed}
        self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], selected, GOOD_A, GOOD_B)
        self.check('PASS', {A: 'PASS', B: 'PASS'}, [A, B], selected,
                   GOOD_A, GOOD_A, GOOD_B, replace(GOOD_B, case=resumed))
        result = review([A, B], selected, [GOOD_A, replace(GOOD_B, case=resumed)],
                        candidate='candidate-2')
        self.assertEqual(('BLOCKED', {A: 'BLOCKED', B: 'BLOCKED'}),
                         (result.status, result.outcomes))

    def test_rejects_conflicting_results_and_vacuous_acceptance(self):
        conflict = replace(GOOD_B, status='FAIL')
        for observations in ((GOOD_A, GOOD_B, conflict), (conflict, GOOD_B, GOOD_A)):
            self.check('BLOCKED', {A: 'PASS', B: 'BLOCKED'}, [A, B], SELECTION, *observations)
        self.check('BLOCKED', {}, [], {})
        self.check('BLOCKED', {A: 'BLOCKED'}, [A], {A: FIRST})
        self.check('BLOCKED', {A: 'PASS'}, [A, A], {A: FIRST}, GOOD_A)
        self.check('BLOCKED', {A: 'PASS'}, [A], SELECTION, GOOD_A, GOOD_B)


if __name__ == '__main__':
    unittest.main()
