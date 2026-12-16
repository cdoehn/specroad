"""Pre-reuse orchestration with the same native parsers, workers and assessors."""
from contextlib import contextmanager
from copy import deepcopy

from specroad.changes._evidence_runs import RecordedRuns
from specroad.qualification.evidence import _read_subjects, _local_reports
from specroad.validation._inventory import inventory
from specroad.validation._local_checks import _ACTIVE, _Checked, _sources, _confirmed_declarations


@contextmanager
def local_checks(jobs, model):
    token = _ACTIVE.set(None)
    try:
        with inventory(model, jobs) as active:
            if active is not None and jobs > 1:
                if len(model.plan_sources) > 1:
                    from specroad.validation._plan_jobs import prepare_plans
                    prepare_plans(active, model)
                _prepare(model, active)
            yield
    finally:
        _ACTIVE.reset(token)


def _prepare(model, active):
    """Make observations available before the first native scope calculation."""
    from specroad.validation._document_jobs import inspect_documents, worker_count
    workers = worker_count(active.jobs, len(model.documents))
    if workers < 2:
        return

    native = tuple(active.by_path[d.path] for d in model.documents)
    values = {r.path: r.data for r in native}
    rows = inspect_documents(model, values, workers)
    if rows is None or not _confirmed_declarations(model, rows):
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
        {row.path: row.targets for row in rows},
        {row.identity: (*row.declaration, row.language == 'clean')
         for row in rows if row.declaration is not None}))


def check_evidence(inputs, *, jobs):
    """Validation needs every assessment but does not publish this intermediate list."""
    for _ in _reports(inputs, jobs=jobs, publish=False):
        pass


def _reports(inputs, *, jobs, publish=True):
    model, documents, state = inputs.model, inputs.documents, inputs.state
    # Validate even unreferenced test and contract records before partitioning.
    subjects = _read_subjects(documents, state)
    runs = RecordedRuns(state)
    ids = sorted(key for key, value in state.items() if value['artifact_type'] == 'evidence')
    if (jobs > 1 and len(ids) > 1 and runs.consistent
            and getattr(model, 'legacy_manifest', None) is None):
        from specroad.qualification._evidence_jobs import check_partitions
        if check_partitions(documents, state, ids, jobs):
            return
    # History, conflicting runs and any unsuccessful worker attempt use the
    # original global order. A later partition cannot decide the first error.
    yield from _local_reports(model, documents, state, subjects, runs, ids, publish=publish)
