"""One-shot validate workers over owned bytes. No project paths or services."""
from hashlib import sha256
import json
import os
import sys

from ..runtime._local_jobs import interpreter, partitions, weighted_groups
from ..runtime.children import run_child
from ._document_jobs import _encode, _receipt

_BOOTSTRAP = ('import sys; sys.path.insert(0, sys.argv[1]); '
              'from specroad.validation._phase_jobs import _worker; _worker()')
_cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)


def worker_count(limit, size, minimum):
    return min(limit, _cpu_count() or 1, size // minimum)


def _inspect(request):
    phase, common, batch = json.loads(request)
    if phase == 'plans':
        from ._plan_jobs import inspect_plans
        rows = inspect_plans(common, batch)
    elif phase == 'formal':
        from ._formal_batch import inspect_candidates
        rows = inspect_candidates(common, batch)
    elif phase == 'lint':
        from ._lint_jobs import inspect_rules
        rows = inspect_rules(common, batch)
    else:
        raise ValueError('unknown validation phase')
    return _receipt(request, rows)


def _worker():
    sys.stdout.buffer.write(_inspect(sys.stdin.buffer.read()))


def confirmation(item, outcome):
    return [item[0], sha256(_encode([item, outcome])).hexdigest(), outcome]


def _partition(phase, common, batch):
    request = _encode([phase, common, batch])
    command, cwd = interpreter(_BOOTSTRAP)
    result = run_child(command, cwd=cwd, environment={'LANG': 'C.UTF-8'}, input_bytes=request)
    if result.returncode:
        return None
    _, rows = json.loads(result.stdout)
    if type(rows) is not list or len(rows) != len(batch) or _receipt(request, rows) != result.stdout:
        return None
    for item, row in zip(batch, rows):
        if (type(row) is not list or len(row) != 3 or row != confirmation(item, row[2])
                or type(row[2]) is not str):
            return None
        if phase != 'plans' and row[2] not in ('clean', 'repeat'):
            return None
    return rows


def observe(phase, common, items, workers, weight):
    """Keep the original order at the caller. Never admit a partial phase."""
    groups = weighted_groups(items, workers, weight)
    results = partitions(workers, lambda i: _partition(phase, common, groups[i]))
    if results is None or any(rows is None for rows in results):
        return None
    by_id = {key: outcome for rows in results for key, _, outcome in rows}
    return by_id if len(by_id) == len(items) else None
