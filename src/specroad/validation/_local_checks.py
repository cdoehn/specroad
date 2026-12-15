"""Invocation-local observations of exact, already loaded project sources.

Only the live validate adapter opens this scope. Callers cannot supply a
successful check to validate_model. Nested calls get no implicit permission to
reuse results for changed documents, configuration, policy or registry bytes.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256

from ._inventory import inventory

_ACTIVE = ContextVar('specroad_validate_local_checks', default=None)


@contextmanager
def local_checks(jobs, model):
    token = _ACTIVE.set(None)
    try:
        with inventory(model, jobs) as active:
            if active is not None and jobs > 1:
                _prepare(model, active)
            yield
    finally:
        _ACTIVE.reset(token)


@dataclass(frozen=True)
class _Checked:
    documents: tuple
    configuration: bytes
    registry: bytes | None
    profile: bytes
    records: tuple
    digests: dict
    clean_fields: frozenset
    clean_languages: frozenset
    prose: frozenset
    targets: dict

    def bindings(self, documents):
        # The physical Markdown plan sources retain their separate native path.
        return [{'path': d.path, 'sha256': self.digests[d.path] if d.path in self.digests
                 else sha256(d.content).hexdigest()} for d in documents]


def _sources(documents):
    return tuple((d.path, d.content) for d in documents)


def _prepare(model, active):
    """Make observations available before the first native scope calculation."""
    from ._document_jobs import inspect_documents, worker_count
    workers = worker_count(active.jobs, len(model.documents))
    if workers < 2:
        return

    native = tuple(active.by_path[d.path] for d in model.documents)
    values = {r.path: r.data for r in native}
    rows = inspect_documents(model, values, workers)
    if rows is None:
        active.jobs = 1
        return
    active.accept(rows)
    registry = model.language_registry
    _ACTIVE.set(_Checked(
        _sources(model.documents), model.configuration_bytes, None if registry is None else registry.source_bytes,
        model.profile.canonical_bytes, deepcopy(native), {row.path: row.checksum for row in rows},
        frozenset(row.identity for row in rows if row.fields == 'clean'),
        frozenset(row.identity for row in rows if row.language == 'clean'),
        frozenset(row.path for row in rows if row.prose),
        {row.path: row.targets for row in rows}))


def matching(documents, profile, resources):
    checks = _ACTIVE.get()
    if (type(checks) is _Checked and profile is not None and resources is not None
            and checks.documents == _sources(documents) and checks.profile == profile.canonical_bytes
            and checks.configuration == resources.configuration_bytes
            and checks.registry == (None if resources.registry is None else resources.registry.source_bytes)):
        return checks
    return None


def checked_prose(model):
    checks = _ACTIVE.get()
    return checks.prose if type(checks) is _Checked and checks.documents == _sources(model.documents) else frozenset()
