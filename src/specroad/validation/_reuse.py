"""Invocation-only control of persistent reuse. No gate or result is persisted."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
import unicodedata

from ._cache_store import Store, CacheMiss

_CURRENT = ContextVar('specroad_validation_reuse', default=None)
_FORMAT = 'validation-units-v1'
_OPTIONAL = (OSError, ValueError, TypeError, OverflowError, RecursionError, MemoryError)


def _encode(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def _snapshot(data, limit):
    encoder = json.JSONEncoder(separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    buffer = bytearray()
    for chunk in encoder.iterencode(data):
        encoded = chunk.encode()
        if len(encoded) > limit - len(buffer):
            raise CacheMiss('write_budget')
        buffer.extend(encoded)
    return buffer


def digest(value):
    return sha256(_encode(value)).hexdigest()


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
    protected = [invocation.resolved.project_root]
    for name, service in vars(invocation.restore_services).items():
        if service is None:
            continue
        if name != 'code_source' or type(service) is not ProjectCodeSource:
            raise CacheMiss('host_provider')
        protected.append(service.root)
    policy = resolve_resource_policy({k: flags[k] for k in RESOURCE_OPTIONS if k in flags})
    limits = policy['effective_budgets']
    limit = min(limits['persistent_cache_read']['value'], limits['memory']['value'] // 8,
                limits['scratch']['value'])
    directory = (invocation.resolved.working_directory or Path.cwd()) / flags['--cache-dir']
    return Store(directory, protected, limit)


class Session:
    def __init__(self, invocation):
        self.mode = invocation.options.get('--cache', 'off')
        self.configuration = invocation.options.get('--configuration')
        self.status = 'off'
        self.store = None
        self.events = []
        self.rows = {}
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

    def load(self, model):
        if self.store is None:
            return False
        if model is None or model.legacy_manifest is not None:
            self.status = 'unsupported_scope'
            return False
        registry = model.language_registry
        try:
            self.binding = digest([_FORMAT, _tool(), self.configuration,
                sha256(model.configuration_bytes).hexdigest(),
                sha256(model.profile.canonical_bytes).hexdigest(),
                None if registry is None else sha256(registry.source_bytes).hexdigest()])
        except (CacheMiss, *_OPTIONAL):
            self.status = 'unknown_build'
            return False
        try:
            # Authenticate the complete bounded byte stream before decoding it.
            data = json.loads(self.store.load())
            if (not isinstance(data, dict) or set(data) != {'binding', 'rows', 'evidence'}
                    or data['binding'] != self.binding or type(data['rows']) is not dict
                    or type(data['evidence']) is not list
                    or not all(type(key) is str for key in data['evidence'])):
                raise CacheMiss('incompatible')
            self.evidence = set(data['evidence'])
            self.rows = data['rows']
            self.status = 'loaded'
        except FileNotFoundError:
            self.status = 'missing'
        except CacheMiss as error:
            self.status = str(error)
        except _OPTIONAL:
            self.status = 'unavailable'
        return True

    def begin(self, name, total, jobs):
        self.events.append(dict(phase=name, event='start', total=total, done=0, jobs=jobs))

    def end(self, name, total, hits, reason=None):
        self.events.append(dict(phase=name, event='end', total=total, done=total, jobs=0,
                                hits=hits, recomputed=total-hits, fallback=reason))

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
                data = {'binding': self.binding, 'rows': self.pending,
                        'evidence': sorted(self.completed)}
                self.store.save(_snapshot(data, self.store.limit))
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
