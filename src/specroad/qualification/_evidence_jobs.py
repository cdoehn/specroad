"""Private local validation workers. Only owned document bytes cross the pipe."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from ..changes._evidence_runs import RecordedRuns
from ..runtime.children import ChildCleanupError, ChildContractError, run_child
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
    reports = _local_reports(None, documents, state, subjects, RecordedRuns(state), ids)
    # Exhaust every subject/contract assessment, including stale and negative
    # observations. Return only the ordered coverage of the completed work.
    checked = list(dict.fromkeys(report['evidence_id'] for report in reports))
    sys.stdout.buffer.write(_receipt(request, checked))


def _check_partition(documents, state, order, ids):
    required = {row['artifact_id'] for key in ids for row in state[key]['subjects']}
    # A missing or malformed target must be diagnosed by the ordered native path.
    sources = [documents[key] for key in sorted(required, key=order.__getitem__)]
    sources.extend(documents[key] for key in ids)
    request = json.dumps([(d.path, d.content.decode('utf-8')) for d in sources],
                         ensure_ascii=False, separators=(',', ':')).encode()
    # The same import root works for a source tree, an installation and the PYZ.
    distribution = Path(__file__).parents[2].resolve(strict=True)
    command = (sys.executable, '-I', '-S', '-B', '-c', _BOOTSTRAP, str(distribution))
    result = run_child(command, cwd=str(distribution if distribution.is_dir() else distribution.parent),
                       environment={'LANG': 'C.UTF-8'}, input_bytes=request)
    return result.returncode == 0 and result.stdout == _receipt(request, ids)


def check_partitions(documents, state, ids, jobs):
    """Run disjoint Evidence groups after the complete run-identity check."""
    workers = min(jobs, len(ids), _cpu_count() or 1)
    if workers < 2:
        return False
    order = {key: i for i, key in enumerate(state)}
    futures = []
    try:
        # Threads only own pipes. The CPU work runs in isolated interpreters.
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for i in range(workers):
                futures.append(pool.submit(_check_partition, documents, state, order, ids[i::workers]))
    except (OSError, RuntimeError):
        # Pool startup can fail after submitting part of the work.
        pass
    complete = len(futures) == workers
    # Inspect every completed job. A launch failure in one partition cannot
    # mask an unreaped process in another.
    for future in futures:
        try:
            if not future.result():
                complete = False
        except ChildCleanupError as error:
            raise OSError(error.reason) from error
        except (ChildContractError, OSError, RuntimeError, KeyError, TypeError, UnicodeError):
            complete = False
    return complete
