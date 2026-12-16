"""Duration-balanced GitHub jobs for an already fixed development selection."""
import heapq
import math
from statistics import median_high

from ._apply_registry import partition_metadata
from .ci_packages import digest, merge_planned_packages, require, selected_pairs
from .commit_tests import SCOPE
from .common import json_bytes, read_object
from .host_execution import DEFAULT_WORKER_LIMIT, validate_resources
from .worker_order import UNKNOWN_DURATION_NS, worker_order


def balanced_shards(tests, runners, workers):
    """Assign the longest remaining test to the least loaded virtual worker.

    Break idle ties across hosts first. Rebalance each host's contiguous xdist
    queues after assigning it a set of tests. No test is split or replicated.
    """
    require(tests and type(runners) is int and 1 <= runners <= 256
            and type(workers) is int and workers > 0, 'Invalid development matrix size')
    count = min(len(tests), runners)
    lanes = [(0, lane, job) for lane in range(workers) for job in range(count)]
    groups = [[] for _ in range(count)]
    for index in sorted(range(len(tests)), key=lambda i: (-tests[i]['estimate_ns'], tests[i]['nodeid'])):
        load, lane, job = lanes[0]
        groups[job].append(index)
        heapq.heapreplace(lanes, (load + tests[index]['estimate_ns'], lane, job))
    shards = []
    for job, indices in enumerate(groups):
        order, duration = worker_order(indices, tests, workers)
        shards.append(dict(shard=job, tests=order, estimated_seconds=math.ceil(duration / 1e9)))
    return shards


def estimated_tests(catalog, snapshot, selected):
    """Use comparable tests for cold starts without manufacturing measurements."""
    latest = {row['test_id']: row['duration_ns'] for row in snapshot['tests']}
    peaks = {}
    for node, identity in catalog['nodeid_to_test_id'].items():
        duration = latest[identity]
        if duration is not None:
            file = node.split('::', 1)[0]
            peaks[file] = max(peaks.get(file, 1), duration)
    fallback = median_high(peaks.values()) if peaks else UNKNOWN_DURATION_NS
    tests = []
    for node, identity in sorted(selected.items()):
        estimate = latest[identity]
        if estimate is None:
            estimate = peaks.get(node.split('::', 1)[0], fallback)
        tests.append(dict(nodeid=node, test_id=identity, estimate_ns=max(1, estimate)))
    return tests


def package_plan(matrix, catalog, snapshot, selected, receipt):
    context = matrix['context']
    resources = validate_resources(matrix['host_resources'])
    require(not resources['nested'] and resources['worker_limit'] == DEFAULT_WORKER_LIMIT
            and resources['workers'] == min(DEFAULT_WORKER_LIMIT, resources['available_cpus']),
            'Expected an outer development runner')
    tests = estimated_tests(catalog, snapshot, selected)
    shards = balanced_shards(tests, matrix['runners'], resources['workers'])
    bindings = dict(source_sha256=catalog['source_sha256'], collection_sha256=digest(catalog),
                    snapshot_sha256=digest(snapshot), selection_sha256=receipt['selection_sha256'])
    plan = dict(format_version=2, kind='specroad-dev-packages-v2', context=context,
                rules=dict(workers=resources['workers'], overhead_seconds=0, runners=matrix['runners']),
                host_resources=resources, bindings=bindings, tests=tests, shards=shards)
    return dict(plan, plan_sha256=digest(plan))


def matrix_reports(directory, matrix, catalog, snapshot, selected, required, runtime, registry, receipt):
    """Rebuild the assignment from the native union before accepting any parts."""
    plan = package_plan(matrix, catalog, snapshot, selected, receipt)
    require((directory / 'packages.json').read_bytes() == json_bytes(plan), 'Changed development plan')
    parts = directory / 'parts'
    require({p.name for p in parts.iterdir()} == {str(s['shard']) for s in plan['shards']},
            'Missing or foreign development packages')
    results = []
    for shard in plan['shards']:
        job = shard['shard']
        result, _ = read_object(parts / str(job) / 'package-result.json')
        require(result['shard'] == job, 'Misplaced package receipt')
        results.append(result)
    observed, _ = merge_planned_packages(plan, results)
    require(observed['nodeid_to_test_id'] == selected, 'Incomplete development selection')
    binding = receipt['selection_binding']
    sequence = binding['commit_sequence']
    head = binding['base_commit']
    require(plan['context']['sha'] == head and plan['context']['sequence'] == sequence,
            'Package context differs from selection')
    report = {**partition_metadata(registry, sequence), **receipt, 'format_version': 6,
              'test_scope': SCOPE, 'full_suite_passed': None, 'selected_passed': True,
              'source_sha256': catalog['source_sha256'], 'base_commit': head, 'commit_id': head,
              'anchor_commit': registry['anchor_commit'], 'commit_sequence': sequence,
              'collected_tests': catalog['collected_tests'], 'expected_tests': len(selected),
              'nodeid_to_test_id': selected, 'runtime_filter': runtime, 'required_tests': required,
              'packages_sha256': plan['plan_sha256'], 'packages': len(results),
              'workers': sum(r['workers'] for r in results),
              'process_exit_code': 0, 'errors': [], 'exit_code': 0}
    return report, observed


def checked_times(plan, job, record, *, complete):
    """Only real attempts on the assigned IDs may replace earlier measurements."""
    require(record['plan_sha256'] == plan['plan_sha256'] and record['shard'] == job
            and type(record['shard']) is int, 'Foreign timing record')
    expected = set(selected_pairs(plan, job).values())
    rows = record['tests']
    seen = set()
    for row in rows:
        key, duration = row['test_id'], row['duration_ns']
        require(key in expected and key not in seen and type(row['attempt']) is int
                and row['attempt'] > 0 and ((duration is None and not complete)
                or (type(duration) is int and duration >= 0)), 'Invalid package timing')
        seen.add(key)
    require(not complete or seen == expected, 'Missing package timings')
    return rows
