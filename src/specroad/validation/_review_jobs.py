"""Appendix J hash comparisons over already admitted native JSON sources.

Only content digests survive a pass. History, provenance, validity and the
winning review are always evaluated against the current observation.
"""
import json
import os
import sys

from ..graph._review_projection import content_hash
from ..runtime._local_jobs import interpreter, partitions, weighted_groups
from ..runtime.children import run_child
from ._document_jobs import _encode, _receipt, _SHA
from ._inventory import current_inventory

_BOOTSTRAP = ('import sys; sys.path.insert(0, sys.argv[1]); '
              'from specroad.validation._review_jobs import _worker; _worker()')
_cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)
_MIN_RELATIONS_PER_JOB = 1024


def _hashes(record):
    return [record['relation_content_sha256'], record['source_context_sha256'],
            record['target_context_sha256']]


def _compare(digest, source, target, history):
    expected = [digest, source, target]
    return [row == expected for row in history]


def _digest(edge):
    # A two-field projection is private to this protocol. A stored relation
    # always includes its scheme, type, target, identities and extensions.
    if len(edge) == 2 and 'content_sha256' in edge:
        return edge['content_sha256']
    return content_hash(edge)


def _inspect(request):
    rows = []
    for edge, source, target, history in json.loads(request):
        digest = _digest(edge)
        rows.append([edge['relation_id'], digest, _compare(digest, source, target, history)])
    return _receipt(request, rows)


def _worker():
    sys.stdout.buffer.write(_inspect(sys.stdin.buffer.read()))


def _partition(batch):
    request = _encode(batch)
    command, cwd = interpreter(_BOOTSTRAP)
    result = run_child(command, cwd=cwd, environment={'LANG': 'C.UTF-8'}, input_bytes=request)
    if result.returncode != 0:
        return None
    _, rows = json.loads(result.stdout)
    if type(rows) is not list or len(rows) != len(batch) or _receipt(request, rows) != result.stdout:
        return None
    for row, (edge, source, target, history) in zip(rows, batch):
        if type(row) is not list or len(row) != 3:
            return None
        identity, digest, flags = row
        if (identity != edge['relation_id'] or type(digest) is not str or not _SHA.fullmatch(digest)
                or (len(edge) == 2 and digest != edge['content_sha256'])
                or type(flags) is not list or any(type(flag) is not bool for flag in flags)
                or flags != _compare(digest, source, target, history)):
            return None
    return rows


def review_matches(ordered, index, histories):
    active = current_inventory()
    if active is None:
        return {}
    owned = {source.identity.id for source in ordered if active.owns(source)}
    pending, keys, matches = [], {}, {}
    for source in ordered:
        if source.identity.id not in owned:
            continue
        for relation in source.relations:
            if relation.target not in owned:
                continue
            identity = relation.identity.id
            if active.authoring and identity not in histories:
                # There is no stored claim to compare. _status still checks
                # membership, endpoints, direction and canonical structure.
                continue
            key = (source.path, identity)
            left, right = active.endpoint(source), active.endpoint(index[relation.target])
            history = [_hashes(row) for row in histories.get(identity, ())]
            if key in active.relations:
                matches[identity] = _compare(active.relations[key], left, right, history)
            else:
                keys[identity] = key
                digest = active.edge_hashes.get(key)
                edge = (relation.data if digest is None else
                        {'relation_id': identity, 'content_sha256': digest})
                pending.append((edge, left, right, history))

    workers = min(active.jobs, _cpu_count() or 1, len(pending) // _MIN_RELATIONS_PER_JOB)
    if workers < 2:
        for edge, left, right, history in pending:
            identity = edge['relation_id']
            digest = _digest(edge)
            active.relations[keys[identity]] = digest
            matches[identity] = _compare(digest, left, right, history)
        return matches

    batches = weighted_groups(pending, workers, lambda row: 1 + len(row[3]))
    groups = partitions(workers, lambda i: _partition(batches[i]))
    if groups is None or any(group is None for group in groups):
        active.jobs = 1
        return {}  # replay the complete original observation, including contexts
    for group in groups:
        for identity, digest, flags in group:
            active.relations[keys[identity]] = digest
            matches[identity] = flags
    return matches
