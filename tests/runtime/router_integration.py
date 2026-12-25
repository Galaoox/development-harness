"""Explicit offline integration: python -I -B -X utf8 router_integration.py ROUTER_CHECKOUT."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from threading import Barrier, Event
import unittest
from unittest.mock import patch
from uuid import uuid4


class Desktop:
    def __init__(self):
        self.hooks = {}
        self.commands = {}

    def session_surface(self):
        return 'desktop'

    def turn_origin(self):
        return None

    def turn_client(self):
        return {'kind': 'desktop', 'name': 'synthetic'}

    def register_hook(self, name, hook):
        self.hooks[name] = hook

    def register_command(self, name, command, **_):
        self.commands[name] = command


@contextmanager
def paused_at(callback):
    """Install a bounded rendezvous, then resume the original code after the state change."""
    reached, release = Barrier(2), Barrier(2)

    def blocked(*args, **kwargs):
        reached.wait(2)
        release.wait(2)
        return callback(*args, **kwargs)

    with ThreadPoolExecutor(1) as pool:
        yield blocked, pool, reached, release


def load_router(checkout):
    name = 'synthetic_router_' + uuid4().hex
    spec = spec_from_file_location(name, checkout / '__init__.py', submodule_search_locations=[str(checkout)])
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def suite(checkout):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    try:
        from test_router_bridge import EXPECTED, HANDOFF, MIGRATION, SESSION, TURN, PinFixture, expected_body, ob, release
    finally:
        sys.path.pop(0)

    class RouterIntegration(PinFixture):
        def setUp(self):
            super().setUp()
            self.profile = self.temp / 'profile'
            self.profile.mkdir()
            state = self.profile / 'hermes-skill-router'
            state.mkdir()
            self.ledger = state / 'pilot.sqlite3'
            self.local = '## Selection sufficiency\n\nSynthetic local substitute.'
            skill = self.profile / 'skills' / 'code-review'
            skill.mkdir(parents=True)
            (skill / 'SKILL.md').write_text(self.local, encoding='utf-8')
            (state / 'allowlist.json').write_text(json.dumps({'verification': {
                'enabled': True, 'trusted': True, 'skill': 'code-review', 'section': 'Selection sufficiency',
            }}), encoding='utf-8')
            self.requests = []
            self.areas = list(EXPECTED)
            self.transport = self.classify
            self.router = load_router(checkout)
            name = self.router.__name__
            self.addCleanup(lambda: [sys.modules.pop(key) for key in tuple(sys.modules)
                                     if key == name or key.startswith(name + '.')])
            self.pilot = sys.modules[name + '.pilot']
            provider = self.router.Provider
            self.router.get_hermes_home = lambda: self.profile
            self.router.Provider = lambda *_a, **_kw: provider(lambda *args: self.transport(*args), timeout=2)
            self.desktop = Desktop()
            self.router.register(self.desktop, resolver=self.bridge)
            self.assertIn('Encendido', self.control('on'))

        def control(self, action, session_id=SESSION):
            return self.desktop.commands['skill-router'](action, session_id=session_id, source='desktop')

        def classify(self, _route, request, _deadline):
            self.requests.append(json.loads(request['input']))
            text = json.dumps({'intent': 'prepare', 'transition': 'stay', 'stage': 'verification',
                               'areas': self.areas, 'uncertain': False})
            return iter(({'type': 'response.output_text.done', 'text': text},
                         {'type': 'response.completed', 'response': {
                             'status': 'completed', 'usage': {}, 'output': [
                                 {'type': 'message', 'role': 'assistant', 'status': 'completed',
                                  'content': [{'type': 'output_text', 'text': text}]},
                             ],
                         }}))

        def rows(self, sql):
            with closing(sqlite3.connect(self.ledger)) as db:
                return db.execute(sql).fetchall()

        def offer(self, ticket, *, session_id=SESSION, turn_id=TURN, history=()):
            message = 'Synthetic user message: same text on every generation.'
            row = {'role': 'user', 'message_uid': 'reused-message', 'content': message,
                   'turn_id': turn_id, 'session_id': session_id}
            return self.desktop.hooks['pre_llm_call'](
                routing_ticket=ticket, session_id=session_id, turn_id=turn_id, parent_session_id=None,
                conversation_history=[*history, row], user_message=message)

        def include(self, ticket, body, *, session_id=SESSION, turn_id=TURN):
            return self.desktop.hooks['pre_api_request'](routing_ticket=ticket, session_id=session_id,
                                                        turn_id=turn_id, system_prompt=body)

        def proof(self, ticket, path=MIGRATION, call_id='reused-tool'):
            return self.bridge.attest_read(ticket, session_id=SESSION, turn_id=TURN, tool_call_id=call_id,
                                           path=path)

        def read(self, ticket, proof=None, *, data=None, call_id='reused-tool', session_id=SESSION, turn_id=TURN,
                 skill='development-orchestration', ref='references/migrations-and-improvements.md', **signals):
            content = (self.snapshot_a.files[MIGRATION] if data is None else data).decode()
            return self.desktop.hooks['post_tool_call'](
                routing_ticket=ticket, read_provenance=proof, session_id=session_id, turn_id=turn_id,
                tool_call_id=call_id, tool_name='skill_view', status='ok', args={'name': skill, 'file_path': ref},
                result={'success': True, 'name': skill, 'file': ref, 'content': content}, **signals)

        def assert_release(self, label, context):
            expected = []
            for area, (path, title) in EXPECTED.items():
                location = path + (f' · sección «{title}»' if title else '')
                expected.append(f'[{area}] {location}\n{expected_body(label, area, title)}')
            self.assertEqual('\n\n'.join(expected), context.split('\n\n', 1)[1])
            self.assertLess(len(context), 10_000)

        def test_approved_routes_selection_and_rollback_with_default_still_available(self):
            binding_a = self.enroll()
            execution_a, a = self.resume(binding_a)
            text_a = self.offer(a)['context']
            self.assert_release('A', text_a)
            self.include(a, text_a)
            self.read(a, self.proof(a))
            self.assertEqual([(1, 1, 11)], self.rows('SELECT min(offered), min(included), count(*) FROM guidance'))
            self.assertEqual([(1,)], self.rows('SELECT recommended FROM reads'))
            self.store.suspend(execution_a, self.anchor)

            self.select(self.revision_b)
            # Selecting B cannot silently change a durable A pin.
            with self.assertRaises(ob.BindingError):
                self.resume(binding_a, self.snapshot_b)
            execution_a, a2 = self.resume(binding_a)
            self.assert_release('A', self.offer(a2)['context'])
            self.store.suspend(execution_a, self.anchor)
            b_binding = self.enroll(self.revision_b, self.snapshot_b)
            execution_b, b = self.resume(b_binding, self.snapshot_b)
            text_b = self.offer(b)['context']
            self.assert_release('B', text_b)
            self.include(b, text_a)
            self.read(b, self.proof(b), data=self.snapshot_a.files[MIGRATION])
            self.assertEqual([(11,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([(1,)], self.rows('SELECT count(*) FROM reads'))
            self.include(b, text_b)
            self.read(b, self.proof(b), data=self.snapshot_b.files[MIGRATION])
            self.assertEqual([(22,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([(2,)], self.rows('SELECT count(*) FROM reads'))
            self.store.suspend(execution_b, self.anchor)

            self.select(self.revision_a)
            restored = self.enroll()
            self.assertNotEqual(restored, binding_a)
            _, rolled_back = self.resume(restored)
            self.assertEqual(text_a, self.offer(rolled_back)['context'])
            self.assertEqual([{'stage': 'unknown', 'areas': None}] * 4,
                             [request['previous_hints'] for request in self.requests])
            self.assertEqual([], self.rows('SELECT * FROM active_hint'))
            db = self.ledger.read_bytes()
            for phrase in (b'Synthetic A: migration.', b'Synthetic B: migration.', b'Synthetic user message:'):
                self.assertNotIn(phrase, db)

            # Roll back resolver registration separately, retaining the existing ledger.
            self.assertIn('Apagado', self.control('off'))
            self.router.register(self.desktop)
            self.assertIn('Encendido', self.control('on'))
            self.assertIn(self.local, self.offer(None)['context'])
            self.assertEqual([(5,)], self.rows('SELECT count(*) FROM attempts'))

        def test_bad_callback_identity_local_substitution_and_document_read(self):
            _, ticket = self.resume(self.enroll())
            for bad_ticket, session_id, turn_id in (
                (None, SESSION, TURN), (object(), SESSION, TURN), (ticket, 'wrong-session', TURN),
                (ticket, SESSION, 'wrong-turn'),
            ):
                self.assertIsNone(self.offer(bad_ticket, session_id=session_id, turn_id=turn_id))
            self.assertEqual([], self.requests)
            self.assertEqual([], self.rows('SELECT * FROM attempts'))
            text = self.offer(ticket, history=[{'role': 'assistant', 'content': 'Synthetic previous reply.'}])['context']
            self.assert_release('A', text)
            self.assertNotIn('previous_reply', self.requests[0])
            self.include(None, text)
            self.include(ticket, text, turn_id='wrong-turn')
            self.include(ticket, self.local)
            self.read(ticket)
            self.read(ticket, self.proof(ticket, call_id='other-tool'))
            self.read(ticket, self.proof(ticket), cancelled=True)
            self.read(ticket, self.proof(ticket), data=expected_body('A', 'migration', EXPECTED['migration'][1]).encode())
            with self.assertRaises(ob.BindingError):
                self.proof(ticket, HANDOFF)
            self.read(ticket, data=self.snapshot_a.files[HANDOFF], skill='oh-my-pi', ref='README.md')
            self.assertEqual([(0,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([], self.rows('SELECT * FROM reads'))
            self.include(ticket, text)
            self.read(ticket, self.proof(ticket))
            self.assertEqual([(11,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([(1,)], self.rows('SELECT recommended FROM reads'))

        def test_missing_and_duplicate_headings_do_not_become_local_or_native_reads(self):
            for index, document in enumerate(('## Replaced\n\nWrong body.',
                                              '## Selection sufficiency\nFirst.\n## Selection sufficiency\nSecond.'), 1):
                with self.subTest(document=document):
                    path = EXPECTED['verification'][0]
                    revision, snapshot = release(self.scope, f'{index:040x}', 'unavailable',
                                                 replace_file=(path, document))
                    self.select(revision, approved=(revision,))
                    _, ticket = self.resume(self.enroll(revision, snapshot), snapshot)
                    self.areas = ['verification']
                    self.assertIsNone(self.offer(ticket))
                    self.read(ticket, self.proof(ticket, path), skill='code-review', ref=None,
                              data=snapshot.files[path])
                    self.assertEqual([], self.rows('SELECT * FROM reads'))
            self.assertEqual([('missing', 0, 0)] * 2, self.rows('SELECT state, offered, included FROM guidance'))

        def test_shared_native_read_requires_every_mapped_heading(self):
            self.areas = ['verification']  # Neither shared file is recommended.
            for index, sibling in enumerate(('scope', 'concurrency'), 1):
                path, title = EXPECTED[sibling]
                intact = self.snapshot_a.files[path].decode().replace('\r\n', '\n')
                section = expected_body('A', sibling, title) + '\n\n'
                self.assertIn(section, intact)
                skill = path.split('/')[1]
                cases = (
                    ('missing', intact.replace(section, '', 1), []),
                    ('duplicate', intact + section, []),
                    ('intact', intact, [(0,)]),
                )
                for variant, (case, text, expected_reads) in enumerate(cases, 1):
                    with self.subTest(skill=skill, case=case):
                        commit = f'{index * 10 + variant:040x}'
                        revision, snapshot = release(self.scope, commit, 'A', replace_file=(path, text))
                        self.select(revision, approved=(revision,))
                        _, ticket = self.resume(self.enroll(revision, snapshot), snapshot)
                        self.assertIn('[verification]', self.offer(ticket)['context'])
                        before = self.rows('SELECT recommended FROM reads ORDER BY rowid')
                        self.read(ticket, self.proof(ticket, path), skill=skill, ref=None, data=snapshot.files[path])
                        self.assertEqual(before + expected_reads,
                                         self.rows('SELECT recommended FROM reads ORDER BY rowid'))

        def test_same_ids_text_and_bytes_after_resume_do_not_reuse_observations(self):
            binding = self.enroll()
            execution, old = self.resume(binding)
            first = self.offer(old)['context']
            old_proof = self.proof(old)
            self.read(old, old_proof)
            self.store.suspend(execution, self.anchor)
            fresh_execution, fresh = self.resume(binding)
            self.assertEqual((execution.session, execution.turn), (fresh_execution.session, fresh_execution.turn))
            self.include(fresh, first)  # No attempt in this generation yet.
            self.read(fresh, self.proof(fresh))
            self.assertEqual([(0,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([(1,)], self.rows('SELECT count(*) FROM reads'))
            self.assertIsNone(self.offer(old))
            self.assertEqual(first, self.offer(fresh, history=[{'role': 'assistant', 'content': first}])['context'])
            self.include(old, first)
            self.read(old, old_proof)
            self.read(fresh, old_proof)
            self.assertEqual([(0,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([(1,)], self.rows('SELECT count(*) FROM reads'))
            self.include(fresh, first)
            self.read(fresh, self.proof(fresh))
            self.assertEqual([(0,), (11,)], self.rows('SELECT sum(included) FROM guidance GROUP BY uid ORDER BY min(rowid)'))
            self.assertEqual([(2,)], self.rows('SELECT count(DISTINCT uid) FROM reads'))

        def test_resume_while_classifier_waits_neither_blocks_owner_nor_delivers_old_result(self):
            binding = self.enroll()
            execution, old = self.resume(binding)
            with paused_at(self.classify) as (blocked, pool, reached, release_wait):
                self.transport = blocked
                pending = pool.submit(self.offer, old)
                reached.wait(2)
                try:
                    self.store.suspend(execution, self.anchor)
                    _, fresh = self.resume(binding)
                finally:
                    release_wait.wait(2)
                self.assertIsNone(pending.result(2))
            self.assertEqual([], self.rows('SELECT * FROM classifications'))
            self.assertEqual([], self.rows('SELECT * FROM guidance'))
            self.transport = self.classify
            self.assert_release('A', self.offer(fresh)['context'])

        def test_revocation_after_context_preparation_prevents_delivery_and_recording(self):
            _, ticket = self.resume(self.enroll())
            with paused_at(self.pilot.Ledger.finish) as (blocked, pool, reached, release_wait):
                with patch.object(self.pilot.Ledger, 'finish', blocked):
                    pending = pool.submit(self.offer, ticket)
                    reached.wait(2)
                    try:
                        self.select(self.revision_b, revoked=(self.revision_a.commit,))
                    finally:
                        release_wait.wait(2)
                    self.assertIsNone(pending.result(2))
            self.assertEqual([('pending',)], self.rows('SELECT outcome FROM attempts'))
            self.assertEqual([], self.rows('SELECT * FROM classifications'))
            self.assertEqual([], self.rows('SELECT * FROM guidance'))

        def test_suspend_after_offer_commit_denies_delivery(self):
            binding = self.enroll()
            execution, ticket = self.resume(binding)
            original = self.pilot.Ledger.finish

            def commit_then_suspend(ledger, *args, **kwargs):
                committed = original(ledger, *args, **kwargs)
                self.assertTrue(committed)
                self.store.suspend(execution, self.anchor)
                return committed

            with patch.object(self.pilot.Ledger, 'finish', commit_then_suspend):
                self.assertIsNone(self.offer(ticket))
            self.assertEqual([('ok',)], self.rows('SELECT outcome FROM attempts'))
            self.assertEqual([(11, 0)], self.rows('SELECT sum(offered), sum(included) FROM guidance'))
            _, fresh = self.resume(binding)
            self.assert_release('A', self.offer(fresh)['context'])

        def test_observer_writes_recheck_after_scans_and_before_commit(self):
            binding = self.enroll()
            execution, ticket = self.resume(binding)
            text = self.offer(ticket)['context']
            with paused_at(self.pilot.Ledger.confirm_inclusion) as (blocked, pool, reached, release_wait):
                with patch.object(self.pilot.Ledger, 'confirm_inclusion', blocked):
                    pending = pool.submit(self.include, ticket, text)
                    reached.wait(2)
                    try:
                        self.store.suspend(execution, self.anchor)
                        _, fresh = self.resume(binding)
                    finally:
                        release_wait.wait(2)
                    pending.result(2)
            self.assertEqual([(0,)], self.rows('SELECT sum(included) FROM guidance'))
            text = self.offer(fresh)['context']
            self.include(fresh, text)
            proof = self.proof(fresh)
            with paused_at(self.pilot.Ledger.confirm_read) as (blocked, pool, reached, release_wait):
                with patch.object(self.pilot.Ledger, 'confirm_read', blocked):
                    pending = pool.submit(self.read, fresh, proof)
                    reached.wait(2)
                    try:
                        self.select(self.revision_b, revoked=(self.revision_a.commit,))
                    finally:
                        release_wait.wait(2)
                    pending.result(2)
            self.assertEqual([(11,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([], self.rows('SELECT * FROM reads'))
            self.assertEqual([(0,)], self.rows('SELECT count(tool_hash) FROM guidance'))

        @contextmanager
        def pause_ledger_sql(self, prefix, *, after=0):
            reached, release_sql = Event(), Event()
            original = self.pilot.Ledger.connect

            def trace(statement):
                nonlocal after
                if not statement.startswith(prefix) or reached.is_set():
                    return
                if after:
                    after -= 1
                    return
                reached.set()
                release_sql.wait(3)

            @contextmanager
            def connect(ledger, *, mode='rw', migrate=True):
                with original(ledger, mode=mode, migrate=migrate) as db:
                    if mode == 'rw':
                        db.set_trace_callback(trace)
                    yield db

            with patch.object(self.pilot.Ledger, 'connect', connect), ThreadPoolExecutor(2) as pool:
                try:
                    yield pool, reached, release_sql
                finally:
                    release_sql.set()

        def assert_historical_observation_commit(self, *, read):
            binding = self.enroll()
            execution, ticket = self.resume(binding)
            text = self.offer(ticket)['context']
            old_uid, = self.rows('SELECT uid FROM attempts')[0]
            callback, arg = (self.read, self.proof(ticket)) if read else (self.include, text)
            with self.pause_ledger_sql('COMMIT') as (pool, reached, release_sql):
                pending = pool.submit(callback, ticket, arg)
                self.assertTrue(reached.wait(1))
                pool.submit(self.store.suspend, execution, self.anchor).result(0.75)
                _, fresh = self.resume(binding)
                # The commit is still stalled after the observation admission deadline.
                self.assertFalse(release_sql.wait(self.pilot.OBSERVATION_SECONDS))
                self.assertFalse(pending.done())
                release_sql.set()
                pending.result(2)

            self.assertEqual(text, self.offer(fresh)['context'])
            self.assertEqual([(old_uid, 1)] if read else [], self.rows('SELECT uid, recommended FROM reads'))
            self.assertEqual([(0, 1), (0, 0)] if read else [(11, 0), (0, 0)], self.rows(
                'SELECT sum(included), count(tool_hash) FROM guidance GROUP BY uid ORDER BY min(rowid)'))

        def test_read_commit_does_not_hold_owner_or_transfer_old_evidence(self):
            self.assert_historical_observation_commit(read=True)

        def test_inclusion_commit_does_not_hold_owner_or_transfer_old_evidence(self):
            self.assert_historical_observation_commit(read=False)

        def test_suspension_denies_inclusion_after_an_update_is_staged(self):
            execution, ticket = self.resume(self.enroll())
            text = self.offer(ticket)['context']
            with self.pause_ledger_sql('UPDATE guidance SET included=1', after=1) as (pool, reached, release_sql):
                pending = pool.submit(self.include, ticket, text)
                self.assertTrue(reached.wait(1))  # The first update has already run.
                pool.submit(self.store.suspend, execution, self.anchor).result(0.75)
                release_sql.set()
                pending.result(2)
            self.assertEqual([(0,)], self.rows('SELECT sum(included) FROM guidance'))

        def test_expired_admission_rolls_back_staged_read(self):
            _, ticket = self.resume(self.enroll())
            self.offer(ticket)
            proof = self.proof(ticket)
            with self.pause_ledger_sql('UPDATE guidance SET tool_hash=') as (pool, reached, release_sql):
                pending = pool.submit(self.read, ticket, proof)
                self.assertTrue(reached.wait(1))  # The reads row is staged before linking it to guidance.
                self.assertFalse(release_sql.wait(self.pilot.OBSERVATION_SECONDS))
                release_sql.set()
                pending.result(2)
            self.assertEqual([], self.rows('SELECT * FROM reads'))
            self.assertEqual([(0,)], self.rows('SELECT count(tool_hash) FROM guidance'))

        def test_revocation_during_claim_commit_denies_classifier_dispatch(self):
            _, ticket = self.resume(self.enroll())
            with self.pause_ledger_sql('COMMIT') as (pool, reached, release_sql):
                pending = pool.submit(self.offer, ticket)
                self.assertTrue(reached.wait(1))
                pool.submit(self.select, self.revision_b, revoked=(self.revision_a.commit,)).result(0.75)
                release_sql.set()
                self.assertIsNone(pending.result(2))
            self.assertEqual([], self.requests)
            self.assertEqual([('pending',)], self.rows('SELECT outcome FROM attempts'))
            self.assertEqual([], self.rows('SELECT * FROM guidance'))

        def test_activation_change_after_claim_commit_denies_classifier_dispatch(self):
            _, ticket = self.resume(self.enroll())
            peer = Desktop()
            self.router.register(peer)
            control = peer.commands['skill-router']
            original = self.pilot.Ledger.claim

            def claim_then_reactivate(ledger, *args, **kwargs):
                claim = original(ledger, *args, **kwargs)
                self.assertIsNotNone(claim)
                self.assertIn('Apagado', control('off', session_id=SESSION, source='desktop'))
                self.assertIn('Encendido', control('on', session_id=SESSION, source='desktop'))
                return claim

            with patch.object(self.pilot.Ledger, 'claim', claim_then_reactivate):
                self.assertIsNone(self.offer(ticket))
            self.assertEqual([], self.requests)
            self.assertEqual([], self.rows('SELECT * FROM classifications'))

        def test_suspend_after_dispatch_admission_allows_call_but_denies_delivery(self):
            execution, ticket = self.resume(self.enroll())
            provider = self.desktop.hooks['pre_llm_call'].__self__.provider
            with paused_at(provider._complete) as (blocked, pool, reached, release_wait):
                with patch.object(provider, '_complete', blocked):
                    pending = pool.submit(self.offer, ticket)
                    reached.wait(2)
                    self.assertEqual([], self.requests)
                    try:
                        self.store.suspend(execution, self.anchor)
                    finally:
                        release_wait.wait(2)
                    self.assertIsNone(pending.result(2))
            self.assertEqual(1, len(self.requests))
            self.assertEqual([], self.rows('SELECT * FROM classifications'))
            self.assertEqual([], self.rows('SELECT * FROM guidance'))

        def test_compaction_and_activation_epoch_cannot_publish_old_guidance(self):
            binding = self.enroll()
            _, ticket = self.resume(binding)
            with paused_at(self.pilot.Ledger.finish) as (blocked, pool, reached, release_wait):
                with patch.object(self.pilot.Ledger, 'finish', blocked):
                    pending = pool.submit(self.offer, ticket)
                    reached.wait(2)
                    try:
                        self.control('off')
                        self.control('on')
                    finally:
                        release_wait.wait(2)
                    self.assertIsNone(pending.result(2))
            self.assertEqual([('cancelled',)], self.rows('SELECT outcome FROM attempts'))
            execution, ticket = self.resume(binding)
            text = self.offer(ticket)['context']
            proof = self.proof(ticket)
            self.store.suspend(execution, self.anchor)  # Trusted host does this before compaction.
            self.desktop.hooks['post_compaction'](old_session_id=SESSION, session_id='after', kind='summarize')
            self.include(ticket, text, session_id='after')
            self.read(ticket, proof, session_id='after')
            self.assertIsNone(self.offer(ticket, session_id='after'))
            self.assertEqual([(0,)], self.rows('SELECT sum(included) FROM guidance'))
            self.assertEqual([], self.rows('SELECT * FROM reads'))
            _, resumed = self.resume(binding, session_id='after')
            self.assertEqual(text, self.offer(resumed, session_id='after')['context'])
            self.include(resumed, text, session_id='after')
            self.assertEqual([(11,)], self.rows('SELECT sum(included) FROM guidance'))

        def test_late_observation_cannot_write_even_with_current_ticket(self):
            _, ticket = self.resume(self.enroll())
            self.offer(ticket)
            proof = self.proof(ticket)
            knowledge = self.pilot.Knowledge
            with paused_at(knowledge.match_read) as (blocked, pool, reached, release_wait):
                with patch.object(knowledge, 'match_read', blocked):
                    pending = pool.submit(self.read, ticket, proof)
                    reached.wait(2)
                    try:
                        pending.result(2)  # The hook has timed out while the observer is held.
                    finally:
                        release_wait.wait(2)
            lane = self.desktop.hooks['post_tool_call'].__self__._observation_worker
            # Drain the bounded daemon before disposing of its fixture.
            self.assertTrue(lane._slot.acquire(timeout=2))
            lane._slot.release()
            self.assertEqual([], self.rows('SELECT * FROM reads'))

    return unittest.defaultTestLoader.loadTestsFromTestCase(RouterIntegration)


def main(checkout):
    def offline(event, _args):
        if event in ('socket.connect', 'socket.getaddrinfo', 'socket.bind', 'subprocess.Popen', 'os.system'):
            raise RuntimeError('offline only')

    with tempfile.TemporaryDirectory() as temp:
        tempfile.tempdir = temp
        windows = os.environ.get('SystemRoot')
        os.environ.clear()
        if windows is not None:
            os.environ['SystemRoot'] = windows
        os.environ.update({key: temp for key in ('HOME', 'USERPROFILE', 'HERMES_HOME', 'TEMP', 'TMP', 'TMPDIR')})
        sys.addaudithook(offline)
        result = unittest.TextTestRunner(verbosity=2).run(suite(checkout))
        return 0 if result.testsRun and result.wasSuccessful() and not result.skipped else 1


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: router_integration.py ROUTER_CHECKOUT')
    raise SystemExit(main(Path(sys.argv[1]).resolve(strict=True)))
