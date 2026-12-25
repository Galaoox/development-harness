"""Exercise the bridge and the real coordinator without importing any router checkout."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic
import unittest
from unittest.mock import patch
from uuid import uuid4

# Isolated Python (-I) does not add the checkout to sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from scripts import objective_bindings as ob
    from scripts.router_bridge import RouterBridge
finally:
    sys.path.pop(0)


EXPECTED = {
    'migration': ('skills/development-orchestration/references/migrations-and-improvements.md',
                  'Continuous investigation and review'),
    'scope': ('skills/development-orchestration/SKILL.md', 'Decisions and ownership'),
    'design': ('skills/software-engineering/SKILL.md', 'Critical investigation per objective'),
    'execution': ('skills/development-orchestration/SKILL.md', 'Current instructions per objective'),
    'concurrency': ('skills/software-engineering/SKILL.md', 'Execution model and alternatives'),
    'contracts': ('skills/software-engineering/references/contracts.md', None),
    'rules': ('skills/software-engineering/SKILL.md', 'Five levels of investigation'),
    'plan': ('skills/planning-and-decisions/SKILL.md', 'Impact of decisions on the plan'),
    'verification': ('skills/code-review/SKILL.md', 'Selection sufficiency'),
    'continuity': ('skills/objective-tracking/SKILL.md', 'Resume before asking'),
    'handoff': ('adapters/oh-my-pi/README.md', 'Execution procedure'),
}
SESSION, TURN = 'synthetic-session', 'synthetic-turn'
MIGRATION = EXPECTED['migration'][0]
HANDOFF = EXPECTED['handoff'][0]
UNMAPPED = 'unmapped.md'


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':')).encode()


def digest(data):
    return sha256(data).hexdigest()


def expected_body(label, area, title):
    return (f'## {title}\n\n' if title else '') + f'Synthetic {label}: {area}.'


def release(scope, commit, label, *, routing=None, replace_file=None):
    if routing is None:
        routing = canonical(EXPECTED)
    texts = {}
    for area, (path, title) in EXPECTED.items():
        if title is not None:
            texts.setdefault(path, f'Unselected material from {label}.\n\n')
        texts[path] = texts.get(path, '') + expected_body(label, area, title) + '\n\n'
    texts[UNMAPPED] = 'Also checked by the coordinator.\n'
    if replace_file is not None:
        path, text = replace_file
        if text is None:
            del texts[path]
        else:
            texts[path] = text
    files = {path: text.replace('\n', '\r\n').encode() for path, text in texts.items()}
    manifest = canonical({'version': 1, 'repository': scope.repository, 'commit': commit,
                          'routing_sha256': digest(routing), 'files': {
                              path: {'size': len(data), 'sha256': digest(data)} for path, data in files.items()
                          }})
    return ob.Revision(commit, digest(manifest)), ob.Snapshot(manifest, routing, files)


class PinFixture(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(TemporaryDirectory()))
        self.scope = ob.Scope('synthetic-profile', uuid4(), 'synthetic-repository')
        self.revision_a, self.snapshot_a = release(self.scope, 'a' * 40, 'A')
        self.revision_b, self.snapshot_b = release(self.scope, 'b' * 40, 'B')
        self.revisions = (self.revision_a, self.revision_b)
        self.registry = ob.Registry(1, 1, self.scope, self.revisions, self.revision_a.commit)
        self.anchor = self.make_anchor(self.registry)
        identity = ob.StoreIdentity(uuid4(), self.scope, uuid4())
        self.store = self.enterContext(ob.Coordinator.initialize(self.temp / 'owner.sqlite', identity,
                                                                 self.registry, self.anchor))
        self.bridge = RouterBridge(self.store, lambda: self.anchor)
        self.session, self.turn = uuid4(), uuid4()

    @staticmethod
    def make_anchor(registry):
        return ob.Anchor(registry.sequence, ob.registry_digest(registry))

    def select(self, revision, *, revoked=(), approved=None):
        self.registry = replace(self.registry, sequence=self.registry.sequence + 1, selection=revision.commit,
                                revoked=revoked, approved=self.revisions if approved is None else approved)
        next_anchor = self.make_anchor(self.registry)
        self.store.update_authority(self.registry, next_anchor)
        self.anchor = next_anchor

    def enroll(self, revision=None, snapshot=None):
        return self.store.enroll(ob.Enrollment(self.scope, uuid4(), revision or self.revision_a),
                                 snapshot or self.snapshot_a, self.anchor)

    def resume(self, binding, snapshot=None, *, session_id=SESSION, turn_id=TURN):
        snapshot = snapshot or self.snapshot_a
        execution = self.store.resume(binding, self.session, self.turn, snapshot, self.anchor)
        return execution, self.bridge.bind(execution, snapshot, session_id=session_id, turn_id=turn_id)


class RouterBridgeTest(PinFixture):
    def admitted(self, ticket, session_id=SESSION, turn_id=TURN, *, bridge=None):
        with (bridge or self.bridge).admit(ticket, session_id, turn_id, deadline=monotonic() + 1) as admitted:
            return admitted

    def prove(self, ticket, path=MIGRATION, tool_call_id='tool'):
        return self.bridge.attest_read(ticket, session_id=SESSION, turn_id=TURN, tool_call_id=tool_call_id,
                                       path=path)

    def test_exact_routes_and_native_provenance(self):
        _, ticket = self.resume(self.enroll())
        _, routes = self.admitted(ticket)
        self.assertEqual(EXPECTED, {area: route[:2] for area, route in routes.items()})
        for path, _, data, _, _ in routes.values():
            self.assertIs(self.snapshot_a.files[path], data)
        self.assertEqual(('development-orchestration', 'references/migrations-and-improvements.md'),
                         routes['migration'][3:])
        self.assertEqual(('software-engineering', None), routes['design'][3:])
        self.assertEqual((None, None), routes['handoff'][3:])
        proof = self.prove(ticket)
        self.assertEqual(MIGRATION, self.bridge.read_path(ticket, proof, 'tool'))
        self.assertIsNone(self.bridge.read_path(ticket, proof, 'other-call'))
        self.assertIsNone(self.bridge.read_path(ticket, MIGRATION, 'tool'))
        self.assertIsNone(self.bridge.read_path(ticket, type(proof)(), 'tool'))
        for path in (HANDOFF, UNMAPPED, MIGRATION.upper()):
            with self.subTest(path=path), self.assertRaises(ob.BindingError):
                self.prove(ticket, path)

    def test_missing_crossed_and_stale_identity_and_provenance(self):
        binding = self.enroll()
        execution, ticket = self.resume(binding)
        proof = self.prove(ticket)
        foreign_bridge = RouterBridge(self.store, lambda: self.anchor)
        for candidate, session_id, turn_id, bridge in (
            (None, SESSION, TURN, self.bridge), (type(ticket)(), SESSION, TURN, self.bridge),
            (ticket, 'wrong-session', TURN, self.bridge), (ticket, SESSION, 'wrong-turn', self.bridge),
            (ticket, SESSION, TURN, foreign_bridge),
        ):
            with self.subTest(session=session_id, turn=turn_id):
                self.assertIsNone(self.admitted(candidate, session_id, turn_id, bridge=bridge))
        with self.bridge.admit(ticket, SESSION, TURN, deadline=monotonic() - 1) as expired:
            self.assertIsNone(expired)
        previous, _ = self.admitted(ticket)
        fresh, fresh_ticket = self.resume(binding)
        self.assertEqual((execution.session, execution.turn), (fresh.session, fresh.turn))
        self.assertNotEqual(previous, self.admitted(fresh_ticket)[0])
        self.assertIsNone(self.admitted(ticket))
        self.assertIsNone(self.bridge.read_path(fresh_ticket, proof, 'tool'))
        self.store.suspend(fresh, self.anchor)
        self.assertIsNone(self.admitted(fresh_ticket))
        with self.assertRaises(ob.BindingError):
            self.prove(ticket)

    def test_approval_anchor_and_full_snapshot_are_required(self):
        binding = self.enroll()
        execution, ticket = self.resume(binding)
        tampered = dict(self.snapshot_a.files, **{UNMAPPED: b'tampered'})
        for snapshot in (self.snapshot_b, replace(self.snapshot_a, files=tampered),
                         replace(self.snapshot_a, routing=self.snapshot_a.routing + b' ')):
            with self.subTest(snapshot=snapshot), self.assertRaises(ob.BindingError):
                with self.store.routing_admission(execution, snapshot, self.anchor):
                    self.fail('an unverified snapshot reached routing')
        stale = self.anchor
        self.select(self.revision_b)
        current = self.anchor
        self.anchor = stale
        self.assertIsNone(self.admitted(ticket))
        self.anchor = current
        self.assertIsNotNone(self.admitted(ticket))
        self.select(self.revision_b, revoked=(self.revision_a.commit,))
        self.assertIsNone(self.admitted(ticket))
        self.select(self.revision_a)
        self.assertIsNone(self.admitted(ticket))
        _, fresh = self.resume(binding)
        self.assertIsNotNone(self.admitted(fresh))

    def test_routing_accepts_only_the_snapshot_instance_verified_for_that_execution(self):
        binding = self.enroll()
        execution, _ = self.resume(binding)
        copied = replace(self.snapshot_a)
        self.assertEqual(self.snapshot_a, copied)
        with self.assertRaises(ob.BindingError), self.store.routing_admission(execution, copied, self.anchor):
            self.fail('a copy not verified for this execution reached routing')

        fresh, ticket = self.resume(binding, copied)
        self.assertEqual(fresh.generation.hex, self.admitted(ticket)[0])
        with self.assertRaises(ob.BindingError), self.store.routing_admission(fresh, self.snapshot_a, self.anchor):
            self.fail('the previous execution snapshot reached routing')

    def test_routing_does_not_repeat_resume_verification(self):
        binding = self.enroll()
        tampered = replace(self.snapshot_a, files=dict(self.snapshot_a.files, **{UNMAPPED: b'tampered'}))
        with self.assertRaises(ob.BindingError):
            self.store.resume(binding, self.session, self.turn, tampered, self.anchor)
        execution = self.store.resume(binding, self.session, self.turn, self.snapshot_a, self.anchor)

        with patch.object(ob, '_verify', side_effect=AssertionError('routing repeated full verification')):
            ticket = self.bridge.bind(execution, self.snapshot_a, session_id=SESSION, turn_id=TURN)
            _, routes = self.admitted(ticket)
        self.assertIs(self.snapshot_a.files[MIGRATION], routes['migration'][2])

    def test_manifest_approval_is_not_enough_for_a_different_map(self):
        valid = canonical(EXPECTED)
        cases = (
            (valid + b'\n', None),
            (valid[:-1] + b',"handoff":["duplicate.md",null]}', None),
            (canonical({key: value for key, value in EXPECTED.items() if key != 'handoff'}), None),
            (canonical(EXPECTED | {'extra': EXPECTED['handoff']}), None),
            (canonical(EXPECTED | {'scope': EXPECTED['execution']}), None),
            (canonical(EXPECTED | {'handoff': (HANDOFF, 'Other heading')}), None),
            (canonical(EXPECTED | {'contracts': {'path': EXPECTED['contracts'][0], 'title': None}}), None),
            (valid, (MIGRATION, None)),
        )
        for number, (encoded, file) in enumerate(cases, 1):
            with self.subTest(number=number):
                revision, snapshot = release(self.scope, f'{number:040x}', 'alternate', routing=encoded,
                                             replace_file=file)
                self.select(revision, approved=(revision,))
                binding = self.enroll(revision, snapshot)
                execution = self.store.resume(binding, self.session, self.turn, snapshot, self.anchor)
                with self.assertRaises(ob.BindingError):
                    self.bridge.bind(execution, snapshot, session_id=SESSION, turn_id=TURN)
