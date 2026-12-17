"""Reuse completion of pure per-record checks, never their outcome as a gate."""
from ..validation._cache_snapshot import digest


def _keys(active, inputs, ids):
    # A subject can be a contract, a test or a domain artifact. Include the
    # bytes of every named source and their relative order for slot matching.
    # Do not import an old run index or scan unrelated records per Evidence.
    state = inputs.state
    bindings = {}
    for key, doc in inputs.documents.items():
        row = active.reuse.pending.get(doc.path)
        source = active.by_path.get(doc.path)
        if (row is None or row.identity != key or source is None or
                source.source_bytes != doc.content):
            return None
        bindings[key] = (doc.path, row.checksum)
    order = {key: i for i, key in enumerate(state)}
    keys = {}
    try:
        for key in ids:
            refs = {item['artifact_id'] for item in state[key]['subjects']}
            ordered = sorted(refs, key=order.__getitem__)
            keys[key] = digest([active.reuse.binding, bindings[key],
                                [bindings[ref] for ref in ordered]])
    except (TypeError, KeyError):
        return None  # preserve ordered diagnostics for unbound or malformed subjects
    return keys


def check_remaining(active, inputs, subjects, runs, ids, jobs):
    from ._evidence_jobs import check_partitions, _cpu_count
    from .evidence import _local_reports

    keys = _keys(active, inputs, ids)
    if keys is None:
        return False
    session = active.reuse
    missing = [key for key in ids if keys[key] not in session.evidence]
    workers = min(jobs, len(missing), _cpu_count() or 1)
    session.begin('evidence', len(ids), workers)
    args = inputs.documents, inputs.state
    reason = None
    if missing:
        reason = session.miss_reason
        if workers < 2 or not check_partitions(*args, missing, jobs):
            if workers >= 2:
                reason = 'worker_fallback'
            # Consume all subject/contract combinations in native order. Any
            # error escapes with the original diagnostic and nothing is saved.
            from ..runtime._validation_activity import confirmed_items
            ordered = confirmed_items('evidence', missing, offset=len(ids) - len(missing))
            for _ in _local_reports(inputs.model, *args, subjects, runs, ordered, publish=False):
                pass
    session.completed.update(keys.values())
    session.end('evidence', len(ids), len(ids) - len(missing), reason)
    return True
