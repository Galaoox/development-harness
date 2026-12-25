"""Offline public API checks; every database is private to a temporary fixture."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from uuid import uuid4

# Isolated Python (-I) does not add the checkout to sys.path.
_spec = spec_from_file_location('objective_bindings',
                                Path(__file__).resolve().parents[1] / 'scripts' / 'objective_bindings.py')
ob = module_from_spec(_spec)
sys.modules[_spec.name] = ob
_spec.loader.exec_module(ob)

GUIDE = 'SKILL.md'
DEV = 'roles/developer.md'
VERIFY = 'roles/verifier.md'
ROUTING = b'example route\n'
COMMIT_A = 'a' * 40
COMMIT_B = 'b' * 40


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')


def manifest(repository, commit, files):
    return {'version': 1, 'repository': repository, 'commit': commit,
            'routing_sha256': digest(ROUTING),
            'files': {p: {'size': len(data), 'sha256': digest(data)} for p, data in files.items()}}


class ObjectiveBindingsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.path = self.root / 'bindings.sqlite3'
        self.scope = ob.Scope('fixture', uuid4(), 'harness-example')
        self.identity = ob.StoreIdentity(uuid4(), self.scope, uuid4())
        self.files_a = {GUIDE: b'guide A', DEV: b'developer A', VERIFY: b'verifier A'}
        self.files_b = {GUIDE: b'guide B', DEV: b'developer B', VERIFY: b'verifier B'}
        self.a, self.snap_a = self.snapshot(COMMIT_A, self.files_a)
        self.b, self.snap_b = self.snapshot(COMMIT_B, self.files_b)
        self.registry = self.registry_at(1, self.a)
        self.anchor = self.approve(self.registry)
        self.store = ob.Coordinator.initialize(self.path, self.identity, self.registry, self.anchor)
        self.addCleanup(self.store.close)

    def snapshot(self, commit, files):
        raw = canonical(manifest(self.scope.repository, commit, files))
        return ob.Revision(commit, digest(raw)), ob.Snapshot(raw, ROUTING, files)

    def registry_at(self, sequence, selected, *, approved=None, revoked=()):
        return ob.Registry(1, sequence, self.scope, (self.a, self.b) if approved is None else approved,
                           None if selected is None else selected.commit, revoked)

    @staticmethod
    def approve(registry):
        # Simulated owner action: approve these inputs independently of SQLite.
        return ob.Anchor(registry.sequence, ob.registry_digest(registry))

    def update(self, registry):
        anchor = self.approve(registry)
        self.store.update_authority(registry, anchor)
        self.registry, self.anchor = registry, anchor

    def reopen(self):
        self.store.close()
        self.store = ob.Coordinator.open(self.path, self.identity, self.registry, self.anchor)
        self.addCleanup(self.store.close)

    def request(self, revision=None):
        return ob.Enrollment(self.scope, uuid4(), self.a if revision is None else revision)

    def active(self):
        binding = self.store.enroll(self.request(), self.snap_a, self.anchor)
        execution = self.store.resume(binding, uuid4(), uuid4(), self.snap_a, self.anchor)
        assignment = ob.Assignment(execution, ob.Role.DEVELOPER)
        grant = self.store.grant(assignment, (GUIDE, DEV), self.snap_a, self.anchor)
        return binding, assignment, grant

    def test_durable_selection_rollback_and_role_packets(self):
        request = self.request()
        original = self.store.enroll(request, self.snap_a, self.anchor)
        self.update(self.registry_at(2, self.b))
        self.reopen()
        self.assertEqual(original, self.store.enroll(request, self.snap_a, self.anchor))
        request_b = self.request(self.b)
        fresh = self.store.enroll(request_b, self.snap_b, self.anchor)
        self.assertNotEqual(original.objective, fresh.objective)
        for binding, snapshot, files in ((original, self.snap_a, self.files_a),
                                         (fresh, self.snap_b, self.files_b)):
            execution = self.store.resume(binding, uuid4(), uuid4(), snapshot, self.anchor)
            for role, role_file, other in ((ob.Role.DEVELOPER, DEV, VERIFY),
                                           (ob.Role.VERIFIER, VERIFY, DEV)):
                assignment = ob.Assignment(execution, role)
                grant = self.store.grant(assignment, (GUIDE, role_file), snapshot, self.anchor)
                packet = self.store.handoff(assignment, grant, snapshot, self.anchor)
                self.assertEqual(packet.assignment, assignment)
                self.assertEqual(dict(packet.files), {GUIDE: files[GUIDE], role_file: files[role_file]})
                with self.assertRaises(TypeError):
                    packet.files[GUIDE] = b'not approved'
                with self.assertRaises(ob.BindingError):
                    self.store.read(assignment, grant, other, snapshot, self.anchor)
        self.update(self.registry_at(3, self.a))
        self.reopen()
        self.assertEqual(fresh, self.store.enroll(request_b, self.snap_b, self.anchor))
        self.assertEqual(self.a, self.store.enroll(self.request(), self.snap_a, self.anchor).revision)

    def test_missing_resume_conflicting_retry_and_closed_tombstone(self):
        missing = ob.Binding(self.identity, uuid4(), self.a)
        with self.assertRaisesRegex(ob.BindingError, 'missing objective'):
            self.store.resume(missing, uuid4(), uuid4(), self.snap_a, self.anchor)
        req = self.request()
        original = self.store.enroll(req, self.snap_a, self.anchor)
        self.update(self.registry_at(2, self.b))
        with self.assertRaisesRegex(ob.BindingError, 'conflicting enrollment'):
            self.store.enroll(replace(req, revision=self.b), self.snap_b, self.anchor)
        self.assertEqual(original, self.store.enroll(req, self.snap_a, self.anchor))
        self.store.close_objective(original, self.anchor)
        self.reopen()
        for action in (lambda: self.store.resume(original, uuid4(), uuid4(), self.snap_a, self.anchor),
                       lambda: self.store.enroll(req, self.snap_a, self.anchor)):
            with self.assertRaisesRegex(ob.BindingError, 'closed objective'):
                action()
        with self.assertRaisesRegex(ob.BindingError, 'missing objective'):
            self.store.resume(missing, uuid4(), uuid4(), self.snap_a, self.anchor)

    def test_concurrent_claims_are_insert_once_and_distinct_claims_coexist(self):
        shared = self.request()
        requests = [shared] * 4 + [self.request() for _ in range(4)]
        barrier = Barrier(len(requests), timeout=10)

        def claim(request):
            barrier.wait()
            return self.store.enroll(request, self.snap_a, self.anchor)

        with ThreadPoolExecutor(max_workers=len(requests)) as pool:
            bindings = list(pool.map(claim, requests))
        self.assertEqual([bindings[0]] * 4, bindings[:4])
        self.assertEqual(5, len({binding.objective for binding in bindings}))
        self.reopen()
        for request, binding in zip(requests, bindings):
            self.assertEqual(binding, self.store.enroll(request, self.snap_a, self.anchor))
            self.assertEqual(binding, self.store.resume(binding, uuid4(), uuid4(), self.snap_a,
                                                        self.anchor).binding)

    def test_superseded_callback_compaction_and_close_invalidate_grants(self):
        binding, old, grant = self.active()
        barrier = Barrier(2, timeout=10)

        def late_result():
            barrier.wait()
            barrier.wait()
            return self.store.admit_result(old, grant, b'late', self.snap_a, self.anchor)

        with ThreadPoolExecutor(max_workers=1) as pool:
            waiting = pool.submit(late_result)
            barrier.wait()
            execution = self.store.resume(binding, old.execution.session, old.execution.turn,
                                          self.snap_a, self.anchor)
            barrier.wait()
            with self.assertRaises(ob.BindingError):
                waiting.result()
        self.assertNotEqual(old.execution.generation, execution.generation)
        current = replace(old, execution=execution)
        new_grant = self.store.grant(current, (GUIDE,), self.snap_a, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.read(current, grant, GUIDE, self.snap_a, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.suspend(old.execution, self.anchor)
        self.assertEqual(self.files_a[GUIDE], self.store.read(current, new_grant, GUIDE,
                                                            self.snap_a, self.anchor))
        self.store.suspend(execution, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.handoff(current, new_grant, self.snap_a, self.anchor)
        current = replace(current, execution=self.store.resume(binding, uuid4(), uuid4(),
                                                               self.snap_a, self.anchor))
        new_grant = self.store.grant(current, (GUIDE,), self.snap_a, self.anchor)
        self.store.close_objective(binding, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.read(current, new_grant, GUIDE, self.snap_a, self.anchor)

    def test_crossed_identity_even_with_an_active_grant(self):
        binding, assignment, grant = self.active()
        execution = assignment.execution
        other_binding = self.store.enroll(self.request(), self.snap_a, self.anchor)
        other_execution = self.store.resume(other_binding, execution.session, execution.turn,
                                            self.snap_a, self.anchor)
        crossed = [replace(assignment, role=ob.Role.VERIFIER),
                   replace(assignment, execution=other_execution),
                   replace(assignment, execution=replace(execution, turn=uuid4())),
                   replace(assignment, execution=replace(execution, session=uuid4()))]
        for store in (replace(self.identity, scope=replace(self.scope, profile='other')),
                      replace(self.identity, scope=replace(self.scope, plan=uuid4())),
                      replace(self.identity, epoch=uuid4())):
            crossed.append(replace(assignment, execution=replace(execution, binding=replace(binding, store=store))))
        crossed.append(replace(assignment, execution=replace(execution, binding=replace(binding, revision=self.b))))
        for wrong in crossed:
            with self.subTest(context=wrong):
                with self.assertRaises(ob.BindingError):
                    self.store.read(wrong, grant, GUIDE, self.snap_a, self.anchor)
                with self.assertRaises(ob.BindingError):
                    self.store.handoff(wrong, grant, self.snap_a, self.anchor)
                with self.assertRaises(ob.BindingError):
                    self.store.admit_result(wrong, grant, b'crossed', self.snap_a, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.grant(replace(assignment, role='owner'), (GUIDE,), self.snap_a, self.anchor)
        for paths in ((), (GUIDE, GUIDE), ('missing.md',), ('skill.md',)):
            with self.assertRaises(ob.BindingError):
                self.store.grant(assignment, paths, self.snap_a, self.anchor)
        self.assertEqual(self.files_a[GUIDE], self.store.read(assignment, grant, GUIDE,
                                                            self.snap_a, self.anchor))

    def test_restart_drops_grants_and_exclusive_owner_cannot_be_replaced(self):
        binding, assignment, grant = self.active()
        with self.assertRaises(ob.BindingError):
            ob.Coordinator.open(self.path, self.identity, self.registry, self.anchor)
        with self.assertRaises(ob.BindingError):
            ob.Coordinator.initialize(self.path, self.identity, self.registry, self.anchor)
        self.reopen()
        with self.assertRaises(ob.BindingError):
            ob.Coordinator.open(self.path, self.identity, self.registry, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.handoff(assignment, grant, self.snap_a, self.anchor)
        execution = self.store.resume(binding, assignment.execution.session, assignment.execution.turn,
                                      self.snap_a, self.anchor)
        self.assertNotEqual(assignment.execution.generation, execution.generation)
        assignment = replace(assignment, execution=execution)
        with self.assertRaises(ob.BindingError):
            self.store.admit_result(assignment, grant, b'old grant', self.snap_a, self.anchor)
        new_grant = self.store.grant(assignment, (DEV,), self.snap_a, self.anchor)
        self.assertEqual(self.files_a[DEV], self.store.read(assignment, new_grant, DEV,
                                                          self.snap_a, self.anchor))

    def test_known_restored_wrong_and_lost_store_fail_closed(self):
        binding, _, _ = self.active()
        self.store.close()
        for wrong in (replace(self.identity, epoch=uuid4()), replace(self.identity, store_id=uuid4()),
                      replace(self.identity, scope=replace(self.scope, plan=uuid4()))):
            with self.assertRaises(ob.BindingError):
                ob.Coordinator.open(self.path, wrong, self.registry, self.anchor)
        with self.assertRaises(ob.BindingError):
            ob.Coordinator.open(self.path, self.identity, self.registry, self.anchor, known_restored=True)
        self.reopen()
        self.assertEqual(binding, self.store.resume(binding, uuid4(), uuid4(), self.snap_a,
                                                    self.anchor).binding)
        self.store.close()
        self.path.unlink()
        with self.assertRaises(ob.BindingError):
            ob.Coordinator.open(self.path, self.identity, self.registry, self.anchor)
        self.assertFalse(self.path.exists())

    def test_corrupt_store_is_not_repaired_or_implicitly_recreated(self):
        self.active()
        self.store.close()
        with sqlite3.connect(self.path) as db:
            db.execute('DROP TABLE objectives')
        db.close()
        with self.assertRaises(ob.BindingError):
            ob.Coordinator.open(self.path, self.identity, self.registry, self.anchor)
        corrupt = b'not a SQLite database'
        self.path.write_bytes(corrupt)
        with self.assertRaises(ob.BindingError):
            ob.Coordinator.open(self.path, self.identity, self.registry, self.anchor)
        self.assertEqual(corrupt, self.path.read_bytes())

    def test_invalid_snapshot_denies_at_enrollment_and_final_admission(self):
        _, assignment, grant = self.active()
        with self.assertRaises(ob.BindingError):
            replace(self.snap_a, files={**self.files_a, DEV: bytearray(self.files_a[DEV])})
        snapshots = [replace(self.snap_a, manifest=self.snap_a.manifest + b'\n'),
                     replace(self.snap_a, routing=b'other routing'),
                     replace(self.snap_a, files={**self.files_a, DEV: b'developer X'}),
                     replace(self.snap_a, files={**self.files_a, 'extra.md': b'extra'}),
                     replace(self.snap_a, files={GUIDE: self.files_a[GUIDE], DEV: self.files_a[DEV]}),
                     self.snap_b]
        for index, snapshot in enumerate(snapshots):
            with self.subTest(snapshot=index):
                for action in (lambda: self.store.enroll(self.request(), snapshot, self.anchor),
                               lambda: self.store.read(assignment, grant, GUIDE, snapshot, self.anchor),
                               lambda: self.store.handoff(assignment, grant, snapshot, self.anchor),
                               lambda: self.store.admit_result(assignment, grant, b'result', snapshot, self.anchor)):
                    with self.assertRaises(ob.BindingError):
                        action()
        source = self.files_a.copy()
        snapshot = ob.Snapshot(self.snap_a.manifest, ROUTING, source)
        source[GUIDE] = b'changed after construction'
        self.assertEqual(self.files_a[GUIDE], self.store.read(assignment, grant, GUIDE, snapshot, self.anchor))

    def test_ambiguous_even_when_the_raw_manifest_digest_is_approved(self):
        doc = manifest(self.scope.repository, COMMIT_A, self.files_a)
        raw = canonical(doc)
        cases = [(raw[:-1] + b',"version":1}', self.files_a),
                 (raw.replace(b'"size":7', b'"size":7,"size":7'), self.files_a),
                 (raw.replace(b'"version":1', b'"version":true'), self.files_a),
                 (raw.replace(b'"size":7', b'"size":true'), self.files_a),
                 (raw + b'\n', self.files_a), (b'\xef\xbb\xbf' + raw, self.files_a),
                 (b'\xff' + raw, self.files_a),
                 (canonical({**doc, 'version': 2}), self.files_a),
                 (canonical({**doc, 'extra': 0}), self.files_a),
                 (canonical({k: v for k, v in doc.items() if k != 'routing_sha256'}), self.files_a),
                 (canonical({**doc, 'repository': 'other-repo'}), self.files_a),
                 (canonical({**doc, 'commit': COMMIT_B}), self.files_a),
                 (canonical({**doc, 'files': {**doc['files'], GUIDE: {'size': 7}}}), self.files_a)]
        alias_paths = ('../outside.md', 'roles/../other.md', '/root.md', 'D:/other.md', 'roles\\test.md',
                       'roles//other.md', './other.md', 'roles/other.md:stream', 'roles/CON.txt', 'roles/nul',
                       'roles/COM1.md', 'roles/LPT9', 'roles/trimmed.', 'roles/trailing ', 'roles/VERIFI~1.MD',
                       'roles/caf\u00e9.md', 'skill.md', 'Roles/other.md', 'roles', 'SKILL.md/a')
        for path in alias_paths:
            files = {**self.files_a, path: b'alias'}
            cases.append((canonical(manifest(self.scope.repository, COMMIT_A, files)), files))
        for sequence, (ambiguous, files) in enumerate(cases, 2):
            with self.subTest(sequence=sequence):
                revision = ob.Revision(COMMIT_A, digest(ambiguous))
                self.update(self.registry_at(sequence, revision, approved=(revision,)))
                with self.assertRaises(ob.BindingError):
                    self.store.enroll(self.request(revision), ob.Snapshot(ambiguous, ROUTING, files), self.anchor)

    def test_invalid_registry_and_stale_changed_or_conflicting_anchor(self):
        _, assignment, grant = self.active()
        next_registry = self.registry_at(2, self.b)
        next_anchor = self.approve(next_registry)
        for registry in (replace(next_registry, version=True), replace(next_registry, version=2),
                         replace(next_registry, sequence=True), replace(next_registry, sequence=0),
                         replace(next_registry, sequence=2**63), replace(next_registry, scope=replace(self.scope, plan=uuid4())),
                         replace(next_registry, approved=(self.a, self.b, self.b)),
                         replace(next_registry, approved=(self.a, replace(self.b, commit='b' * 7))),
                         replace(next_registry, approved=(self.a, replace(self.b, manifest_sha256='B' * 64))),
                         replace(next_registry, selection='c' * 40),
                         replace(next_registry, revoked=(COMMIT_B,)),
                         replace(next_registry, revoked=(COMMIT_A, COMMIT_A))):
            with self.subTest(registry=registry):
                with self.assertRaises(ob.BindingError):
                    self.store.update_authority(registry, next_anchor)
        for wrong in (None, next_anchor, replace(self.anchor, sequence=True), replace(self.anchor, digest='0' * 64)):
            with self.assertRaises(ob.BindingError):
                self.store.read(assignment, grant, GUIDE, self.snap_a, wrong)
        with self.assertRaises(ob.BindingError):
            self.store.update_authority(next_registry, self.anchor)
        self.assertEqual(self.files_a[GUIDE], self.store.read(assignment, grant, GUIDE, self.snap_a, self.anchor))
        prior_registry, prior_anchor = self.registry, self.anchor
        self.update(next_registry)
        with self.assertRaises(ob.BindingError):
            self.store.read(assignment, grant, GUIDE, self.snap_a, prior_anchor)
        self.assertEqual(self.files_a[GUIDE], self.store.read(assignment, grant, GUIDE, self.snap_a, self.anchor))
        conflicting = self.registry_at(2, self.a)
        with self.assertRaises(ob.BindingError):
            self.store.update_authority(conflicting, self.approve(conflicting))
        self.store.close()
        for registry, anchor in ((prior_registry, prior_anchor), (conflicting, self.approve(conflicting)),
                                 (self.registry, None), (self.registry, prior_anchor)):
            with self.assertRaises(ob.BindingError):
                ob.Coordinator.open(self.path, self.identity, registry, anchor)
        self.reopen()

    def test_revocation_before_admission_and_reapproval_do_not_restore_grants(self):
        binding, assignment, grant = self.active()
        barrier = Barrier(2, timeout=10)

        def admit_after_revoke():
            barrier.wait()
            return self.store.admit_result(assignment, grant, b'late', self.snap_a, self.anchor)

        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(admit_after_revoke)
            self.update(self.registry_at(2, self.b, revoked=(COMMIT_A,)))
            barrier.wait()
            with self.assertRaises(ob.BindingError):
                pending.result()
        with self.assertRaises(ob.BindingError):
            self.store.resume(binding, uuid4(), uuid4(), self.snap_a, self.anchor)
        self.update(self.registry_at(3, self.a))
        with self.assertRaises(ob.BindingError):
            self.store.handoff(assignment, grant, self.snap_a, self.anchor)
        execution = self.store.resume(binding, uuid4(), uuid4(), self.snap_a, self.anchor)
        assignment = replace(assignment, execution=execution)
        fresh = self.store.grant(assignment, (DEV,), self.snap_a, self.anchor)
        result = self.store.admit_result(assignment, fresh, b'new', self.snap_a, self.anchor)
        self.assertEqual(b'new', result.payload)

    def test_admission_before_revocation_is_final_and_cannot_be_replayed(self):
        _, assignment, grant = self.active()
        pending = self.store.grant(assignment, (DEV,), self.snap_a, self.anchor)
        barrier = Barrier(2, timeout=10)

        def revoke_after_admission():
            barrier.wait()
            self.update(self.registry_at(2, self.b, revoked=(COMMIT_A,)))

        with ThreadPoolExecutor(max_workers=1) as pool:
            revoking = pool.submit(revoke_after_admission)
            result = self.store.admit_result(assignment, grant, b'finished', self.snap_a, self.anchor)
            with self.assertRaises(ob.BindingError):
                self.store.admit_result(assignment, grant, b'replayed', self.snap_a, self.anchor)
            barrier.wait()
            revoking.result()
        self.assertEqual((assignment, b'finished'), (result.assignment, result.payload))
        with self.assertRaises(ob.BindingError):
            self.store.admit_result(assignment, pending, b'pending', self.snap_a, self.anchor)

    def test_registry_gap_invalidates_grants_but_not_the_pin(self):
        binding, assignment, grant = self.active()
        self.update(self.registry_at(3, None))
        with self.assertRaises(ob.BindingError):
            self.store.handoff(assignment, grant, self.snap_a, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.enroll(self.request(), self.snap_a, self.anchor)
        self.assertEqual(binding, self.store.resume(binding, uuid4(), uuid4(), self.snap_a, self.anchor).binding)

    def test_approval_removal_and_manifest_replacement_invalidate_grants(self):
        binding, assignment, grant = self.active()
        altered, altered_snapshot = self.snapshot(COMMIT_A, {**self.files_a, DEV: b'other approved A'})
        self.update(self.registry_at(2, altered, approved=(altered, self.b)))
        with self.assertRaises(ob.BindingError):
            self.store.read(assignment, grant, GUIDE, altered_snapshot, self.anchor)
        with self.assertRaises(ob.BindingError):
            self.store.resume(binding, uuid4(), uuid4(), self.snap_a, self.anchor)
        self.update(self.registry_at(3, self.b, approved=(self.b,)))
        self.update(self.registry_at(4, self.a))
        with self.assertRaises(ob.BindingError):
            self.store.read(assignment, grant, GUIDE, self.snap_a, self.anchor)
        self.assertEqual(binding, self.store.resume(binding, uuid4(), uuid4(), self.snap_a, self.anchor).binding)
