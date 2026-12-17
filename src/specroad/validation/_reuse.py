"""Invocation-only control of persistent reuse. No gate or result is persisted."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys
import unicodedata

from ._cache_snapshot import decode_snapshot, digest, encode_snapshot, snapshot_bindings
from ._cache_store import CacheMiss, Store

_CURRENT = ContextVar('specroad_validation_reuse', default=None)
_OPTIONAL = (OSError, ValueError, TypeError, OverflowError, RuntimeError, MemoryError)


def _tool():
    from .. import __version__, _build
    from ..runtime.distribution import distribution_identity
    recorded = distribution_identity(_build.BUILD_METADATA, loader=_build.__loader__)
    code = recorded['build_sha256']
    if not code:
        # A development checkout has no sealed build ID. Bind all implementation
        # bytes, including modules implementing schemas, policies and adapters.
        root = Path(__file__).resolve().parents[1]
        sources = sorted(root.rglob('*.py'))
        if Path(__file__).resolve() not in sources:
            raise CacheMiss('unknown_build')
        code = digest([(p.relative_to(root).as_posix(), sha256(p.read_bytes()).hexdigest())
                       for p in sources])
    return [__version__, code, sys.implementation.name, tuple(sys.version_info),
            unicodedata.unidata_version]


def _store(invocation):
    from ..authoring.code_qualification import ProjectCodeSource
    from ..runtime.budget_policy import RESOURCE_OPTIONS, resolve_resource_policy
    flags = invocation.options
    if flags.get('--partial'):
        raise CacheMiss('partial')
    if '--cache-dir' not in flags:
        raise CacheMiss('no_directory')
    if invocation.migration_gates or invocation.publication_authority is not None:
        raise CacheMiss('host_provider')
    protected = [invocation.resolved.project_root]
    for name, service in vars(invocation.restore_services).items():
        if service is None:
            continue
        if (name != 'code_source' or type(service) is not ProjectCodeSource or
                service.checkout is None or '--code-root' not in flags):
            raise CacheMiss('host_provider')
        protected.append(service.checkout.boundary.root)
    policy = resolve_resource_policy({k: flags[k] for k in RESOURCE_OPTIONS if k in flags})
    limits = policy['effective_budgets']
    limit = min(limits['persistent_cache_read']['value'], limits['memory']['value'] // 8,
                limits['scratch']['value'])
    directory = (invocation.resolved.working_directory or Path.cwd()) / flags['--cache-dir']
    return Store(directory, protected, limit)


class Session:
    def __init__(self, invocation):
        self.mode = invocation.options.get('--cache', 'off')
        self.policy = dict(invocation.resolved.values)
        self.status = 'off'
        self.store = None
        self.events = []
        self.rows = {}
        self.dependencies = {}
        self.evidence = set()
        self.pending = {}
        self.completed = set()
        self.published = False
        if self.mode != 'off':
            try:
                self.store = _store(invocation)
            except CacheMiss as error:
                self.status = str(error)
            except _OPTIONAL:
                self.status = 'unavailable'

    def load(self, model, inventory):
        if self.store is None:
            return False
        if inventory is None or model is None or model.legacy_manifest is not None:
            self.status = 'unsupported_scope'
            return False
        try:
            self.file_binding, self.binding = snapshot_bindings(
                model, inventory, self.policy, self.store.sources, _tool())
        except (CacheMiss, *_OPTIONAL):
            self.status = 'unknown_build'
            return False
        try:
            # Authenticate the complete bounded byte stream before decoding it.
            self.rows, self.evidence = decode_snapshot(self.store.load(), self.file_binding)
            self.status = 'loaded'
        except FileNotFoundError:
            self.status = 'missing'
        except CacheMiss as error:
            self.status = str(error)
        except _OPTIONAL:
            self.status = 'unavailable'
        return True

    @property
    def miss_reason(self):
        return 'input_changed_or_new' if self.status == 'loaded' else self.status

    def begin(self, name, total, jobs):
        from ..runtime._validation_activity import cache_boundary
        self.events.append(dict(phase=name, event='start', total=total, done=0, jobs=jobs))
        if name != 'evidence':
            cache_boundary(self.events[-1])

    def end(self, name, total, hits, reason=None):
        self.events.append(dict(phase=name, event='end', total=total, done=total, jobs=0,
                                hits=hits, recomputed=total-hits, fallback=reason))

    def documents_ready(self, accepted):
        # Document results are still speculative until declaration checks finish.
        from ..runtime._validation_activity import cache_boundary
        pending = {e['phase']: e for e in self.events if e['phase'] in ('contexts', 'artifacts')}
        for event in reversed(tuple(pending.values())):
            if accepted and event['event'] == 'end':
                cache_boundary(event)
            else:
                cache_boundary(dict(event, event='end', done=0, fallback='discarded'))

    def finish(self, result):
        # A failed speculative pass admits no work. Preserve its real start
        # and distinguish it from the fresh fallback performed by the gates.
        open_phases = {}
        for event in self.events:
            if event['event'] == 'start':
                open_phases[event['phase']] = event
            else:
                open_phases.pop(event['phase'], None)
        for start in reversed(tuple(open_phases.values())):
            self.events.append(dict(start, event='end', jobs=0, hits=0, recomputed=0,
                                    fallback='discarded'))
        if (self.mode == 'read-write' and self.store is not None and self.pending
                and result.complete and result.status.value == 'success'):
            try:
                self.store.save(encode_snapshot(self.file_binding, self.dependencies, self.pending,
                                                self.completed, self.store.limit))
                self.published = True
            except CacheMiss as error:
                self.status = str(error)
            except _OPTIONAL:
                self.status = 'write_failed'
        info = dict(mode=self.mode, status=self.status, published=self.published,
                    phases=self.events)
        return replace(result, details={**result.details, 'validation_cache': info})


def current():
    return _CURRENT.get()


@contextmanager
def session(invocation):
    selected = Session(invocation) if '--cache' in invocation.options else None
    token = _CURRENT.set(selected)
    try:
        yield selected
    finally:
        _CURRENT.reset(token)
