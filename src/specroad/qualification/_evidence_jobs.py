"""Private local validation workers. Only owned document bytes cross the pipe."""
from hashlib import sha256
import json
import os
import sys

from ..changes._evidence_runs import RecordedRuns
from ..runtime._local_jobs import interpreter, partitions, weighted_groups
from ..runtime.children import ChildCleanupError, run_child
from ..storage.json_syntax import parse_json_object
from ..validation.values import ModelDocument
from .evidence import _local_reports, _read_subjects

_BOOTSTRAP = ('import sys; sys.path.insert(0, sys.argv[1]); '
              'from specroad.qualification._evidence_jobs import _worker; _worker()')
_cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)


def _receipt(request, checked):
    return json.dumps([sha256(request).hexdigest(), checked], separators=(',', ':')).encode()


def _worker():
    request = sys.stdin.buffer.read()
    rows = json.loads(request)
    documents, state, ids = {}, {}, []
    for path, text in rows:
        raw = text.encode('utf-8')
        value = parse_json_object(raw)
        key = value['id']
        documents[key] = ModelDocument(path, raw)
        state[key] = value
        if value['artifact_type'] == 'evidence':
            ids.append(key)
    subjects = _read_subjects(documents, state)
    completed = _local_reports(None, documents, state, subjects, RecordedRuns(state), ids, publish=False)
    # Exhaust every subject/contract assessment, including stale and negative
    # observations. Return only the ordered coverage of the completed work.
    checked = list(dict.fromkeys(completed))
    sys.stdout.buffer.write(_receipt(request, checked))


def _check_partition(documents, state, order, ids):
    required = {row['artifact_id'] for key in ids for row in state[key]['subjects']}
    # A missing or malformed target must be diagnosed by the ordered native path.
    sources = [documents[key] for key in sorted(required, key=order.__getitem__)]
    sources.extend(documents[key] for key in ids)
    request = json.dumps([(d.path, d.content.decode('utf-8')) for d in sources],
                         ensure_ascii=False, separators=(',', ':')).encode()
    command, cwd = interpreter(_BOOTSTRAP)
    result = run_child(command, cwd=cwd, environment={'LANG': 'C.UTF-8'}, input_bytes=request)
    return result.returncode == 0 and result.stdout == _receipt(request, ids)


def check_partitions(documents, state, ids, jobs):
    """Run disjoint Evidence groups after the complete run-identity check."""
    workers = min(jobs, len(ids), _cpu_count() or 1)
    if workers < 2:
        return False
    order = {key: i for i, key in enumerate(state)}

    def weight(key):
        document = documents.get(key)
        subjects = state[key].get('subjects')
        # Leave missing inputs to the checked partition and ordered replay.
        return (len(document.content) if document is not None else 1) * (
            len(subjects) if type(subjects) is list else 1)

    batches = weighted_groups(ids, workers, weight)

    def check(i):
        return _check_partition(documents, state, order, batches[i])

    results = partitions(workers, check)
    return results is not None and all(results)
