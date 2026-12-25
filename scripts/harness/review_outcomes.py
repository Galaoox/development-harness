"""Optional exact coverage check for reviewer-owned evidence, not a test runner.

Keep prior obligations independent from the candidate and its report. Pin a
case for each obligation and read actual observations from primary results.
Run IDs must identify unique executions across attempts; case IDs must identify
actual records inside runs, not labels in a report. Use verified artifact and
candidate identities, not paths or names that can alias. This helper cannot
resolve those identities, establish provenance or judge product behavior.
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Outcome:
    criterion: str
    variant: str


@dataclass(frozen=True)
class Case:
    attempt: str
    run: str
    case: str
    artifact: str

    @property
    def locator(self) -> tuple[str, str]:
        return self.run, self.case


@dataclass(frozen=True)
class Observation:
    outcome: Outcome
    case: Case
    candidate: str
    status: str  # PASS, FAIL, or an explicit NOT RUN for a planned case


@dataclass(frozen=True)
class Review:
    status: str
    outcomes: dict[Outcome, str]
    problems: tuple[str, ...]


def _identities(*values: str) -> bool:
    return all(isinstance(v, str) and v and v == v.strip() for v in values)


def review(
    required: Iterable[Outcome],
    selected: Mapping[Outcome, Case],
    observed: Iterable[Observation],
    *,
    candidate: str,
) -> Review:
    """Match exact reviewer pins; keep partial results without granting acceptance.

    Supply verified observations that still apply to the candidate and prior
    requirements, not a history dump. The reviewer must establish applicability;
    a retry alone does not supersede evidence. Keep prior pins only while valid.

    Only an exact, unambiguous pin can establish PASS. FAIL for the same outcome,
    candidate and artifact wins across attempts. Without a pin, all well-formed
    observations for the outcome and candidate must identify a single artifact
    to support FAIL. Exact duplicates collapse; conflicting records at a failure
    locator block PASS but do not prove FAIL.
    """
    obligations = tuple(required)
    distinct = dict.fromkeys(obligations)
    problems = []
    if not obligations:
        problems.append('No required outcomes')
    if len(distinct) != len(obligations):
        problems.append('Duplicate required outcomes')
    if any(outcome not in distinct for outcome in selected):
        problems.append('Selection outside prior requirements')
    valid_candidate = _identities(candidate)
    if not valid_candidate:
        problems.append('Invalid candidate identity')

    by_locator = {}
    conflicts = set()
    failure_locators = {}
    for row in observed:
        locator = row.case.locator
        if by_locator.setdefault(locator, row) != row:
            conflicts.add(locator)
        if row.candidate == candidate and _identities(
            row.outcome.criterion, row.outcome.variant, row.case.attempt, *locator, row.case.artifact
        ):
            # Non-failing rows also identify artifacts when the pin is missing.
            artifacts = failure_locators.setdefault(row.outcome, {})
            failures = artifacts.setdefault(row.case.artifact, set())
            if row.status == 'FAIL':
                failures.add(locator)

    outcomes = {}
    for outcome in distinct:
        outcomes[outcome] = 'BLOCKED'
        case = selected.get(outcome)
        if not valid_candidate or not _identities(outcome.criterion, outcome.variant):
            continue
        artifacts = failure_locators.get(outcome, {})
        if case is None:
            if len(artifacts) != 1:
                continue
            failures = next(iter(artifacts.values()))
        elif _identities(case.attempt, *case.locator, case.artifact):
            failures = artifacts.get(case.artifact, set())
        else:
            continue
        if failures - conflicts:
            outcomes[outcome] = 'FAIL'
        elif case is not None:
            row = by_locator.get(case.locator)
            if (row is not None and case.locator not in conflicts and row.case == case
                    and row.outcome == outcome and row.candidate == candidate
                    and (row.status == 'NOT RUN' or (row.status == 'PASS' and not failures))):
                outcomes[outcome] = row.status

    if 'FAIL' in outcomes.values():
        status = 'FAIL'
    elif problems or any(value != 'PASS' for value in outcomes.values()):
        status = 'BLOCKED'
    else:
        status = 'PASS'
    return Review(status, outcomes, tuple(problems))
