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
        self.assertTrue(p.stdout, p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result['status'], status, result)
        return result

    def evidence(self, status, *args, root=None, expected=ID):
        return self.invoke(status, 'verify_evidence.py', '--root', root or self.root,
                           '--record', 'report.md', '--current', '1', '--candidate', expected, *args)

    def test_reopen_then_substitute(self):
        seal = self.evidence('UNSEALED')['seal']
        legacy = dict(record='report.md', current=[1], candidate=[ID], files={
            name: hashlib.sha256((self.root / name).read_bytes()).hexdigest()
            for name in ('report.md', 'matrix.csv', 'a', 'b')
        })
        self.assertEqual(seal, hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest())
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
            result = self.evidence('UNSEALED' if link == 'b' else 'BLOCKED', '--require', 'kit.zip')
            if link == 'b':
                self.assertEqual(result['zip_links'], 2)
                self.evidence('PASS', '--expect', result['seal'], '--require', 'kit.zip')

    def exports(self):
        examples = HERE.parents[1] / 'skills' / 'technical-estimation' / 'templates'
        files = {name: (examples / name).read_bytes()
                 for name in ('estimate-technical.example.csv', 'estimate-summary.example.csv')}
        files['sales.csv'] = b'product,amount\nA,200\n'
        return files

    def test_declared_csv_attachments_reopen(self):
        files = self.exports()
        for name, data in files.items():
            (self.root / name).write_bytes(data)
        self.evidence('BLOCKED', '--require', 'sales.csv')
        roles = [arg for name in files for arg in ('--attachment', name)]
        digest = hashlib.sha256(files['sales.csv']).hexdigest()
        self.evidence('BLOCKED', '--attachment', 'sales.csv', '--sha256', ID, 'sales.csv')
        seal = self.evidence('UNSEALED', *roles, '--sha256', digest, 'sales.csv')['seal']
        self.evidence('PASS', *roles, '--sha256', digest, 'sales.csv', '--expect', seal)
        with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
            for name, data in files.items():
                z.writestr('exports/' + name, data)
        self.evidence('BLOCKED', '--require', 'kit.zip')
        roles = [('--zip-attachment', 'kit.zip', 'exports/' + name) for name in files]
        seal = self.evidence('UNSEALED', *(arg for role in roles for arg in role))['seal']
        self.evidence('PASS', *(arg for role in reversed(roles) for arg in role),
                      '--expect', seal, '--require', 'kit.zip')

    def test_csv_roles_bind_seal_and_do_not_relax_matrices(self):
        flags = ('--require', 'a', '--require', 'b')
        seal = self.evidence('UNSEALED', *flags)['seal']
        role = ('--attachment', 'matrix.csv')
        self.evidence('BLOCKED', *flags, *role, '--expect', seal)
        seal = self.evidence('UNSEALED', *flags, *role)['seal']
        self.evidence('BLOCKED', *flags, '--expect', seal)
        self.evidence('BLOCKED', *role, '--require', './matrix.csv')
        self.matrix.write_text('ID,Evidencia\n039,a;b\n053,b (fila 054)\n')
        self.evidence('BLOCKED', *flags, *role, '--expect', seal)

        role = ('--zip-attachment', 'kit.zip', 'nested/export.csv')
        (self.root / 'export.csv').write_text('account,amount\nA,200\n')
        with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
            z.write(self.root / 'export.csv', role[-1])
            z.writestr('nested/a', 'a')
        seal = self.evidence('UNSEALED', *role)['seal']
        for body in ('ID,Evidencia\n1,a', 'ID,Evidencia\n1,a\n1,a', 'ID,Evidencia\n1,absent',
                     '', 'broken header\n', 'ID,Evidencia\n1,"unclosed'):
            with self.subTest(matrix=body):
                with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
                    z.write(self.root / 'export.csv', role[-1])
                    z.writestr('nested/a', 'a')
                    z.writestr('nested/matrix.csv', body)
                if body == 'ID,Evidencia\n1,a':
                    self.evidence('UNSEALED', *role)
                    self.evidence('BLOCKED', *role, '--expect', seal)
                else:
                    self.evidence('BLOCKED', *role)

        with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
            z.writestr('nested/export.csv', 'ID,Evidencia\n1,a')
            z.writestr('nested/a', 'a')
        seal = self.evidence('UNSEALED', '--require', 'kit.zip')['seal']
        self.evidence('UNSEALED', *role)
        self.evidence('BLOCKED', *role, '--expect', seal)

    def test_attachment_paths_and_members_fail_closed(self):
        (self.root / 'export.csv').write_text('account,amount\nA,200\n')
        (self.base / 'outside').write_text('data')
        (self.root / 'escape.csv').symlink_to(self.base / 'outside')
        with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
            z.writestr('nested/export.csv', 'account,amount\nA,200\n')
            z.writestr('nested/empty.csv', '')
        cases = [
            ('--attachment', name) for name in ('absent.csv', 'escape.csv', './export.csv', '../export.csv', 'a')
        ] + [
            ('--zip-attachment', 'kit.zip', member)
            for member in ('nested/absent.csv', 'nested/empty.csv', 'nested/Export.csv',
                           'nested/./export.csv', '../nested/export.csv')
        ] + [
            ('--zip-attachment', name, 'nested/export.csv') for name in ('absent.zip', './kit.zip', 'export.csv')
        ]
        for args in cases:
            with self.subTest(args=args):
                self.evidence('BLOCKED', *args)
        for collision in ('NESTED/export.csv', '../escape.csv'):
            with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
                z.writestr('nested/export.csv', 'account,amount\nA,200\n')
                z.writestr(collision, 'data')
            self.evidence('BLOCKED', '--zip-attachment', 'kit.zip', 'nested/export.csv')

    def test_attachments_keep_size_candidate_and_link_checks(self):
        self.record.write_text(self.record.read_text().rstrip() + ' [export](export.csv)\n')
        export = self.root / 'export.csv'
        role = ('--attachment', 'export.csv')
        data = b'\xff' * (16 * 1024**2 + 1)
        export.write_bytes(data)
        self.evidence('BLOCKED', *role)
        export.write_bytes(b'\xff')  # Opaque content must not be decoded.
        self.evidence('UNSEALED', *role)
        zip_role = ('--zip-attachment', 'kit.zip', 'export.csv')
        with zipfile.ZipFile(self.root / 'kit.zip', 'w') as z:
            z.writestr('export.csv', b'\xff')
        self.evidence('UNSEALED', *role, *zip_role)
        for name, body in [('export.csv', data), ('id.json', json.dumps({'candidate': 'b' * 64})),
                           ('broken.md', '[missing](nowhere)')]:
            with self.subTest(member=name):
                with zipfile.ZipFile(self.root / 'kit.zip', 'w', zipfile.ZIP_DEFLATED) as z:
                    if name != 'export.csv':
                        z.writestr('export.csv', b'\xff')
                    z.writestr(name, body)
                self.evidence('BLOCKED', *role, *zip_role)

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
              code=0, supplied=True, checkout=None, response='r', compared=True,
              tier='t', actual=None, mutate=None):
        head = dict(type='session', id='fixture', cwd=str(self.root))
        message = dict(role='assistant', responseId='r', provider='p', model='m', serviceTier=actual or tier,
                       stopReason='stop', content=[dict(type='text', text=text)])
        interim = dict(message, responseId='i', stopReason='toolUse', content=[])
        events = [head, dict(type='message_end', message=interim),
                  dict(type='tool_execution_start', toolCallId='1', toolName='read', args={'path':'a'}),
                  dict(type='tool_execution_end', toolCallId='1', toolName='read', isError=failed),
                  dict(type='message_end', message=message)]
        if end:
            events.append(dict(type='agent_end', isTerminal=True))
        session = [head, dict(type='model_change', model='p/m'),
                   dict(type='thinking_level_change', thinkingLevel=effort),
                   dict(type='service_tier_change', serviceTier={'openai':tier}),
                   dict(type='message', message=interim.copy()),
                   dict(type='message', message=dict(message, responseId=response))]
        if mutate:
            mutate(events, session)
        for name, rows in [('events', events), ('session', session)]:
            (self.base / name).write_text(''.join(json.dumps(row)+'\n' for row in rows))
        (self.base / 'proof').write_text(json.dumps(dict(status='PASS', candidate=ID, compared=compared,
                                                         repo=str(checkout or self.root))))
        return self.invoke(status, 'omp_result.py', '--events', 'events', '--session', 'session',
                           '--exit-code', str(code), '--repo', self.root, '--read', self.root / 'a',
                           '--effort', 'high', '--model', 'p/m', '--tier', tier,
                           *(['--proof', 'proof', '--candidate', ID] if supplied else []))

    def test_finished_is_not_acceptance(self):
        self.phase('REVIEW_REQUIRED')

    def test_incomplete_or_mismatched(self):
        for kw in (dict(failed=True), dict(end=False), dict(text='**BLOCKED**'), dict(code=1),
                   dict(effort='low'), dict(supplied=False), dict(checkout=self.base),
                   dict(response='other'), dict(compared=False), dict(actual='priority')):
            with self.subTest(kw=kw):
                self.phase('BLOCKED', **kw)

    def test_phase_tools_are_complete_and_before_stop(self):
        def after_stop(events):
            events[2:5] = events[4:5] + events[2:4]

        for reason, change in {
            'duplicate pending': lambda e: e.insert(3, e[2].copy()),
            'unfinished': lambda e: e.pop(3),
            'stray end': lambda e: e.pop(2),
            'different tool': lambda e: e[3].update(toolName='other'),
            'malformed end': lambda e: e[3].update(isError='false'),
            'execution after final stop': after_stop,
            'new turn after final stop': lambda e: e.insert(-1, dict(type='turn_start')),
            'duplicate response': lambda e: e.insert(2, e[1]),
            'interrupted response': lambda e: e[1].update(message=dict(e[1]['message'], stopReason='error')),
            'nonterminal end': lambda e: e[-1].update(isTerminal=False),
            'mixed ends': lambda e: e.insert(-1, dict(type='agent_end', isTerminal=False)),
            'events after terminal end': lambda e: e.append(e[3]),
        }.items():
            with self.subTest(reason=reason):
                self.phase('BLOCKED', mutate=lambda e, _: change(e))

        def with_failed_test(events, _):
            events[4:4] = [
                dict(type='tool_execution_start', toolCallId='2', toolName='test', args={}),
                dict(type='tool_execution_end', toolCallId='2', toolName='test', isError=True),
            ]

        report = self.phase('REVIEW_REQUIRED', mutate=with_failed_test,
                            text='Failed tests before the fix: 1. Tests after: all pass.')
        self.assertEqual(report['tool_errors'], 1)
        self.assertEqual(report['candidate'], ID)

    def test_phase_session_responses_must_correlate(self):
        for fields in (
            dict(role='user'), dict(provider='other'), dict(model='other'),
            dict(serviceTier='priority'), dict(stopReason='toolUse'),
            dict(content=[dict(type='text', text='Different delivery')]),
        ):
            with self.subTest(fields=fields):
                self.phase('BLOCKED', mutate=lambda _, s: s[-1]['message'].update(fields))
        for reason, change in {
            'reordered': lambda s: s.reverse(),
            'duplicate': lambda s: s.append(s[-1]),
            'missing interim': lambda s: s.pop(0),
            'extra later response': lambda s: s.append(dict(type='message', message=dict(
                s[-1]['message'], responseId='later'))),
            'extra interleaved response': lambda s: s.insert(1, dict(type='message', message=dict(
                s[-1]['message'], responseId='interleaved'))),
        }.items():
            with self.subTest(reason=reason):
                def mutate(_, session):
                    responses = session[4:]
                    change(responses)
                    session[4:] = responses
                self.phase('BLOCKED', mutate=mutate)

        def with_history(_, session):
            session.insert(1, dict(type='message', message=dict(session[-1]['message'],
                                                                responseId='previous', serviceTier='other')))

        self.phase('REVIEW_REQUIRED', mutate=with_history)

    def test_phase_requires_explicit_settings_and_default_actual_tier(self):
        def null_setting(_, session):
            session[3]['serviceTier'] = None

        self.phase('REVIEW_REQUIRED', tier='default', mutate=null_setting)
        self.phase('BLOCKED', mutate=null_setting)
        self.phase('BLOCKED', tier='default', actual='priority', mutate=null_setting)
        for reason, change in {
            'no setting': lambda s: s.pop(3),
            'no field': lambda s: s[3].pop('serviceTier'),
            'empty mapping': lambda s: s[3].update(serviceTier={}),
            'no actual observed': lambda s: s[-1]['message'].pop('serviceTier'),
            'null actual': lambda s: s[-1]['message'].update(serviceTier=None),
            'priority setting': lambda s: s[3].update(serviceTier={'openai': 'priority'}),
            'no model': lambda s: s.pop(1),
            'no effort': lambda s: s.pop(2),
        }.items():
            with self.subTest(reason=reason):
                self.phase('BLOCKED', mutate=lambda _, s: change(s))

    def test_phase_title_before_session_header(self):
        title = dict(type='title', v=1, title='Synthetic phase', updatedAt=0, pad='')

        def with_title(_, session):
            session[3]['serviceTier'] = None
            session.insert(0, title)

        report = self.phase('REVIEW_REQUIRED', tier='default', mutate=with_title)
        self.assertEqual((report['tier'], report['candidate']), ('default', ID))
        self.phase('BLOCKED', tier='default', actual='priority', mutate=with_title)
        self.phase('BLOCKED', tier='default', supplied=False, mutate=with_title)

        for reason, change in {
            'title without header': lambda e, s: s.__setitem__(slice(1, None), []),
            'two leading titles': lambda e, s: s.insert(0, title),
            'setting before header': lambda e, s: s.insert(1, s.pop(2)),
            'message before header': lambda e, s: s.insert(1, s.pop()),
            'wrong session': lambda e, s: s.__setitem__(1, dict(s[1], id='other')),
            'wrong checkout': lambda e, s: s.__setitem__(1, dict(s[1], cwd=str(self.base))),
            'title in events preamble': lambda e, s: e.insert(0, title),
        }.items():
            with self.subTest(reason=reason):
                def mutate(events, session):
                    with_title(events, session)
                    change(events, session)
                self.phase('BLOCKED', tier='default', mutate=mutate)

    def test_explicit_negative_final_reports(self):
        for text in ('', '**BLOCKED**', 'BLOQUEADO: falta autorización', 'Resultado: BLOCKED',
                     'FAIL: missing proof', '**FAILED:** no delivery', 'Status: **BLOCKED**',
                     'BLOCKED pending owner permission', '**BLOCKED**.', 'BLOCKED - missing consent',
                     'Status: BLOCKED pending approval', 'FAIL - required case failed', 'FAIL.',
                     'BLOCKED\r\nAwaiting approval'):
            with self.subTest(text=text):
                self.phase('BLOCKED', text=text)


if __name__ == '__main__':
    unittest.main()
