"""Offline regressions. Synthetic files only; no model, commits or staging."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import verify_candidate as candidate

HERE = Path(__file__).resolve().parent
ID = 'a' * 64


class TestHarness(unittest.TestCase):
    def setUp(self):
        # Exercise the actual final-directory guard, not a disabled test version.
        tmp = tempfile.TemporaryDirectory(prefix='.delivery-test-', dir=Path.home())
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'delivery'
        self.root.mkdir()
        self.record = self.root / 'report.md'
        self.record.write_text(f'Candidate: {ID} [matrix](matrix.csv)\n')
        self.matrix = self.root / 'matrix.csv'
        self.matrix.write_text('ID,Evidencia\n039,a;b\n053,b (fila 053)\n')
        for f in ('a', 'b'):
            (self.root / f).write_text(f)

    def invoke(self, status, script, *args):
        p = subprocess.run([sys.executable, '-B', HERE / script, *args], cwd=self.base,
                           capture_output=True, text=True, timeout=12)
        self.assertEqual(p.returncode, 2 if status == 'BLOCKED' else 0, p.stderr + p.stdout)
        result = json.loads(p.stdout)
        self.assertEqual(result['status'], status, result)
        return result

    def evidence(self, status, *args, root=None, expected=ID):
        return self.invoke(status, 'verify_evidence.py', '--root', root or self.root,
                           '--record', 'report.md', '--current', '1', '--candidate', expected, *args)

    def test_reopen_then_substitute(self):
        seal = self.evidence('UNSEALED')['seal']
        other = self.root.rename(self.base / 'moved')
        self.evidence('PASS', '--expect', seal, root=other)
        (other / 'b').write_text('substitution')
        self.evidence('BLOCKED', '--expect', seal, root=other)

    def test_broken_secondary_deduplicated(self):
        (self.root / 'b').unlink()
        r = self.evidence('BLOCKED')
        self.assertEqual((r['matrix_rows_with_errors'], r['invalid_matrix_targets']), (2, 1))

    def test_wrong_candidate_or_missing_required(self):
        self.evidence('BLOCKED', expected='b' * 64)
        self.evidence('BLOCKED', '--require', 'missing')
        self.evidence('BLOCKED', '--sha256', ID, 'a')
        (self.root / 'bad.json').write_text(json.dumps({'candidate': 'b' * 64}))
        self.evidence('BLOCKED', '--require', 'bad.json')

    def test_noncurrent_warning(self):
        self.record.write_text(self.record.read_text() + '[old](lost)\n')
        self.evidence('WARNING', '--expect', self.evidence('UNSEALED')['seal'])

    def test_escape_and_temporary_root(self):
        outside = self.base / 'outside'
        outside.write_text('present')
        (self.root / 'out').symlink_to(outside)
        for ref in ('out', '../outside', 'scratch/log'):
            self.evidence('BLOCKED', '--require', ref)
        self.evidence('BLOCKED', root=shutil.copytree(self.root, self.base / 'scratch'))

    def test_csv_must_be_unambiguous(self):
        for body in ('', '1,a\n1,b', '3,a;', '4,a,b', '5,'):
            self.matrix.write_text('ID,Evidencia\n' + body)
            self.evidence('BLOCKED')

    def test_nested_zip_matrix(self):
        for link in ('b', 'absent'):
            with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
                z.writestr('proof/data.csv', 'ID,Evidencia\n1,a;' + link)
                z.writestr('proof/a', 'a')
                z.writestr('proof/b', 'b')
            self.evidence('UNSEALED' if link == 'b' else 'BLOCKED', '--require', 'kit.zip')

    def test_increment(self):
        info = dict(repo='r', git_dir='g', common_dir='g', branch='b', head='h', index='i', dirty={'a': ' M'})
        digest = hashlib.sha256(b'a').hexdigest()
        with patch.object(candidate, 'inventory', return_value=info) as inv:
            def take(*args, **kw):
                return candidate.snapshot(self.root, *args, **kw)
            with self.assertRaises(candidate.Blocked):
                take(['a'], [])
            with self.assertRaises(candidate.Blocked):
                take([], [], resume=[('a', ID)])
            base = take([], ['b'], resume=[('a', digest)])
            (self.root / 'a').write_text('changed')
            def compare():
                return candidate.changes(base, take(['a'], ['b'], base))
            self.assertEqual(set(compare()), {'a'})
            for diff in (dict(index='other'), dict(dirty={'a': ' M', 'c': '??'})):
                inv.return_value = dict(info, **diff)
                with self.assertRaises(candidate.Blocked):
                    compare()
            inv.return_value = info
            (self.root / 'b').write_text('changed')
            with self.assertRaises(candidate.Blocked):
                compare()

    def phase(self, status, *, failed=False, end=True, text='Delivered', effort='high',
              code=0, supplied=True, checkout=None, response='r', compared=True):
        head = dict(type='session', id='fixture', cwd=str(self.root))
        message = dict(role='assistant', responseId='r', provider='p', model='m', serviceTier='t',
                       stopReason='stop', content=[dict(type='text', text=text)])
        events = [head, dict(type='tool_execution_start', toolCallId='1', toolName='read', args={'path':'a'}),
                  dict(type='tool_execution_end', toolCallId='1', toolName='read', isError=failed),
                  dict(type='message_end', message=message)]
        if end:
            events.append(dict(type='agent_end', isTerminal=True))
        session = [head, dict(type='model_change', model='p/m'),
                   dict(type='thinking_level_change', thinkingLevel=effort),
                   dict(type='service_tier_change', serviceTier={'openai':'t'}),
                   dict(type='message', message=dict(message, responseId=response))]
        for name, rows in [('events', events), ('session', session)]:
            (self.base / name).write_text(''.join(json.dumps(row)+'\n' for row in rows))
        (self.base / 'proof').write_text(json.dumps(dict(status='PASS', candidate=ID, compared=compared,
                                                         repo=str(checkout or self.root))))
        return self.invoke(status, 'omp_result.py', '--events', 'events', '--session', 'session',
                           '--exit-code', str(code), '--repo', self.root, '--read', self.root / 'a',
                           '--effort', 'high', '--model', 'p/m', '--tier', 't',
                           *(['--proof', 'proof', '--candidate', ID] if supplied else []))

    def test_finished_is_not_acceptance(self):
        self.phase('REVIEW_REQUIRED')

    def test_incomplete_or_mismatched(self):
        for kw in (dict(failed=True), dict(end=False), dict(text='**BLOCKED**'), dict(code=1),
                   dict(effort='low'), dict(supplied=False), dict(checkout=self.base),
                   dict(response='other'), dict(compared=False)):
            with self.subTest(kw=kw):
                self.phase('BLOCKED', **kw)


if __name__ == '__main__':
    unittest.main()
