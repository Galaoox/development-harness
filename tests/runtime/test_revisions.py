"""A two-revision model of objective pinning; not Hermes or an updater."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest


GUIDE = 'SKILL.md'
REFERENCE = 'references/decision.md'
ROLE = 'roles/developer.md'
SNAPSHOTS = {
    'A': {GUIDE: b'Guide A\n', REFERENCE: b'Decision A\n', ROLE: b'Developer A\n'},
    'B': {GUIDE: b'Guide B\n', REFERENCE: b'Decision B\n', ROLE: b'Developer B\n'},
}
DIGESTS = {name: {path: sha256(data).digest() for path, data in files.items()}
           for name, files in SNAPSHOTS.items()}


class Unavailable(Exception):
    pass


class Revisions:
    """Local model with a durable pin store and separately staged bytes."""

    def __init__(self, root):
        self.root = root

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.root / 'lab.sqlite', timeout=5)) as db, db:
            yield db

    def create(self):
        with self.db() as db:
            db.execute('CREATE TABLE active (id INTEGER PRIMARY KEY, revision TEXT NOT NULL)')
            db.execute('CREATE TABLE pin (objective TEXT PRIMARY KEY, revision TEXT NOT NULL)')

    def stage(self, revision, files):
        if files is None:
            raise Unavailable('offline transfer')
        expected = DIGESTS[revision]
        if files.keys() != expected.keys():
            raise Unavailable('incomplete transfer')
        if any(sha256(data).digest() != expected[path] for path, data in files.items()):
            raise Unavailable('transfer digest mismatch')
        root = self.root / revision
        root.mkdir()
        for path, data in files.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as output:
                output.write(data)

    def snapshot_bytes(self, revision, path):
        try:
            data = (self.root / revision / path).read_bytes()
        except FileNotFoundError:
            raise Unavailable(f'missing {revision} material') from None
        if sha256(data).digest() != DIGESTS[revision][path]:
            raise Unavailable(f'tampered {revision} material')
        return data

    def verify(self, revision):
        for path in DIGESTS[revision]:
            self.snapshot_bytes(revision, path)

    def activate(self, revision):
        self.verify(revision)
        with self.db() as db:
            db.execute('INSERT OR REPLACE INTO active VALUES (1, ?)', (revision,))

    def claim(self, objective, requested=None):
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            pinned = db.execute('SELECT revision FROM pin WHERE objective = ?', (objective,)).fetchone()
            if pinned:
                revision, = pinned
            elif requested is not None:
                revision = requested
            else:
                revision, = db.execute('SELECT revision FROM active WHERE id = 1').fetchone()
            self.verify(revision)
            if not pinned:
                db.execute('INSERT INTO pin VALUES (?, ?)', (objective, revision))
            return revision

    def read(self, objective, path):
        with self.db() as db:
            row = db.execute('SELECT revision FROM pin WHERE objective = ?', (objective,)).fetchone()
        if row is None:
            raise Unavailable('objective has no pin')
        return self.snapshot_bytes(row[0], path)


class RevisionModelTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir='/lab')))
        self.lab = Revisions(self.root)
        self.lab.create()
        self.lab.stage('A', SNAPSHOTS['A'])
        self.lab.activate('A')

    def make_b_available(self):
        self.lab.stage('B', SNAPSHOTS['B'])
        self.lab.activate('B')

    def test_resume_and_delegation_keep_a_after_reopen_new_objective_gets_b(self):
        self.assertEqual('A', self.lab.claim('existing'))
        self.assertEqual(SNAPSHOTS['A'][GUIDE], self.lab.read('existing', GUIDE))
        self.make_b_available()

        resumed = Revisions(self.root)
        self.assertEqual('A', resumed.claim('existing'))
        self.assertEqual(SNAPSHOTS['A'][REFERENCE], resumed.read('existing', REFERENCE))
        delegated = Revisions(self.root)
        self.assertEqual(SNAPSHOTS['A'][ROLE], delegated.read('existing', ROLE))
        self.assertEqual('B', resumed.claim('new'))
        for path, expected in SNAPSHOTS['B'].items():
            with self.subTest(path=path):
                self.assertEqual(expected, resumed.read('new', path))

    def test_competing_claims_persist_one_pin_and_one_set_of_bytes(self):
        self.make_b_available()
        start = Barrier(2)

        def compete(candidate):
            claimant = Revisions(self.root)
            start.wait(timeout=5)
            revision = claimant.claim('contested', candidate)
            return revision, claimant.read('contested', REFERENCE)

        with ThreadPoolExecutor(max_workers=2) as workers:
            first = workers.submit(compete, 'A')
            second = workers.submit(compete, 'B')
            revision, material = first.result(timeout=10)
            self.assertEqual((revision, material), second.result(timeout=10))
        self.assertEqual(SNAPSHOTS[revision][REFERENCE], material)
        reopened = Revisions(self.root)
        other = 'B' if revision == 'A' else 'A'
        self.assertEqual(revision, reopened.claim('contested', other))
        self.assertEqual(SNAPSHOTS[revision][ROLE], reopened.read('contested', ROLE))

    def test_offline_or_partial_b_never_substitutes_a_for_requested_b(self):
        self.assertEqual('A', self.lab.claim('pinned'))
        cases = ((None, 'offline transfer'), ({GUIDE: SNAPSHOTS['B'][GUIDE]}, 'incomplete transfer'))
        for transfer, reason in cases:
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(Unavailable, reason):
                    self.lab.stage('B', transfer)
                with self.assertRaisesRegex(Unavailable, 'missing B'):
                    self.lab.activate('B')
                with self.assertRaisesRegex(Unavailable, 'missing B'):
                    self.lab.claim('request-b', 'B')
                with self.assertRaisesRegex(Unavailable, 'no pin'):
                    self.lab.read('request-b', GUIDE)
                self.assertEqual(SNAPSHOTS['A'][REFERENCE], self.lab.read('pinned', REFERENCE))
        self.assertEqual('A', self.lab.claim('current'))
        self.make_b_available()
        self.assertEqual('B', self.lab.claim('request-b', 'B'))

    def test_tampered_and_missing_a_do_not_fall_back_to_healthy_b(self):
        self.assertEqual('A', self.lab.claim('pinned'))
        self.make_b_available()
        (self.root / 'A' / REFERENCE).write_bytes(SNAPSHOTS['B'][REFERENCE])
        (self.root / 'A' / ROLE).unlink()
        reopened = Revisions(self.root)
        with self.assertRaisesRegex(Unavailable, 'tampered A'):
            reopened.claim('pinned', 'B')
        with self.assertRaisesRegex(Unavailable, 'tampered A'):
            reopened.read('pinned', REFERENCE)
        with self.assertRaisesRegex(Unavailable, 'missing A'):
            reopened.read('pinned', ROLE)
        self.assertEqual('B', reopened.claim('new'))
        self.assertEqual(SNAPSHOTS['B'][REFERENCE], reopened.read('new', REFERENCE))
        self.assertEqual(SNAPSHOTS['B'][ROLE], reopened.read('new', ROLE))

    def test_rollback_changes_new_objectives_not_existing_pins(self):
        self.assertEqual('A', self.lab.claim('before-b'))
        self.make_b_available()
        self.assertEqual('B', self.lab.claim('during-b'))
        self.lab.activate('A')

        reopened = Revisions(self.root)
        self.assertEqual('A', reopened.claim('after-rollback'))
        self.assertEqual(SNAPSHOTS['A'][REFERENCE], reopened.read('after-rollback', REFERENCE))
        self.assertEqual(SNAPSHOTS['A'][REFERENCE], reopened.read('before-b', REFERENCE))
        self.assertEqual(SNAPSHOTS['B'][REFERENCE], reopened.read('during-b', REFERENCE))
