"""Offline checks of the portable core's consumer-facing contract."""
from collections import Counter
from pathlib import Path, PurePosixPath
import re
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = {
    'development-orchestration': 'core scope migrations-and-improvements workspaces-and-corrections',
    'scope-validation': 'boundaries',
    'planning-and-decisions': 'decision-cases',
    'objective-tracking': 'handoff-and-evidence',
    'software-engineering': 'contracts design-and-readability testing-strategy',
    'code-review': 'evidence-and-baselines specialized-review',
    'test-driven-development': 'database-regressions http-deadline-tests',
    'systematic-debugging': 'failure-boundaries',
    'functional-testing': 'execution',
    'business-rule-tracing': 'rule-source rule-cases integration-flows',
    'cross-repository-contracts': 'reconciliation ui-and-ordering',
    'technical-estimation': 'methodology paired-delivery',
    'technical-documentation': 'review-checklist',
    'codebase-inspection': 'performance-audit',
    'git-operations': 'isolated-index',
}
CREDITS = {'code-review': ('obra/superpowers', 'MorAlekss'),
           'test-driven-development': ('obra/superpowers',),
           'systematic-debugging': ('obra/superpowers',)}
EXTRAS = {
    'development-orchestration': ['templates/work-assignment.md'],
    'functional-testing': ['templates/functional-note.md'],
    'technical-estimation': ['scripts/test_validate_estimates.py', 'scripts/validate_estimates.py',
                             'templates/estimate-technical.example.csv', 'templates/estimate-summary.example.csv'],
    'technical-documentation': ['templates/project-api-worker.md', 'templates/rule-functional-flow.md'],
}
SHARED = set('omp_result.py review_outcomes.py test_harness.py test_outcomes.py '
             'verify_candidate.py verify_evidence.py'.split())
LICENSE_DOCS = {'LICENSE', 'THIRD_PARTY_NOTICES.md'}
DOCS = LICENSE_DOCS | {
    'README.md', 'CHANGELOG.md', 'skills/README.md', 'scripts/harness/README.md',
    'docs/architecture.md', 'docs/configuration.md', 'docs/installation.md', 'docs/migration.md',
    'docs/objective-bindings.md',
}
REACHABLE_DOCS = DOCS - {'CHANGELOG.md'} | {'adapters/README.md', 'specializations/README.md'}
ENTRY_PATH = {name: f'skills/{name}/SKILL.md' for name in ENTRIES}
RESOURCE_PATHS = {
    name: {f'skills/{name}/references/{ref}.md' for ref in refs.split()}
    | {f'skills/{name}/{extra}' for extra in EXTRAS.get(name, [])}
    for name, refs in ENTRIES.items()
}
SHARED_PATHS = {f'scripts/harness/{name}' for name in SHARED}
CORE_PATHS = set(ENTRY_PATH.values()) | set().union(*RESOURCE_PATHS.values()) | SHARED_PATHS
KEBAB = r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*'
INLINE_LINK = re.compile(r'(?<!!)\[[^\]\n]+\]\(([^\s)]+)\)')
HEADING = re.compile(r'^#{1,6} (.+?)\s*$', re.M)
FRONTMATTER = re.compile(
    rf'---\nname: (?P<name>{KEBAB})\ndescription: (?P<description>[^\n]+)\n'
    r'version: (?P<version>[0-9]+\.[0-9]+\.[0-9]+)\nauthor: (?P<author>[^\n]+)\n'
    r'license: (?P<license>[^\n]+)\nplatforms: \[linux, macos, windows\]\n'
    rf'metadata:\n  hermes:\n    tags: \[(?P<tags>{KEBAB}(?:, {KEBAB})*)\]\n'
    rf'    related_skills: \[(?P<related>{KEBAB}(?:, {KEBAB})*)\]\n---\n')
REQUIRED_HEADINGS = {
    ENTRY_PATH['development-orchestration']: ('Current instructions per objective', 'Decisions and ownership'),
    'skills/development-orchestration/references/migrations-and-improvements.md': ('Continuous investigation and review',),
    ENTRY_PATH['planning-and-decisions']: ('Impact of decisions on the plan',),
    ENTRY_PATH['objective-tracking']: ('Resume before asking',),
    ENTRY_PATH['software-engineering']: ('Five levels of investigation', 'Critical investigation per objective',
                                        'Execution model and alternatives'),
    ENTRY_PATH['code-review']: ('Selection sufficiency',),
}
CONSUMER_GUIDES = {
    'skills/code-review/references/evidence-and-baselines.md':
        ('capture', '--allow', '--baseline-id', '--expect', 'unborn'),
    'skills/objective-tracking/references/handoff-and-evidence.md':
        ('--root', '--record', '--current', '--candidate', '--expect', 'ID,Evidencia', 'UNSEALED', 'WARNING', 'BLOCKED'),
    'skills/technical-estimation/references/paired-delivery.md':
        ('Titulo;Descripcion;Estimacion', 'UTF-8 BOM', '--reserve-percent', '--no-reserve'),
    'docs/migration.md': ('11 mappings', '8 protections', 'reparse point', 'rollback'),
    'docs/installation.md': ('separate authorization',),
}
# Reject categories of local data rather than putting private values in the suite.
PRIVATE_PATTERNS = {
    'absolute drive or UNC path': r'''(?i)(?<![\w])[a-z]:[\\/][^\s`"']|[\\]{2}[A-Za-z0-9.-]+[\\/]''',
    'home or deployment path': r'(?<![\w/])/(?:Users|home|mnt|opt|var|srv|etc)/[^\s]+',
    'account email': r'(?i)\b[\w.%+-]+@[\w.-]+\.[a-z]{2,}\b',
    'credential marker': r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_|sk-[a-zA-Z0-9]{4})[a-zA-Z0-9_-]{16,}',
    'remote or internal URL': r'(?i)\b(?:https?|ssh|sftp)://(?!example\.(?:com|org|net)(?:[/\s]|$))[^\s]+',
}


def text(relative):
    return (ROOT / relative).read_text(encoding='utf-8')


def links(relative):
    body = re.sub(r'(?ms)^(```|~~~)[^\n]*\n.*?^\1[ \t]*$', '', text(relative))
    return INLINE_LINK.findall(body)


class CoreTest(unittest.TestCase):
    def test_exact_inventory_and_script_placement(self):
        expected = CORE_PATHS | {
            'skills/README.md', 'scripts/harness/README.md', 'tests/test_core.py', 'tests/test_adapters.py',
            'tests/test_objective_bindings.py', 'tests/runtime/isolation.py', 'tests/runtime/test_discovery.py',
            'tests/runtime/test_revisions.py', 'tests/runtime/test_router.py',
            'tests/test_router_bridge.py', 'tests/runtime/router_integration.py',
        }
        actual = {p.relative_to(ROOT).as_posix() for directory in ('skills', 'scripts/harness', 'tests')
                  for p in (ROOT / directory).rglob('*') if p.is_file()}
        self.assertEqual(expected, actual)

    def test_native_frontmatter_and_skill_references(self):
        self.assertTrue(all((ROOT / path).is_file() for path in ENTRY_PATH.values()), 'native entries missing')
        for name, path in ENTRY_PATH.items():
            with self.subTest(skill=name):
                raw = (ROOT / path).read_bytes()
                self.assertTrue(raw.startswith(b'---'), 'frontmatter must start at byte zero')
                body = text(path)
                match = FRONTMATTER.match(body)
                self.assertIsNotNone(match, 'unsupported native frontmatter')
                fields = match.groupdict()
                self.assertEqual(name, fields['name'])
                self.assertRegex(fields['description'], r'^[A-Z][^.!?]{1,58}\.$')
                self.assertLessEqual(len(fields['description']), 60)
                self.assertEqual(fields['license'], 'MIT')
                for author in ('Project contributors', 'Hermes Agent', *CREDITS.get(name, ())):
                    self.assertIn(author, fields['author'].split(', '))
                related = fields['related'].split(', ')
                self.assertEqual(len(set(related)), len(related))
                self.assertFalse(set(related) - (ENTRIES.keys() - {name}))
                self.assertTrue({ENTRY_PATH[peer] for peer in related} <= self.targets(path))
                for heading in ('When to use', 'Procedure', 'Pitfalls', 'Verification'):
                    self.assertIn(heading, HEADING.findall(body[match.end():]))

    def targets(self, relative):
        targets = set()
        for raw in links(relative):
            dest = urlsplit(raw)
            self.assertFalse(dest.scheme or dest.netloc or dest.query, (relative, raw))
            path = PurePosixPath(unquote(dest.path))
            self.assertFalse(path.is_absolute() or '\\' in str(path), (relative, raw))
            file = ROOT / relative if not dest.path else (ROOT / relative).parent / path
            real = file.resolve()
            self.assertTrue(real.is_relative_to(ROOT), (relative, raw))
            self.assertTrue(real.is_file(), (relative, raw))
            if dest.fragment:
                slug = lambda value: re.sub(r'[^\w -]', '', value.lower()).replace(' ', '-')
                self.assertIn(unquote(dest.fragment), {slug(h) for h in HEADING.findall(text(real))}, (relative, raw))
            targets.add(real.relative_to(ROOT).as_posix())
        return targets

    def test_mit_license_and_upstream_notices(self):
        title, copyright_line, terms = text('LICENSE').split('\n\n', 2)
        self.assertEqual('MIT License', title)
        self.assertEqual('Copyright (c) 2026 Development Harness contributors', copyright_line)
        self.assertTrue(terms.startswith('Permission is hereby granted, free of charge, '))
        self.assertIn('The above copyright notice and this permission notice shall be included in all\n', terms)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,', terms)
        notices = text('THIRD_PARTY_NOTICES.md')
        for holder in ('2025 Nous Research', '2025 Jesse Vincent'):
            with self.subTest(holder=holder):
                self.assertIn(f'MIT License\n\nCopyright (c) {holder}\n\n{terms}', notices)

    def test_public_discovery_and_local_links(self):
        self.assertEqual(set(ENTRY_PATH.values()), self.targets('skills/README.md') & set(ENTRY_PATH.values()))
        self.assertEqual(set(), LICENSE_DOCS - set(links('README.md')))
        markdown = {p for p in CORE_PATHS | DOCS if p.endswith('.md')}
        for path in sorted(markdown):
            with self.subTest(document=path):
                self.targets(path)
        visited = set()
        todo = ['README.md']
        while todo:
            path = todo.pop()
            if path not in visited:
                visited.add(path)
                if path in markdown | REACHABLE_DOCS:
                    todo.extend(self.targets(path) - visited)
        self.assertFalse((CORE_PATHS | DOCS) - visited)

    def test_each_skill_exposes_its_resources_and_shared_consumers(self):
        self.assertTrue(all((ROOT / path).is_file() for path in ENTRY_PATH.values()), 'native entries missing')
        for name, path in ENTRY_PATH.items():
            with self.subTest(skill=name):
                self.assertFalse(RESOURCE_PATHS[name] - self.targets(path))
        self.assertEqual(SHARED_PATHS, self.targets('scripts/harness/README.md') & SHARED_PATHS)
        self.assertIn('scripts/harness/verify_candidate.py',
                      self.targets('skills/code-review/references/evidence-and-baselines.md'))
        self.assertIn('scripts/harness/verify_evidence.py',
                      self.targets('skills/objective-tracking/references/handoff-and-evidence.md'))

    def test_exact_gate_headings_and_machine_interfaces(self):
        self.assertTrue(all((ROOT / path).is_file() for path in REQUIRED_HEADINGS), 'migration targets missing')
        for path, required in REQUIRED_HEADINGS.items():
            with self.subTest(path=path):
                headings = Counter(HEADING.findall(text(path)))
                self.assertEqual([1] * len(required), [headings[h] for h in required])
        for path, markers in CONSUMER_GUIDES.items():
            with self.subTest(path=path):
                body = text(path)
                for marker in markers:
                    self.assertIn(marker, body)

    def test_direct_qualified_entry_requires_local_registry(self):
        body = text(ENTRY_PATH['development-orchestration'])
        instructions = body.split('## Current instructions per objective', 1)[1]
        instructions = instructions.split('### Updating guidance', 1)[0]
        gate = (r'including a direct qualified read\. Where local supplements are required, '
                r'verify that the required local adapter was loaded at startup and '
                r'consult its private supplement registry\..*'
                r'stop the affected step if the registry or applicable mapping is missing or ambiguous')
        self.assertRegex(instructions, gate)
        generic_lookup = instructions.replace('consult its private supplement registry', 'check local requirements')
        self.assertNotRegex(generic_lookup, gate)

    def test_guidance_update_does_not_authorize_continuation(self):
        body = text(ENTRY_PATH['development-orchestration'])
        _, heading, rest = body.partition('### Updating guidance\n')
        self.assertTrue(heading, 'the core needs an explicit guidance update gate')
        update = rest.split('\n## ', 1)[0]
        self.assertRegex(update, r'(?s)Only the Owner may request.*Close the prior assignment.*'
                                r'clean index and worktree.*fast-forward only.*verify.*'
                                r'An update is not permission to execute.*'
                                r'Owner must explicitly request continuation in a fresh chat.*'
                                r'reconcile.*stale evidence.*revoked scope')

    def test_acceptance_does_not_extend_a_standing_git_grant(self):
        body = text(ENTRY_PATH['git-operations'])
        procedure = body.split('## Procedure', 1)[1].split('## Pitfalls', 1)[0]
        self.assertRegex(procedure, r'(?s)Default to deny.*existing explicit Owner standing grant.*'
                                   r'technical acceptance.*exact reviewed path/hunk manifest.*'
                                   r'disjoint changes.*Acceptance alone grants nothing.*'
                                   r'does not cover.*isolated index.*require specific authorization')

    def test_portable_content_does_not_publish_local_data(self):
        for path in sorted(CORE_PATHS | DOCS):
            if not (ROOT / path).is_file():
                continue  # Inventory reports missing files without obscuring baseline privacy checks.
            for line_no, line in enumerate(text(path).splitlines(), 1):
                for kind, pattern in PRIVATE_PATTERNS.items():
                    self.assertFalse(re.search(pattern, line), f'{path}:{line_no}: {kind}')


if __name__ == '__main__':
    unittest.main()
