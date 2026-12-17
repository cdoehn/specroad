"""One-hop dependencies of reusable local checks in the live inventory.

Global membership, reachability, review and evidence decisions are always
computed from the complete current inputs. There is no cached graph closure.
"""
from hashlib import sha256
import json

from . import _document_jobs
from ._model_checks import _declared_targets

_UNRESOLVED = (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError, MemoryError)


def neighborhoods(documents, values, binding):
    """Bind ordinary rows to plans and to their incoming and outgoing links.

    Traverse sources in native order. Hash a neighbor once and include its
    binding per edge. A high-degree vertex never expands into a clique.
    """
    sources, links, relations = {}, {}, {}
    seed = sha256(binding.encode('ascii'))
    for doc in documents:
        data = values[doc.path]
        key = data['id']
        if key in sources:
            return None
        sources[key] = (doc.path, sha256(doc.content).hexdigest())
        # Evidence file inspection consumes only the document and its endpoint
        # flag. confirm_rows rechecks both. Keep this source in every other
        # record's neighborhood and assess its subjects in _evidence_reuse.
        if data['artifact_type'] != 'evidence':
            links[key] = seed.copy()
        for edge in data['relations']:
            name = edge['relation_id']
            if name in relations:
                return None
            relations[name] = (key, edge['target'])

    def connect(left, label, right):
        # The same ordered tuple distinguishes both directions, including
        # when only the other endpoint changed its path or contents.
        payload = json.dumps([left, sources[left], label, right, sources.get(right)],
                             ensure_ascii=False, separators=(',', ':')).encode()
        mark = sha256(payload).digest()
        if left in links:
            links[left].update(mark)
        if right in links:
            links[right].update(mark)

    for data in values.values():
        key = data['id']
        for edge in data['relations']:
            connect(key, ['relation', edge['relation_id']], edge['target'])
        for target, pointer, kind in _declared_targets(data):
            connect(key, ['field', pointer, kind], target)
        if data['artifact_type'] == 'relation_review':
            for endpoint in relations[data['relation_id']]:
                connect(key, ['review', data['relation_id']], endpoint)
    return {path: links[key].hexdigest() if key in links else 'evidence-file'
            for key, (path, _) in sources.items()}


def _match(model, values, endpoints, rows, dependencies):
    hits, missing = {}, []
    for doc in model.documents:
        item = rows.get(doc.path)
        match = None
        if type(item) is list and len(item) == 2 and item[0] == dependencies[doc.path]:
            try:
                match = _document_jobs.confirm_rows(model, (doc,), values, endpoints, [item[1]])
            except (TypeError, KeyError, ValueError, IndexError, RecursionError):
                pass
        if match:
            hits[doc.path] = match[0]
        else:
            missing.append(doc)
    return hits, missing


def reuse_documents(model, values, jobs, session):
    """Admit only local facts. Rediscover current endpoints in both directions."""
    try:
        dependencies = neighborhoods(model.documents, values, session.binding)
        if dependencies is None:
            return None
        endpoints = _document_jobs.relation_endpoints(values)
    except _UNRESOLVED:
        # Unknown or ill-formed references belong to the native diagnostic path.
        return None
    session.dependencies = dependencies
    count = sum(value['id'] in endpoints for value in values.values())
    by_path, missing = _match(model, values, endpoints, session.rows, dependencies)
    session.rows.clear()
    workers = _document_jobs.worker_count(jobs, len(missing))
    active = max(workers, 1) if missing else 0
    session.begin('artifacts', len(values), active)
    session.begin('contexts', count, active if count else 0)
    try:
        fresh = _document_jobs.inspect_remaining(model, missing, values, workers, endpoints)
    except _UNRESOLVED:
        # The speculative local pass cannot decide which error the CLI reports.
        return None
    if fresh is None:
        return None
    reason = session.miss_reason if missing else None
    context_hits = sum(row.context is not None for row in by_path.values())
    session.end('contexts', count, context_hits, reason if context_hits < count else None)
    session.end('artifacts', len(values), len(by_path), reason)
    by_path.update((row.path, row) for row in fresh)
    return [by_path[doc.path] for doc in model.documents]
