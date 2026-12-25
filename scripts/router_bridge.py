"""Offline adapter from objective pins to the router's injected resolver contract."""

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import json
from threading import Lock
from types import MappingProxyType
from weakref import WeakKeyDictionary

from .objective_bindings import BindingError, Execution, Snapshot


_APPROVED_ROUTES = {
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
APPROVED_ROUTING = json.dumps(_APPROVED_ROUTES, sort_keys=True, separators=(',', ':')).encode('utf-8')


class _Ticket:
    __slots__ = ('__weakref__',)


class _ReadProof:
    __slots__ = ('__weakref__',)


@dataclass(frozen=True, slots=True, repr=False)
class _Bound:
    execution: Execution
    snapshot: Snapshot
    session_id: str
    turn_id: str
    routes: MappingProxyType


@dataclass(frozen=True, slots=True, repr=False)
class _Read:
    ticket: _Ticket
    tool_call_id: str
    path: str


def _routes(snapshot):
    if type(snapshot) is not Snapshot or snapshot.routing != APPROVED_ROUTING:
        raise BindingError('snapshot routing does not match the approved map')
    routes = {}
    for area, (path, title) in _APPROVED_ROUTES.items():
        if path not in snapshot.files:
            raise BindingError('snapshot is missing an approved route source')
        parts = path.split('/')
        skill = parts[1] if parts[0] == 'skills' else None
        reference = '/'.join(parts[2:]) if skill is not None and parts[2] == 'references' else None
        routes[area] = (path, title, snapshot.files[path], skill, reference)
    return MappingProxyType(routes)


class RouterBridge:
    """Process-local adapter for a trusted owner, not a host or a tool loader."""

    def __init__(self, coordinator, current_anchor):
        self._coordinator = coordinator
        self._current_anchor = current_anchor
        self._lock = Lock()
        self._tickets = WeakKeyDictionary()
        self._proofs = WeakKeyDictionary()

    def bind(self, execution, snapshot, *, session_id, turn_id):
        """Associate the host's exact callback IDs with this original execution."""
        if any(type(value) is not str or not value for value in (session_id, turn_id)):
            raise BindingError('missing external execution identity')
        routes = _routes(snapshot)
        anchor = self._current_anchor()
        with self._coordinator.routing_admission(execution, snapshot, anchor):
            ticket = _Ticket()
            bound = _Bound(execution, snapshot, session_id, turn_id, routes)
        with self._lock:
            self._tickets[ticket] = bound
        return ticket

    @contextmanager
    def admit(self, ticket, session_id, turn_id, *, deadline):
        with self._lock:
            bound = self._tickets.get(ticket) if type(ticket) is _Ticket else None
        if (bound is None or type(session_id) is not str or type(turn_id) is not str
                or (session_id, turn_id) != (bound.session_id, bound.turn_id)):
            yield None
            return
        anchor = self._current_anchor()
        with ExitStack() as stack:
            try:
                stack.enter_context(self._coordinator.routing_admission(
                    bound.execution, bound.snapshot, anchor, deadline=deadline))
            except BindingError:
                yield None
                return
            yield bound.execution.generation.hex, bound.routes

    def attest_read(self, ticket, *, session_id, turn_id, tool_call_id, path):
        """Trusted loader only: attest an original read from the pinned snapshot.

        Call using loader provenance, never based on the tool result or its args.
        This does not read or authorize a file, and does not attest documentation.
        """
        if type(tool_call_id) is not str or not tool_call_id or type(path) is not str:
            raise BindingError('invalid read identity')
        with self.admit(ticket, session_id, turn_id, deadline=None) as resolved:
            if resolved is None or not any(route[0] == path and route[3] is not None
                                           for route in resolved[1].values()):
                raise BindingError('read does not have an active native source')
        proof = _ReadProof()
        with self._lock:
            self._proofs[proof] = _Read(ticket, tool_call_id, path)
        return proof

    def read_path(self, ticket, provenance, tool_call_id):
        with self._lock:
            read = self._proofs.get(provenance) if type(provenance) is _ReadProof else None
        if read is not None and read.ticket is ticket and read.tool_call_id == tool_call_id:
            return read.path
        return None
