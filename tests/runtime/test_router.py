"""Exercise the staged router reader directly, without bindings or prompts."""

from pathlib import Path
import tempfile
import unittest


LAB = Path('/lab')
SKILL = 'development-orchestration'
CATEGORY = 'lab-category'
TITLE = 'Current instructions per objective'
PORTABLE = LAB / 'repo' / 'skills' / SKILL


def setUpModule():
    global Source, section_text
    from router.knowledge import Source, section_text


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory(dir=LAB)))
        self.category_path = self.home / 'skills' / CATEGORY
        self.skill_dir = self.category_path / SKILL
        self.skill_dir.mkdir(parents=True)
        self.skill_path = self.skill_dir / 'SKILL.md'
        self.skill_path.write_bytes((PORTABLE / 'SKILL.md').read_bytes())
        self.portable_text = (PORTABLE / 'SKILL.md').read_text(encoding='utf-8')

    def source(self, *, category=CATEGORY, reference=None):
        return Source(skill=SKILL, reference=reference, section=None, category=category)

    def expected_section(self, title=TITLE):
        _, heading, rest = self.portable_text.partition(f'\n## {TITLE}\n')
        content, end, _ = rest.partition('\n## Procedure\n')
        self.assertTrue(heading and end and content.strip(), 'portable section fixture is missing')
        return f'## {title}\n{content}'.strip('\n')

    def test_exact_profile_category_and_portable_section(self):
        text = self.source().read(self.home)
        self.assertEqual(self.portable_text, text)
        self.assertEqual(self.expected_section(), section_text(text, TITLE).strip('\n'))
        with self.assertRaises(FileNotFoundError):
            self.source(category='wrong-category').read(self.home)

    def test_changed_and_duplicate_heading_do_not_select_an_inexact_section(self):
        replacement = 'Revised instructions per objective'
        changed = self.portable_text.replace(f'\n## {TITLE}\n', f'\n## {replacement}\n', 1)
        self.skill_path.write_text(changed, encoding='utf-8')
        text = self.source().read(self.home)
        self.assertEqual(changed, text)
        self.assertEqual('', section_text(text, TITLE))
        self.assertEqual(self.expected_section(replacement), section_text(text, replacement).strip('\n'))

        ambiguous = f'{self.portable_text.rstrip()}\n\n## {TITLE}\n\nA second section.\n'
        self.skill_path.write_text(ambiguous, encoding='utf-8')
        text = self.source().read(self.home)
        self.assertEqual(ambiguous, text)
        self.assertEqual('', section_text(text, TITLE))

    def test_existing_reference_reads_but_missing_reference_does_not_fall_back(self):
        source = self.source(reference='references/core.md')
        reference = self.skill_dir / 'references' / 'core.md'
        reference.parent.mkdir()
        portable_reference = PORTABLE / 'references' / reference.name
        reference.write_bytes(portable_reference.read_bytes())
        self.assertEqual(portable_reference.read_text(encoding='utf-8'), source.read(self.home))
        reference.unlink()
        with self.assertRaises(FileNotFoundError):
            source.read(self.home)
        self.assertEqual(self.portable_text, self.source().read(self.home))

    def test_rejects_symlink_to_same_readable_bytes_in_profile(self):
        source = self.source()
        self.assertEqual(self.portable_text, source.read(self.home))
        target = self.skill_dir / 'ordinary.md'
        self.skill_path.rename(target)
        self.skill_path.symlink_to(target.name)
        self.assertEqual(self.portable_text, self.skill_path.read_text(encoding='utf-8'))
        with self.assertRaisesRegex(ValueError, '^non-static source$'):
            source.read(self.home)

    def test_rejects_symlinked_category_even_with_real_skill_file(self):
        source = self.source()
        self.assertEqual(self.portable_text, source.read(self.home))
        ordinary = self.category_path.with_name('ordinary-category')
        self.category_path.rename(ordinary)
        self.category_path.symlink_to(ordinary.name, target_is_directory=True)
        self.assertEqual(self.portable_text, self.skill_path.read_text(encoding='utf-8'))
        with self.assertRaisesRegex(ValueError, '^non-static source$'):
            source.read(self.home)
