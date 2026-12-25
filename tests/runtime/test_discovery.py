"""Exercise staged Hermes discovery and locks, not a real profile or manager."""

from importlib import import_module
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import ModuleType
import unittest


LAB = Path('/lab')
PROFILE = LAB / 'profile'
CONFIG = PROFILE / 'config.yaml'
USAGE = PROFILE / 'skill-usage.json'
LOCKED = 'code-review'
CANONICAL = set('''
    development-orchestration scope-validation planning-and-decisions objective-tracking
    software-engineering code-review test-driven-development systematic-debugging functional-testing
    business-rule-tracing cross-repository-contracts technical-estimation technical-documentation
    codebase-inspection git-operations
'''.split())
ADAPTERS = {'hermes', 'oh-my-pi', 'codex', 'grok-cli', 'obsidian'}


def load_user_config_raw_last_good():
    return json.loads(CONFIG.read_text(encoding='utf-8'))


def locked_skill_names(*, strict):
    if strict is not True:
        raise AssertionError('edit guard requested a non-strict lock inventory')
    return {LOCKED}


def install_dependency(name, **attributes):
    if name in sys.modules:
        raise AssertionError(f'{name} was imported before the synthetic dependency was installed')
    module = ModuleType(name)
    vars(module).update(attributes)
    sys.modules[name] = module
    unittest.addModuleCleanup(sys.modules.pop, name, None)


def setUpModule():
    global runtime_cwd, skill_utils, skill_lock, config_backend, hermes_yaml
    install_dependency('hermes_cli.config_effective',
                       load_user_config_raw_last_good=load_user_config_raw_last_good)
    install_dependency('tools.skill_usage', locked_skill_names=locked_skill_names, _usage_file=lambda: USAGE)
    runtime_cwd = import_module('agent.runtime_cwd')
    skill_utils = import_module('agent.skill_utils')  # Uses the staged hermes_constants.
    skill_lock = import_module('tools.skill_lock')
    config_backend = import_module('hermes_cli.config_backend')
    hermes_yaml = import_module('hermes_yaml')


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory(dir=LAB))
        root = Path(directory)
        self.project = root / 'project'
        self.project_skills = self.project / '.hermes' / 'skills'
        self.local = PROFILE / 'skills'
        self.create = root / 'create'
        self.external = root / 'external'
        self.project_skills.mkdir(parents=True)
        (self.project / '.git').mkdir()
        for skill_root in (self.local, self.create, self.external):
            skill_root.mkdir()
        self.addCleanup(shutil.rmtree, self.local)
        self.addCleanup(CONFIG.unlink, missing_ok=True)
        self.addCleanup(USAGE.unlink, missing_ok=True)
        runtime_cwd.set_session_cwd(str(self.project))
        self.addCleanup(runtime_cwd.set_session_cwd, str(LAB))

    def configure(self, *, trusted=False, external=None, create=None):
        config = {'skills': {
            'trusted_project_dirs': [str(self.project)] if trusted else [],
            'create_dir': str(self.create if create is None else create),
            'external_dirs': [str(path) for path in ([self.external] if external is None else external)],
        }}
        CONFIG.write_text(json.dumps(config), encoding='utf-8')

    def put(self, root, marker, *, name=LOCKED, category=None):
        directory = root / name if category is None else root / category / name
        directory.mkdir(parents=True)
        path = directory / 'SKILL.md'
        data = f'---\nname: {name}\ndescription: Synthetic discovery entry.\n---\n\n{marker}\n'.encode()
        path.write_bytes(data)
        return path, data

    def catalog(self, roots=None):
        records = []
        if roots is None:
            roots = skill_utils.get_skill_search_roots()
        for tier, root in roots:
            for path in skill_utils.iter_skill_index_files(root, 'SKILL.md'):
                metadata, _ = skill_utils.parse_frontmatter(path.read_text(encoding='utf-8'))
                records.append({'name': metadata['name'], 'tier': tier, 'root': root, 'path': path})
        return skill_utils.resolve_skill_catalog(records)

    def assert_winner(self, expected, shadowed):
        entries = self.catalog()
        self.assertEqual({expected[0]: 'unique', **{path: 'shadowed' for path, _ in shadowed}},
                         {Path(entry['path']): entry['status'] for entry in entries})
        self.assertEqual(1 + len(shadowed), len(entries))
        winner, = (entry for entry in entries if entry['status'] == 'unique')
        self.assertEqual(LOCKED, winner['load_name'])
        self.assertEqual(expected[1], Path(winner['path']).read_bytes())
        return winner

    def test_untrusted_then_trusted_project_and_local_create_external_fallback(self):
        project, local, create, external = [self.put(root, marker) for root, marker in (
            (self.project_skills, 'Stale project bytes.'), (self.local, 'Local bytes.'),
            (self.create, 'Create bytes.'), (self.external, 'Approved external bytes.'),
        )]
        self.configure()
        self.assertEqual([self.local, self.create, self.external],
                         [root for _, root in skill_utils.get_skill_search_roots()])
        self.assert_winner(local, [create, external])

        self.configure(trusted=True)
        self.assertEqual([self.project_skills, self.local, self.create, self.external],
                         [root for _, root in skill_utils.get_skill_search_roots()])
        winner = self.assert_winner(project, [local, create, external])
        self.assertNotEqual(external[1], Path(winner['path']).read_bytes())
        self.assertTrue(skill_lock.is_locked_skill(winner['load_name'], locked_names={LOCKED}))

        for removed, selected, remaining in ((project, local, [create, external]),
                                             (local, create, [external]), (create, external, [])):
            with self.subTest(fallback=selected[0]):
                removed[0].unlink()
                self.assert_winner(selected, remaining)

    def test_missing_and_duplicate_roots_do_not_duplicate_or_hide_candidates(self):
        self.assertFalse(config_backend.config_exists(CONFIG))
        self.assertIsNone(config_backend.config_cache_version_or_none(CONFIG))
        external = self.put(self.external, 'Only external bytes.')
        missing = self.external / 'absent'
        self.configure(create=self.local, external=[missing, self.external, self.local, self.external])
        self.assertTrue(config_backend.config_exists(CONFIG))
        self.assertIsNotNone(config_backend.config_cache_version_or_none(CONFIG))
        roots = [root for _, root in skill_utils.get_skill_search_roots()]
        self.assertEqual([self.local, self.external], [root for root in roots if root.exists()])
        self.assertEqual([], list(skill_utils.iter_skill_index_files(missing, 'SKILL.md')))
        self.assert_winner(external, [])

    def test_same_tier_name_is_ambiguous_but_qualified_aliases_distinguish_paths(self):
        self.configure()
        copies = {f'{category}/{LOCKED}': self.put(self.local, marker, category=category)
                  for category, marker in (('first', 'First alias bytes.'), ('second', 'Second alias bytes.'))}
        catalog = self.catalog()
        self.assertEqual(2, len(catalog))
        self.assertEqual({'ambiguous'}, {entry['status'] for entry in catalog})
        self.assertEqual(copies.keys(), {entry['load_name'] for entry in catalog})
        for entry in catalog:
            with self.subTest(alias=entry['load_name']):
                expected_path, expected_bytes = copies[entry['load_name']]
                relative = Path(entry['relative_path'])
                if relative.name == 'SKILL.md':
                    relative = relative.parent
                self.assertEqual(Path(entry['load_name']), relative)
                self.assertEqual(expected_path, Path(entry['path']))
                self.assertEqual(expected_bytes, Path(entry['path']).read_bytes())

    def test_canonical_entries_but_no_native_adapter_entries(self):
        skills = LAB / 'repo' / 'skills'
        adapters = LAB / 'repo' / 'adapters'
        self.assertEqual({f'{name}/README.md' for name in ADAPTERS},
                         {file.relative_to(adapters).as_posix() for file in adapters.rglob('*') if file.is_file()})
        self.configure(external=[skills, adapters])
        roots = skill_utils.get_skill_search_roots()
        self.assertIn(adapters, [root for _, root in roots])
        self.assertEqual([], list(skill_utils.iter_skill_index_files(adapters, 'SKILL.md')))
        entries = self.catalog(roots)
        self.assertEqual(len(CANONICAL), len(entries))
        self.assertEqual(CANONICAL, {entry['load_name'] for entry in entries})
        for entry in entries:
            name = entry['load_name']
            with self.subTest(skill=name):
                self.assertEqual('unique', entry['status'])
                path = Path(entry['path'])
                self.assertEqual(skills / name / 'SKILL.md', path)
                text = path.read_text(encoding='utf-8')
                header, _, _ = text.removeprefix('---\n').partition('\n---\n')
                metadata, body = skill_utils.parse_frontmatter(text)
                self.assertEqual(hermes_yaml.safe_load(header), metadata)
                self.assertEqual(name, metadata['name'])
                self.assertIn('## When to use', body)

    def test_disabled_filter_is_separate_from_selection_and_edit_lock(self):
        local = self.put(self.local, 'Selected local bytes.')
        external = self.put(self.external, 'Shadowed external bytes.')
        unlocked, _ = self.put(self.local, 'Unprotected local bytes.', name='git-operations')
        self.configure()
        USAGE.write_text('{}', encoding='utf-8')
        entries = self.catalog()
        winner, = (entry for entry in entries if entry['load_name'] == LOCKED and entry['status'] == 'unique')
        self.assertEqual(local[0], Path(winner['path']))
        self.assertEqual(local[1], Path(winner['path']).read_bytes())
        self.assertEqual('shadowed', next(entry['status'] for entry in entries if Path(entry['path']) == external[0]))
        self.assertFalse(skill_utils.is_disabled_entry(winner, set()))
        self.assertTrue(skill_utils.is_disabled_entry(winner, {LOCKED}))
        eligible = [entry['load_name'] for entry in entries
                    if entry['status'] == 'unique' and not skill_utils.is_disabled_entry(entry, {LOCKED})]
        self.assertEqual(['git-operations'], eligible)
        self.assertEqual([local[0]], [Path(entry['path']) for entry in self.catalog()
                                    if entry['status'] == 'unique' and entry['load_name'] == LOCKED])
        self.assertTrue(skill_lock.path_refusal([str(local[0])]))
        self.assertTrue(skill_lock.path_refusal([str(USAGE)]))
        self.assertFalse(skill_lock.is_locked_skill('git-operations', locked_names=set()))
        self.assertFalse(skill_lock.path_refusal([str(unlocked)]))
