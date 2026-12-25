"""Offline objective pins for a trusted coordinator. See docs/objective-bindings.md."""

from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
import json
from os import getpid
from os.path import samestat
from pathlib import Path
import re
import sqlite3
from stat import S_ISREG
from threading import Lock
from time import monotonic
from types import MappingProxyType
from uuid import UUID, uuid4


class BindingError(RuntimeError):
    """The requested operation could not be admitted."""


@dataclass(frozen=True, slots=True)
class Scope:
    profile: str
    plan: UUID
    repository: str


@dataclass(frozen=True, slots=True)
class StoreIdentity:
    epoch: UUID
    scope: Scope
    store_id: UUID


@dataclass(frozen=True, slots=True)
class Revision:
    commit: str
    manifest_sha256: str


@dataclass(frozen=True, slots=True)
class Registry:
    version: int
    sequence: int
    scope: Scope
    approved: tuple[Revision, ...]
    selection: str | None
    revoked: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Anchor:
    sequence: int
    digest: str


@dataclass(frozen=True, slots=True)
class Snapshot:
    manifest: bytes = field(repr=False)
    routing: bytes = field(repr=False)
    files: Mapping[str, bytes] = field(repr=False)

    def __post_init__(self):
        if (type(self.manifest) is not bytes or type(self.routing) is not bytes
                or type(self.files) not in (dict, MappingProxyType)):
            raise BindingError('invalid snapshot input')
        files = dict(self.files)
        if any(type(path) is not str or type(data) is not bytes for path, data in files.items()):
            raise BindingError('snapshot requires immutable bytes')
        object.__setattr__(self, 'files', MappingProxyType(files))


@dataclass(frozen=True, slots=True)
class Enrollment:
    scope: Scope
    request_id: UUID
    revision: Revision


@dataclass(frozen=True, slots=True)
class Binding:
    store: StoreIdentity
    objective: UUID
    revision: Revision


@dataclass(frozen=True, slots=True)
class Execution:
    binding: Binding
    generation: UUID
    session: UUID
    turn: UUID


class Role(Enum):
    DEVELOPER = 'developer'
    VERIFIER = 'verifier'


@dataclass(frozen=True, slots=True)
class Assignment:
    execution: Execution
    role: Role


class Grant:
    """Opaque, process-local capability; creating an instance does not issue it."""

    __slots__ = ()


@dataclass(frozen=True, slots=True)
class Packet:
    assignment: Assignment
    files: Mapping[str, bytes] = field(repr=False)


@dataclass(frozen=True, slots=True)
class AcceptedResult:
    assignment: Assignment
    payload: bytes = field(repr=False)


@dataclass(slots=True)
class _Active:
    execution: Execution
    snapshot: Snapshot = field(repr=False)
    grants: dict[Grant, tuple[Role, tuple[str, ...]]] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class _Authority:
    anchor: Anchor
    selection: str | None
    allowed: dict[str, str]

    def approves(self, revision):
        return self.allowed.get(revision.commit) == revision.manifest_sha256


_HEX = re.compile(r'[0-9a-f]+')
_LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
_COMPONENT = re.compile(r'[A-Za-z0-9._-]{1,255}')
_RESERVED = re.compile(r'CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]')
_SCHEMA = {
    'identity': '''CREATE TABLE identity (
        singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
        epoch TEXT NOT NULL, profile TEXT NOT NULL, plan TEXT NOT NULL,
        repository TEXT NOT NULL, store_id TEXT NOT NULL,
        sequence INTEGER NOT NULL, digest TEXT NOT NULL
    )''',
    'objectives': '''CREATE TABLE objectives (
        request_id TEXT PRIMARY KEY NOT NULL, objective TEXT UNIQUE NOT NULL,
        commit_id TEXT NOT NULL, manifest TEXT NOT NULL,
        closed INTEGER NOT NULL DEFAULT 0 CHECK (closed IN (0, 1))
    )''',
}


def _uuid(value):
    return type(value) is UUID and value.int != 0


def _uuid_text(value):
    if type(value) is not str:
        return False
    try:
        parsed = UUID(value)
    except ValueError:
        return False
    return _uuid(parsed) and str(parsed) == value


def _label(value):
    return type(value) is str and _LABEL.fullmatch(value) is not None


def _scope(value):
    return (type(value) is Scope and _label(value.profile) and _uuid(value.plan)
            and _label(value.repository))


def _identity(value):
    return (type(value) is StoreIdentity and _scope(value.scope) and _uuid(value.epoch)
            and _uuid(value.store_id))


def _hex(value, *lengths):
    return type(value) is str and len(value) in lengths and _HEX.fullmatch(value) is not None


def _commit(value):
    return _hex(value, 40, 64) and bool(value.strip('0'))


def _revision(value):
    return type(value) is Revision and _commit(value.commit) and _hex(value.manifest_sha256, 64)


def _sequence(value):
    return type(value) is int and 0 < value < 2**63


def _anchor(value):
    return type(value) is Anchor and _sequence(value.sequence) and _hex(value.digest, 64)


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      allow_nan=False).encode('utf-8')


def _digest(data):
    return sha256(data).hexdigest()


def _registry(registry):
    if (type(registry) is not Registry or type(registry.version) is not int or registry.version != 1
            or not _sequence(registry.sequence) or not _scope(registry.scope)
            or type(registry.approved) is not tuple or type(registry.revoked) is not tuple):
        raise BindingError('invalid approval registry')
    approved = {}
    for revision in registry.approved:
        if not _revision(revision) or revision.commit in approved:
            raise BindingError('invalid or duplicate approved revision')
        approved[revision.commit] = revision.manifest_sha256
    revoked = set()
    for commit in registry.revoked:
        if not _commit(commit) or commit in revoked:
            raise BindingError('invalid or duplicate revocation')
        revoked.add(commit)
    selected = registry.selection
    if selected is not None and (not _commit(selected) or selected not in approved or selected in revoked):
        raise BindingError('selection is not approved')
    scope = registry.scope
    digest = _digest(_canonical({
        'version': registry.version, 'sequence': registry.sequence,
        'scope': {'profile': scope.profile, 'plan': str(scope.plan), 'repository': scope.repository},
        'approved': approved, 'selection': selected, 'revoked': sorted(revoked),
    }))
    for commit in revoked:
        approved.pop(commit, None)
    return _Authority(Anchor(registry.sequence, digest), selected, approved)


def registry_digest(registry: Registry) -> str:
    """Canonical digest for use by the external approval owner, not a trust decision."""
    return _registry(registry).anchor.digest


def _authority(registry, anchor, scope):
    authority = _registry(registry)
    if registry.scope != scope or not _anchor(anchor) or anchor != authority.anchor:
        raise BindingError('registry scope or independent anchor mismatch')
    return authority


def _check_progress(current, proposed):
    if proposed.sequence < current.sequence or (proposed.sequence == current.sequence and proposed != current):
        raise BindingError('stale or conflicting authority anchor')


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BindingError('duplicate manifest key')
        result[key] = value
    return result


def _path_components(path):
    parts = path.split('/')
    if any(not _COMPONENT.fullmatch(part) or part.endswith('.')
           or _RESERVED.fullmatch(part.split('.', 1)[0].upper()) for part in parts):
        raise BindingError('nonportable manifest path')
    return parts


def _verify(snapshot, repository, revision):
    if type(snapshot) is not Snapshot or _digest(snapshot.manifest) != revision.manifest_sha256:
        raise BindingError('manifest digest mismatch')
    try:
        manifest = json.loads(snapshot.manifest.decode('utf-8'), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError):
        raise BindingError('invalid manifest JSON') from None
    if (type(manifest) is not dict or manifest.keys() != {'version', 'repository', 'commit', 'routing_sha256', 'files'}
            or type(manifest['version']) is not int or manifest['version'] != 1
            or manifest['repository'] != repository or manifest['commit'] != revision.commit
            or not _hex(manifest['routing_sha256'], 64) or type(manifest['files']) is not dict):
        raise BindingError('invalid manifest fields')
    files = manifest['files']
    if files.keys() != snapshot.files.keys() or _digest(snapshot.routing) != manifest['routing_sha256']:
        raise BindingError('snapshot paths or routing digest mismatch')
    prefixes = {}
    for path, entry in files.items():
        parts = _path_components(path)
        prefix = ''
        for i, part in enumerate(parts):
            prefix += part
            entry_key = (prefix, i < len(parts) - 1)
            if prefixes.setdefault(prefix.lower(), entry_key) != entry_key:
                raise BindingError('case or file/directory collision in manifest')
            prefix += '/'
        if (type(entry) is not dict or entry.keys() != {'size', 'sha256'} or type(entry['size']) is not int
                or entry['size'] < 0 or not _hex(entry['sha256'], 64)):
            raise BindingError('invalid manifest file entry')
        data = snapshot.files[path]
        if len(data) != entry['size'] or _digest(data) != entry['sha256']:
            raise BindingError('snapshot file bytes mismatch')
    if _canonical(manifest) != snapshot.manifest:
        raise BindingError('noncanonical manifest JSON')


class Coordinator:
    """Exclusive SQLite owner and admission gate; use initialize() or open()."""

    def __init__(self, db, path, stat, identity, authority):
        self._db = db
        self._path = path
        self._stat = stat
        self._identity = identity
        self._authority = authority
        self._pid = getpid()
        self._lock = Lock()
        self._active: dict[UUID, _Active] = {}

    @classmethod
    def initialize(cls, path: Path, identity: StoreIdentity, registry: Registry, anchor: Anchor):
        """Explicitly create a new private store; never replace an existing path."""
        return cls._connect(path, identity, registry, anchor, create=True)

    @classmethod
    def open(cls, path: Path, identity: StoreIdentity, registry: Registry, anchor: Anchor,
             *, known_restored: bool = False):
        """Open an existing store with independently supplied identity and approval."""
        if known_restored is not False:
            raise BindingError('restored or uncertain store must be quarantined')
        return cls._connect(path, identity, registry, anchor, create=False)

    @classmethod
    def _connect(cls, path, identity, registry, anchor, *, create):
        if not _identity(identity):
            raise BindingError('invalid store identity')
        authority = _authority(registry, anchor, identity.scope)
        db = None
        try:
            path = Path(path)
            if not path.is_absolute():
                raise BindingError('store requires an absolute private path')
            if path.is_symlink():
                raise BindingError('store path cannot be a symbolic link')
            path = path.resolve()
            if path.is_relative_to(Path(__file__).resolve().parents[1]):
                raise BindingError('store must be outside the checkout')
            if create:
                with path.open('xb'):
                    pass
            stat = path.stat()
            if not S_ISREG(stat.st_mode):
                raise BindingError('store is not a regular file')
            db = sqlite3.connect(path.as_uri() + '?mode=rw', uri=True, isolation_level='IMMEDIATE',
                                 timeout=0, check_same_thread=False)
            db.execute('PRAGMA locking_mode=EXCLUSIVE')
            db.execute('PRAGMA synchronous=FULL')
            scope = identity.scope
            key = (str(identity.epoch), scope.profile, str(scope.plan), scope.repository, str(identity.store_id))
            with db:
                db.execute('BEGIN EXCLUSIVE')
                if db.execute('PRAGMA journal_mode').fetchone() != ('delete',):
                    raise BindingError('store requires SQLite rollback journal mode')
                if create:
                    for statement in _SCHEMA.values():
                        db.execute(statement)
                    db.execute('INSERT INTO identity VALUES (1, ?, ?, ?, ?, ?, ?, ?)',
                               (*key, anchor.sequence, anchor.digest))
                else:
                    cls._check_store(db, key, anchor)
            if not samestat(stat, path.stat()):
                raise BindingError('store file was replaced')
            owner = cls(db, path, stat, identity, authority)
            db = None  # The coordinator owns the still exclusively locked connection.
            return owner
        except (OSError, sqlite3.Error, ValueError, TypeError):
            raise BindingError('store unavailable, corrupt, or already owned') from None
        finally:
            if db is not None:
                db.close()

    @staticmethod
    def _check_store(db, key, anchor):
        if (db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]
                or dict(db.execute("SELECT name, sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")) != _SCHEMA):
            raise BindingError('invalid store integrity or schema')
        rows = db.execute('SELECT epoch, profile, plan, repository, store_id, sequence, digest FROM identity').fetchall()
        if len(rows) != 1 or rows[0][:5] != key:
            raise BindingError('store identity mismatch')
        saved = Anchor(*rows[0][5:])
        if not _anchor(saved):
            raise BindingError('invalid stored authority floor')
        _check_progress(saved, anchor)
        for request, objective, commit, manifest, closed in db.execute(
                'SELECT request_id, objective, commit_id, manifest, closed FROM objectives'):
            if (not _uuid_text(request) or not _uuid_text(objective) or not _commit(commit)
                    or not _hex(manifest, 64) or type(closed) is not int or closed not in (0, 1)):
                raise BindingError('invalid durable objective')
        if anchor != saved:
            db.execute('UPDATE identity SET sequence=?, digest=?', (anchor.sequence, anchor.digest))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _shutdown(self):
        db, self._db = self._db, None
        self._active.clear()
        if db is not None:
            db.close()

    def _require_process(self):
        if self._pid != getpid():
            raise BindingError('coordinator belongs to another process')

    def close(self):
        """Release exclusive ownership and discard every execution and grant."""
        self._require_process()
        with self._lock:
            self._shutdown()

    @contextmanager
    def _serialized(self, deadline=None):
        self._require_process()
        timeout = -1 if deadline is None else max(0, deadline - monotonic())
        if not self._lock.acquire(timeout=timeout):
            raise BindingError('admission deadline elapsed')
        try:
            if self._db is None:
                raise BindingError('coordinator is closed')
            try:
                if not samestat(self._stat, self._path.stat()):
                    self._shutdown()
                    raise BindingError('store file was replaced')
            except (OSError, sqlite3.Error):
                self._shutdown()
                raise BindingError('store unavailable or corrupt') from None
            yield
        finally:
            self._lock.release()

    @contextmanager
    def _operation(self):
        with self._serialized():
            try:
                yield
            except (OSError, sqlite3.Error):
                self._shutdown()
                raise BindingError('store unavailable or corrupt') from None

    def _expect(self, anchor):
        if not _anchor(anchor) or anchor != self._authority.anchor:
            raise BindingError('independent authority anchor is not current')

    def update_authority(self, registry: Registry, anchor: Anchor):
        """Install an explicitly approved registry, serialized with final admission."""
        with self._operation():
            proposed = _authority(registry, anchor, self._identity.scope)
            current = self._authority.anchor
            _check_progress(current, anchor)
            if anchor == current:
                return
            with self._db:
                self._db.execute('UPDATE identity SET sequence=?, digest=?', (anchor.sequence, anchor.digest))
            if anchor.sequence != current.sequence + 1:
                # A missed version might have revoked and then reapproved a pin.
                self._active.clear()
            else:
                for objective in [key for key, active in self._active.items()
                                  if not proposed.approves(active.execution.binding.revision)]:
                    del self._active[objective]
            self._authority = proposed

    def _require_approved(self, revision):
        if not self._authority.approves(revision):
            raise BindingError('pinned revision is not currently approved')

    def _snapshot(self, revision, snapshot):
        self._require_approved(revision)
        _verify(snapshot, self._identity.scope.repository, revision)

    def enroll(self, request: Enrollment, snapshot: Snapshot, anchor: Anchor) -> Binding:
        """Insert one pin for the whole request, or return the matching open pin."""
        with self._operation():
            self._expect(anchor)
            if (type(request) is not Enrollment or not _scope(request.scope) or request.scope != self._identity.scope
                    or not _uuid(request.request_id) or not _revision(request.revision)):
                raise BindingError('invalid enrollment identity')
            revision = request.revision
            request_id = str(request.request_id)
            row = self._db.execute('SELECT objective, commit_id, manifest, closed FROM objectives WHERE request_id=?',
                                   (request_id,)).fetchone()
            if row is not None:
                objective, commit, manifest, closed = row
                if revision != Revision(commit, manifest):
                    raise BindingError('conflicting enrollment replay')
                if closed:
                    raise BindingError('closed objective')
                self._snapshot(revision, snapshot)
                return Binding(self._identity, UUID(objective), revision)
            if revision.commit != self._authority.selection:
                raise BindingError('requested revision is not the current selection')
            self._snapshot(revision, snapshot)
            objective = uuid4()
            with self._db:
                self._db.execute('INSERT INTO objectives (request_id, objective, commit_id, manifest) VALUES (?, ?, ?, ?)',
                                 (request_id, str(objective), revision.commit, revision.manifest_sha256))
            return Binding(self._identity, objective, revision)

    def _check_binding(self, binding):
        if (type(binding) is not Binding or not _identity(binding.store) or binding.store != self._identity
                or not _uuid(binding.objective) or not _revision(binding.revision)):
            raise BindingError('invalid binding identity')

    def _durable_binding(self, binding):
        self._check_binding(binding)
        row = self._db.execute('SELECT commit_id, manifest, closed FROM objectives WHERE objective=?',
                               (str(binding.objective),)).fetchone()
        if row is None:
            raise BindingError('missing objective')
        commit, manifest, closed = row
        if binding.revision != Revision(commit, manifest):
            raise BindingError('objective revision mismatch')
        if closed:
            raise BindingError('closed objective')

    def resume(self, binding: Binding, session: UUID, turn: UUID, snapshot: Snapshot, anchor: Anchor) -> Execution:
        """Start or rebind execution of an existing pin with a fresh generation."""
        with self._operation():
            self._expect(anchor)
            self._durable_binding(binding)
            if not _uuid(session) or not _uuid(turn):
                raise BindingError('invalid session or turn identity')
            self._snapshot(binding.revision, snapshot)
            execution = Execution(binding, uuid4(), session, turn)
            self._active[binding.objective] = _Active(execution, snapshot)
            return execution

    def _execution(self, execution):
        if (type(execution) is not Execution or not _uuid(execution.generation)
                or not _uuid(execution.session) or not _uuid(execution.turn)):
            raise BindingError('invalid execution identity')
        self._check_binding(execution.binding)
        active = self._active.get(execution.binding.objective)
        if active is None or active.execution != execution:
            raise BindingError('execution is not current')
        return active

    @contextmanager
    def routing_admission(self, execution: Execution, snapshot: Snapshot, anchor: Anchor, *, deadline=None):
        """Fence routing against the exact immutable snapshot verified at resume."""
        with self._serialized(deadline):
            if deadline is not None and monotonic() >= deadline:
                raise BindingError('admission deadline elapsed')
            self._expect(anchor)
            active = self._execution(execution)
            self._require_approved(active.execution.binding.revision)
            if snapshot is not active.snapshot:
                raise BindingError('routing requires the snapshot instance verified at resume')
            if deadline is not None and monotonic() >= deadline:
                raise BindingError('admission deadline elapsed')
            yield

    def suspend(self, execution: Execution, anchor: Anchor):
        """Invalidate a generation before compaction or interruption."""
        with self._operation():
            self._expect(anchor)
            self._execution(execution)
            del self._active[execution.binding.objective]

    def close_objective(self, binding: Binding, anchor: Anchor):
        """Tombstone the pin permanently, even if its revision has been revoked."""
        with self._operation():
            self._expect(anchor)
            self._durable_binding(binding)
            with self._db:
                self._db.execute('UPDATE objectives SET closed=1 WHERE objective=?', (str(binding.objective),))
            self._active.pop(binding.objective, None)

    def _assignment(self, assignment):
        if type(assignment) is not Assignment or type(assignment.role) is not Role:
            raise BindingError('invalid assignment role or identity')
        return self._execution(assignment.execution)

    def grant(self, assignment: Assignment, paths: tuple[str, ...], snapshot: Snapshot, anchor: Anchor) -> Grant:
        """Issue a role grant restricted to the coordinator's assigned paths."""
        with self._operation():
            self._expect(anchor)
            active = self._assignment(assignment)
            self._snapshot(active.execution.binding.revision, snapshot)
            if (type(paths) is not tuple or not paths
                    or any(type(path) is not str or path not in snapshot.files for path in paths)
                    or len(set(paths)) != len(paths)):
                raise BindingError('invalid assigned paths')
            token = Grant()
            active.grants[token] = (assignment.role, paths)
            return token

    def _admit(self, assignment, token, snapshot, anchor):
        self._expect(anchor)
        active = self._assignment(assignment)
        grant = active.grants.get(token) if type(token) is Grant else None
        if grant is None or grant[0] is not assignment.role:
            raise BindingError('grant is not active for this role')
        self._snapshot(active.execution.binding.revision, snapshot)
        return active, grant[1]

    def read(self, assignment: Assignment, token: Grant, path: str, snapshot: Snapshot, anchor: Anchor) -> bytes:
        with self._operation():
            _, paths = self._admit(assignment, token, snapshot, anchor)
            if type(path) is not str or path not in paths:
                raise BindingError('path is outside the assignment')
            return snapshot.files[path]

    def handoff(self, assignment: Assignment, token: Grant, snapshot: Snapshot, anchor: Anchor) -> Packet:
        with self._operation():
            _, paths = self._admit(assignment, token, snapshot, anchor)
            return Packet(assignment, MappingProxyType({path: snapshot.files[path] for path in paths}))

    def admit_result(self, assignment: Assignment, token: Grant, payload: bytes, snapshot: Snapshot,
                     anchor: Anchor) -> AcceptedResult:
        """Finalize one result under the authority lock and consume its grant."""
        with self._operation():
            active, _ = self._admit(assignment, token, snapshot, anchor)
            if type(payload) is not bytes:
                raise BindingError('result requires immutable bytes')
            del active.grants[token]
            return AcceptedResult(assignment, payload)
