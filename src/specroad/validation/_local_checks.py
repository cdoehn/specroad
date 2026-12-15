"""Invocation-local observations of exact, already loaded project sources.

Only the live validate adapter opens this scope. Callers cannot supply a
successful check to validate_model. Nested calls get no implicit permission to
reuse results for changed documents, configuration, policy or registry bytes.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256

_ACTIVE = ContextVar('specroad_validate_local_checks', default=None)


@contextmanager
def local_checks(jobs):
    token = _ACTIVE.set(jobs if jobs > 1 else None)
    try:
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

    def bindings(self, documents):
        # The physical Markdown plan sources retain their separate native path.
        return [{'path': d.path, 'sha256': self.digests[d.path] if d.path in self.digests
                 else sha256(d.content).hexdigest()} for d in documents]


def _sources(documents):
    return tuple((d.path, d.content) for d in documents)


def project_artifacts(model, jobs):
    """Keep the native records already built by TargetModel.artifacts for this pass."""
    if jobs <= 1 or _ACTIVE.get() != jobs or model.legacy_manifest is not None:
        return model.artifacts
    from ._document_jobs import inspect_documents, worker_count
    workers = worker_count(jobs, len(model.documents))
    if workers < 2:
        return model.artifacts

    from ..migration.model_inputs import records
    sources = records(model)
    artifacts = [record.data for record in sources]
    native = sources[:len(model.documents)]
    values = {r.path: v for r, v in zip(native, artifacts)}
    rows = inspect_documents(model, values, workers)
    if rows is not None:
        registry = model.language_registry
        _ACTIVE.set(_Checked(
            _sources(model.documents), model.configuration_bytes, None if registry is None else registry.source_bytes,
            model.profile.canonical_bytes, native, {row.path: row.checksum for row in rows},
            frozenset(row.identity for row in rows if row.fields == 'clean'),
            frozenset(row.identity for row in rows if row.language == 'clean'),
            frozenset(row.path for row in rows if row.prose)))
    return artifacts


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
