"""Offline checks for the adapter documentation, not the behavior of any host."""
import ast
from pathlib import Path
import re
import stat
import unittest
from urllib.parse import unquote, urlsplit

from test_core import HEADING, INLINE_LINK, PRIVATE_PATTERNS

ROOT = Path(__file__).resolve().parents[1]
ADAPTERS = ROOT / 'adapters'
INDEX = 'adapters/README.md'
CONTRACTS = {
    'hermes': 'Hermes',
    'oh-my-pi': 'Oh My Pi',
    'codex': 'Codex CLI',
    'grok-cli': 'Grok CLI',
    'obsidian': 'Obsidian',
}
SECTIONS = ('Source responsibility', 'Preflight', 'Execution procedure', 'Evidence',
            'Failure and recovery', 'Rollback')
ORCHESTRATION = 'skills/development-orchestration'
CORRECTIONS = f'{ORCHESTRATION}/references/workspaces-and-corrections.md'
ASSIGNMENT = f'{ORCHESTRATION}/templates/work-assignment.md'
CANDIDATE = 'skills/code-review/references/evidence-and-baselines.md'
TRACKING = 'skills/objective-tracking'
REQUIRED_LINKS = {
    'hermes': {'docs/configuration.md', 'docs/migration.md#router-plugin-switch-gate',
               f'{ORCHESTRATION}/SKILL.md#current-instructions-per-objective'},
    'oh-my-pi': {ASSIGNMENT, CORRECTIONS, CANDIDATE, 'scripts/harness/omp_result.py'},
    'codex': {f'{ORCHESTRATION}/references/core.md', 'skills/code-review/SKILL.md', CANDIDATE},
    'grok-cli': {ASSIGNMENT, CORRECTIONS, 'skills/functional-testing/references/execution.md'},
    'obsidian': {f'{TRACKING}/SKILL.md', f'{TRACKING}/references/handoff-and-evidence.md'},
}
HERMES_REGISTRY = 'private supplement registry in the required automatically loaded local adapter'
GUARDS = {
    'hermes': {'Preflight': ('trusted project > local profile > `skills.create_dir` > `skills.external_dirs`',),
               'Execution procedure': ('skills.auto_load', 'even a direct qualified read', HERMES_REGISTRY),
               'Failure and recovery': ('same-name', 'reparse point',
                                        'registry or applicable mapping is missing or ambiguous')},
    'oh-my-pi': {'Execution procedure': ('--service-tier none',),
                 'Evidence': ('serviceTier', 'agent_end', 'stopReason')},
    'codex': {'Preflight': ('ephemeral', 'packet-only', 'read-only', 'untracked'),
              'Evidence': ('turn.completed',)},
    'grok-cli': {'Preflight': ('`payAsYouGo.mode` is `disabled`',),
                 'Evidence': ('end.modelUsage', 'primaryModelId'),
                 'Failure and recovery': ('UUID', 'assertion')},
}
TRACKING_FIELDS = ('Field', 'Objective', 'Status', 'Writer', 'Permissions', 'Pending decisions',
                   'Exact candidate and evidence', 'Next safe action and budget')
HOST_MODULES = {'adapters', 'hermes', 'hermes_agent', 'omp', 'oh_my_pi', 'codex', 'codex_cli',
                'grok', 'grok_cli', 'obsidian'}


def link_values(body):
    prose = re.sub(r'(?ms)^(```|~~~)[^\n]*\n.*?^\1[ \t]*$', '', body)
    return INLINE_LINK.findall(prose)


class AdapterTest(unittest.TestCase):
    def plain_path(self, path):
        self.assertTrue(path.exists(), f'missing {path.relative_to(ROOT)}')
        info = path.lstat()
        self.assertFalse(path.is_symlink() or
                         getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                         f'not an ordinary path: {path.relative_to(ROOT)}')
        return info.st_mode

    def readme(self, relative):
        path = ROOT / relative
        mode = self.plain_path(path)
        self.assertTrue(stat.S_ISREG(mode), relative)
        self.assertFalse(mode & 0o111, f'executable README: {relative}')
        body = path.read_text(encoding='utf-8')
        self.assertTrue(body.startswith('# '), f'expected plain Markdown, not discovery metadata: {relative}')
        return body

    def targets(self, relative, body):
        targets = set()
        for raw in link_values(body):
            dest = urlsplit(raw)
            path = unquote(dest.path)
            self.assertFalse(dest.scheme or dest.netloc or dest.query or '\\' in path or ':' in path,
                             f'not a local relative link: {raw}')
            self.assertFalse(path.startswith('/'), f'absolute link: {raw}')
            file = ROOT / relative
            target = (file.parent / path if path else file).resolve()
            self.assertTrue(target.is_relative_to(ROOT), f'link escapes repository: {raw}')
            self.assertTrue(target.is_file(), f'missing link target: {raw}')
            link = target.relative_to(ROOT).as_posix()
            if dest.fragment:
                fragment = unquote(dest.fragment)
                headings = HEADING.findall(target.read_text(encoding='utf-8'))
                slugs = {re.sub(r'[^\w -]', '', heading.lower()).replace(' ', '-') for heading in headings}
                self.assertIn(fragment, slugs, f'missing link heading: {raw}')
                link += '#' + fragment
            targets.add(link)
        return targets

    def sections(self, body):
        _, *parts = re.split(r'^## ([^\n]+)\n', body, flags=re.M)
        for name in SECTIONS:
            self.assertEqual(parts[::2].count(name), 1, f'expected one {name} section')
        return dict(zip(parts[::2], parts[1::2]))

    def check_guards(self, host, sections):
        for section, literals in GUARDS.get(host, {}).items():
            for literal in literals:
                self.assertIn(literal, sections[section], f'{host}: missing {literal} guard in {section}')

    def test_exact_docs_only_layout(self):
        self.assertTrue(stat.S_ISDIR(self.plain_path(ADAPTERS)))
        self.assertEqual({'README.md', *CONTRACTS}, {path.name for path in ADAPTERS.iterdir()})
        for host in CONTRACTS:
            with self.subTest(host=host):
                directory = ADAPTERS / host
                self.assertTrue(stat.S_ISDIR(self.plain_path(directory)))
                self.assertEqual({'README.md'}, {path.name for path in directory.iterdir()})

    def test_index_is_opt_in_navigation_for_exactly_five_hosts(self):
        body = self.readme(INDEX)
        links = self.targets(INDEX, body)
        self.assertEqual({f'adapters/{host}/README.md' for host in CONTRACTS},
                         {link for link in links if link.startswith('adapters/')})
        for guard in ('explicit per objective', 'navigation only', 'outside discovery'):
            self.assertIn(guard, body)
        for source in ('README.md', 'docs/migration.md'):
            body = (ROOT / source).read_text(encoding='utf-8')
            self.assertIn(INDEX, self.targets(source, body))

    def test_contract_procedures_and_required_links(self):
        for host, title in CONTRACTS.items():
            with self.subTest(host=host):
                relative = f'adapters/{host}/README.md'
                body = self.readme(relative)
                self.assertEqual(f'# {title}', body.splitlines()[0])
                sections = self.sections(body)
                self.check_guards(host, sections)
                self.assertIn('BLOCKED', sections['Failure and recovery'])
                if host == 'obsidian':
                    fields = re.findall(r'^\| ([A-Z][^|]+?) \|', sections['Execution procedure'], re.M)
                    self.assertEqual(TRACKING_FIELDS, tuple(fields))
                self.assertEqual(set(), REQUIRED_LINKS[host] - self.targets(relative, body))

    def test_contracts_do_not_publish_local_data(self):
        for relative in (INDEX, *(f'adapters/{host}/README.md' for host in CONTRACTS)):
            with self.subTest(document=relative):
                for number, line in enumerate(self.readme(relative).splitlines(), 1):
                    for kind, pattern in PRIVATE_PATTERNS.items():
                        self.assertIsNone(re.search(pattern, line), f'{relative}:{number}: {kind}')

    def test_core_does_not_import_hosts_or_link_to_adapter_contracts(self):
        for directory in (ROOT / 'skills', ROOT / 'scripts/harness'):
            for path in directory.rglob('*.py'):
                for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
                    if isinstance(node, ast.Import):
                        modules = (alias.name for alias in node.names)
                    elif isinstance(node, ast.ImportFrom):
                        modules = (node.module,) if node.module else (alias.name for alias in node.names)
                    else:
                        continue
                    self.assertFalse({part for module in modules for part in module.split('.')} & HOST_MODULES,
                                     f'{path.relative_to(ROOT)}:{node.lineno}: host import from core')
            for path in directory.rglob('*.md'):
                for raw in link_values(path.read_text(encoding='utf-8')):
                    dest = urlsplit(raw)
                    if dest.path and not (dest.scheme or dest.netloc):
                        target = (path.parent / unquote(dest.path)).resolve()
                        self.assertFalse(target.is_relative_to(ADAPTERS),
                                         f'{path.relative_to(ROOT)}: core link to adapter: {raw}')

    def test_missing_standard_guard_is_detected_in_memory(self):
        body = self.readme('adapters/oh-my-pi/README.md')
        mutated = body.replace('--service-tier none', '--service-tier auto')
        with self.assertRaisesRegex(AssertionError, 'missing --service-tier none guard'):
            self.check_guards('oh-my-pi', self.sections(mutated))

    def test_generic_local_lookup_does_not_satisfy_hermes_registry_requirement(self):
        body = self.readme('adapters/hermes/README.md')
        sections = self.sections(body)
        self.check_guards('hermes', sections)
        sections['Execution procedure'] = sections['Execution procedure'].replace(
            HERMES_REGISTRY, 'local requirements')
        with self.assertRaisesRegex(AssertionError, 'missing private supplement registry'):
            self.check_guards('hermes', sections)

    def test_broken_shared_link_is_detected_in_memory(self):
        relative = 'adapters/hermes/README.md'
        body = self.readme(relative)
        mutated = body.replace('migration.md#router-plugin-switch-gate', 'migration.md#router-plugin-missing-gate')
        with self.assertRaisesRegex(AssertionError, 'missing link heading'):
            self.targets(relative, mutated)


if __name__ == '__main__':
    unittest.main()
