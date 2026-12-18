"""Invocation-local observations of exact, already loaded project sources.

The live validate and batch adapters open this scope. Callers cannot supply a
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
def local_checks(jobs, model, *, authoring=False):
    token = _ACTIVE.set(None)
    try:
        with inventory(model, jobs) as active:
            from ._reuse import current
            # A proposed target is private to this qualification. Never read or
            # populate the live validator's persistent cache from authoring.
            session = None if authoring else current()
            if active is not None:
                active.authoring = authoring
            reuse = session if session is not None and session.load(model, active) else None
            if active is not None and (jobs > 1 or reuse is not None):
                if jobs > 1 and len(model.plan_sources) > 1:
                    from ._plan_jobs import prepare_plans
                    prepare_plans(active, model)
                from ..runtime._validation_activity import phase
                with phase('preparation'):
                    _prepare(model, active, reuse)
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
    declarations: dict

    def bindings(self, documents):
        # The physical Markdown plan sources retain their separate native path.
        return [{'path': d.path, 'sha256': self.digests[d.path] if d.path in self.digests
                 else sha256(d.content).hexdigest()} for d in documents]


def _sources(documents):
    return tuple((d.path, d.content) for d in documents)


def _prepare(model, active, reuse):
    """Make observations available before the first native scope calculation."""
    from ._document_jobs import inspect_documents, worker_count
    workers = worker_count(active.jobs, len(model.documents))
    if workers < 2 and reuse is None:
        return

    native = tuple(active.by_path[d.path] for d in model.documents)
    values = {r.path: r.data for r in native}
    if active.authoring:
        from ._document_jobs import inspect_remaining, reviewed_endpoints
        rows = inspect_remaining(model, model.documents, values, workers, reviewed_endpoints(values))
    elif reuse is None:
        rows = inspect_documents(model, values, workers)
    else:
        from ._cache_inputs import reuse_documents
        rows = reuse_documents(model, values, active.jobs, reuse)
    if rows is None or not _confirmed_declarations(model, rows):
        active.jobs = 1
        if reuse is not None:
            reuse.documents_ready(False)
            reuse.status = 'serial_fallback'
        return
    if reuse is not None:
        active.reuse = reuse
        reuse.pending = {row.path: row for row in rows}
    active.accept(rows)
    if reuse is not None:
        reuse.documents_ready(True)
    registry = model.language_registry
    _ACTIVE.set(_Checked(
        _sources(model.documents), model.configuration_bytes, None if registry is None else registry.source_bytes,
        model.profile.canonical_bytes, deepcopy(native), {row.path: row.checksum for row in rows},
        frozenset(row.identity for row in rows if row.fields == 'clean'),
        frozenset(row.identity for row in rows if row.language == 'clean'),
        frozenset(row.path for row in rows if row.prose),
        {row.path: row.targets for row in rows},
        {row.identity: (*row.declaration, row.language == 'clean')
         for row in rows if row.declaration is not None}))


def _confirmed_declarations(model, rows):
    """Reconcile normalization once per distinct active language, across workers."""
    from ..languages.policy import evaluate_language
    from ..model.language_policy import LanguagePolicy
    registry = model.language_registry
    if registry is None:
        return True
    policy = LanguagePolicy(model.configuration.data.get('language_policy', {}))
    expected = {}
    for row in rows:
        if row.declaration is None:
            continue
        tag, canonical, comparison = row.declaration
        if tag not in expected:
            result = evaluate_language(tag, policy=policy, registry=registry)
            expected[tag] = (result['assessment'].get('canonical'), result['comparison_key'],
                             'repeat' if result['diagnostics'] else 'clean')
        if (canonical, comparison, row.language) != expected[tag]:
            return False
    return True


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
