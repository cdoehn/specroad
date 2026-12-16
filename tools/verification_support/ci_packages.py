"""Deterministic duration-weighted CI packages; no test execution or scheduling."""
from hashlib import sha256
import heapq
import math
import re

from .bundle_ci import CI_BRANCHES
from .execution_policy import DEFAULT_DISTRIBUTION
from .worker_order import worker_order as _worker_order
from .host_execution import validate_resources, verify_resources
from .common import json_bytes
from .selected_contract import verify_observation
from .ci_package_summary import package_summary

PYTHONS = ('3.10', '3.11', '3.12', '3.13', '3.14')
TEST_STEP_SECONDS = 300 * 60
JOB_SECONDS = 330 * 60
NS = 1_000_000_000
DEFAULT_RULES = dict(workers=4, target_seconds=10800, overhead_seconds=900,
                     duration_factor=1.5, unknown_seconds=300, max_matrix_jobs=256,
                     single_test_step_seconds=TEST_STEP_SECONDS)


class PackagePlanningError(ValueError):
    """A complete collection could not be assigned within its bound limits."""

    def __init__(self, message, summary):
        super().__init__(message)
        self.summary = summary


def digest(value):
    return sha256(json_bytes(value)).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_context(value):
    keys = {'format_version', 'repository', 'branch', 'event', 'mode', 'python',
            'test_commit_sha', 'workflow_commit_sha', 'run_id', 'run_attempt'}
    require(type(value) is dict and keys <= value.keys(), 'Missing CI execution context')
    require(type(value['format_version']) is int and value['format_version'] == 1
            and value['repository'] == 'cdoehn/specroad' and value['branch'] in CI_BRANCHES
            and value['event'] == 'workflow_dispatch' and value['mode'] == 'parallel'
            and value['python'] in PYTHONS, 'Invalid manual CI context')
    for key in ('test_commit_sha', 'workflow_commit_sha'):
        require(type(value[key]) is str and re.fullmatch('[0-9a-f]{40}', value[key]),
                'Full CI commit required')
    for key in ('run_id', 'run_attempt'):
        require(type(value[key]) is int and value[key] > 0, 'Invalid CI attempt')
    return {k: value[k] for k in sorted(keys)}


def checked_rules(rules):
    historical = DEFAULT_RULES.keys() - {'single_test_step_seconds'}
    require(type(rules) is dict and rules.keys() in (historical, DEFAULT_RULES.keys()),
            'Invalid package rules')
    for key in set(rules) - {'duration_factor'}:
        require(type(rules[key]) is int and rules[key] > 0, 'Positive integer rule required')
    require(rules['max_matrix_jobs'] <= 256
            and rules['overhead_seconds'] < rules['target_seconds'] <= TEST_STEP_SECONDS,
            'Invalid worker, matrix or time budget')
    if 'single_test_step_seconds' in rules:
        require(rules['target_seconds'] - rules['overhead_seconds']
                <= rules['single_test_step_seconds'] <= TEST_STEP_SECONDS,
                'Invalid single-test step limit')
    factor = rules['duration_factor']
    require(type(factor) in (int, float) and math.isfinite(factor) and factor >= 1,
            'Invalid duration factor')
    return dict(rules)


def checked_estimates(value):
    require(type(value) is dict and value.get('format_version') == 1
            and type(value['format_version']) is int
            and value.get('kind') == 'specroad-ci-runtime-estimates-v1'
            and type(value.get('tests')) is list, 'Invalid runtime estimates')
    result = {}
    for row in value['tests']:
        require(type(row) is dict and set(row) == {'test_id', 'duration_ns'}
                and type(row['test_id']) is str and row['test_id']
                and row['test_id'] not in result, 'Invalid or duplicate runtime identity')
        duration = row['duration_ns']
        require(duration is None or type(duration) is int and duration >= 0,
                'Invalid runtime duration')
        result[row['test_id']] = duration
    return result


def _packages(tests, rules):
    workers = rules['workers']
    overhead = rules['overhead_seconds']
    budget = (rules['target_seconds'] - overhead) * NS
    maximum = rules['max_matrix_jobs'] // len(PYTHONS)
    ordered = sorted(range(len(tests)), key=lambda i: (-tests[i]['estimate_ns'], tests[i]['nodeid']))
    dedicated = []
    for index in ordered:
        test = tests[index]
        if test['estimate_ns'] <= budget:
            break
        require('single_test_step_seconds' in rules,
                'A single test exceeds the estimated job target; more packages cannot divide it')
        seconds = (test['estimate_ns'] + NS - 1) // NS
        require(seconds <= rules['single_test_step_seconds'] and seconds + overhead <= JOB_SECONDS,
                f"A single test exceeds the CI time limit: {test['nodeid']} needs {seconds} s "
                f"of testing and {seconds + overhead} s including overhead "
                f"(limits {rules['single_test_step_seconds']} s and {JOB_SECONDS} s)")
        dedicated.append(dict(shard=len(dedicated), tests=[index], estimated_seconds=seconds + overhead))
    regular = ordered[len(dedicated):]
    if not regular and len(dedicated) <= maximum:
        return dedicated
    count = max(1, math.ceil(sum(tests[i]['estimate_ns'] for i in regular) / (workers * budget)))
    while count <= min(len(regular), maximum - len(dedicated)):
        heap = [(0, j, w) for j in range(count) for w in range(workers)]
        heapq.heapify(heap)
        groups = [[] for _ in range(count)]
        for index in regular:
            load, group, worker = heapq.heappop(heap)
            groups[group].append(index)
            heapq.heappush(heap, (load + tests[index]['estimate_ns'], group, worker))
        result = []
        for shard, indices in enumerate(groups, start=len(dedicated)):
            if not indices:
                break
            order, load = _worker_order(indices, tests, workers)
            result.append(dict(shard=shard, tests=order,
                               estimated_seconds=math.ceil(load / 1e9) + rules['overhead_seconds']))
        if len(result) == count and max(p['estimated_seconds'] for p in result) <= rules['target_seconds']:
            return dedicated + result
        count += 1
    raise ValueError(f'The package plan exceeds {maximum} packages per Python version '
                     f'({rules["max_matrix_jobs"]} matrix jobs across {len(PYTHONS)} versions, '
                     f'{len(dedicated)} dedicated packages required)')


def make_plan(collection, estimates, context, *, rules=None, host_resources=None):
    context = checked_context(context)
    rules = checked_rules(DEFAULT_RULES if rules is None else rules)
    require(type(collection) is dict and collection.get('catalog_valid') is True
            and collection.get('errors') == [] and collection.get('tests_run') == 0
            and collection.get('collection_exit_code') == 0
            and collection.get('full_suite_passed') is None, 'Complete collection required')
    pairs = collection.get('nodeid_to_test_id')
    require(type(pairs) is dict and pairs and len(pairs) == collection.get('collected_tests')
            and len(set(pairs.values())) == len(pairs), 'Unique complete collection required')
    measured = checked_estimates(estimates)
    tests = []
    for node, identity in sorted(pairs.items()):
        require(type(node) is str and node.startswith('tests/') and '::' in node
                and '\n' not in node and '\r' not in node
                and type(identity) is str and identity, 'Invalid test identity')
        duration = measured.get(identity)
        base = rules['unknown_seconds'] * 1_000_000_000 if duration is None else duration
        tests.append(dict(nodeid=node, test_id=identity, duration_ns=duration,
                          estimate_ns=max(1, math.ceil(base * rules['duration_factor']))))
    bindings = {k: collection[k] for k in ('source_sha256', 'specification_sha256', 'catalog_sha256')}
    for v in bindings.values():
        require(type(v) is str and re.fullmatch('[0-9a-f]{64}', v), 'Invalid collection binding')
    plan = dict(format_version=1, kind='specroad-ci-package-plan-v1', context=context,
                bindings=bindings, rules=rules, runtime_estimates_sha256=digest(estimates),
                tests=tests)
    try:
        plan['shards'] = _packages(tests, rules)
    except ValueError as error:
        raise PackagePlanningError(str(error), package_summary(plan, error=str(error))) from error
    if host_resources is not None:
        validate_resources(host_resources)
        require(host_resources['workers'] == rules['workers']
                and not host_resources['nested']
                and rules['workers'] == min(host_resources['available_cpus'],host_resources['worker_limit']),
                'Planning worker count differs from host')
        plan.update(format_version=2, kind='specroad-ci-package-plan-v2', host_resources=host_resources)
    else:
        require(rules['workers'] == 4, 'Historical CI plans require four workers')
    plan['plan_sha256'] = digest(plan)
    return plan


def validate_plan(plan):
    version = plan.get('format_version') if type(plan) is dict else None
    fields = {'format_version', 'kind', 'context', 'bindings', 'rules', 'runtime_estimates_sha256', 'tests', 'shards', 'plan_sha256'}
    require(type(version) is int and version in (1, 2) and set(plan) == fields | ({'host_resources'} if version == 2 else set())
            and plan['kind'] == 'specroad-ci-package-plan-v' + str(version), 'Invalid CI package plan')
    if version == 2:
        validate_resources(plan['host_resources'])
        resources = plan['host_resources']
        require(plan['rules']['workers'] == resources['workers'] and not resources['nested']
                and resources['workers'] == min(resources['available_cpus'],resources['worker_limit']),
                'Wrong planning worker count')
    else:
        require(plan['rules']['workers'] == 4, 'Historical CI plans require four workers')
    require(plan['plan_sha256'] == digest({k:v for k,v in plan.items() if k != 'plan_sha256'}),
            'Changed package plan')
    require(checked_context(plan['context']) == plan['context'], 'Noncanonical CI context')
    rules = checked_rules(plan['rules'])
    require(type(plan['bindings']) is dict and set(plan['bindings']) ==
            {'source_sha256', 'specification_sha256', 'catalog_sha256'}, 'Invalid plan bindings')
    for value in [*plan['bindings'].values(), plan['runtime_estimates_sha256']]:
        require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'Invalid plan hash')
    tests = plan['tests']
    require(type(tests) is list and tests, 'Empty CI plan')
    nodes, ids = [], []
    for row in tests:
        require(type(row) is dict and set(row) == {'nodeid','test_id','duration_ns','estimate_ns'},
                'Invalid planned test')
        require(type(row['nodeid']) is str and row['nodeid'].startswith('tests/')
                and '::' in row['nodeid'] and '\n' not in row['nodeid'] and '\r' not in row['nodeid']
                and type(row['test_id']) is str and row['test_id'], 'Invalid planned identity')
        d = row['duration_ns']
        require(d is None or type(d) is int and d >= 0, 'Invalid planned duration')
        base = rules['unknown_seconds'] * 1_000_000_000 if d is None else d
        require(type(row['estimate_ns']) is int and row['estimate_ns'] ==
                max(1, math.ceil(base * rules['duration_factor'])), 'Invalid test estimate')
        nodes.append(row['nodeid']); ids.append(row['test_id'])
    require(nodes == sorted(set(nodes)) and len(set(ids)) == len(ids), 'Duplicate planned test')
    require(type(plan['shards']) is list and all(type(s) is dict
            and set(s) == {'shard','tests','estimated_seconds'}
            and type(s['shard']) is int and type(s['estimated_seconds']) is int
            and type(s['tests']) is list and all(type(i) is int for i in s['tests'])
            for s in plan['shards']), 'Invalid package assignment types')
    require(plan['shards'] == _packages(tests, rules), 'Noncanonical or incomplete package assignment')
    return plan


def selected_pairs(plan, shard):
    require(type(shard) is int and 0 <= shard < len(plan['shards']), 'Unknown CI package')
    return {plan['tests'][i]['nodeid']: plan['tests'][i]['test_id']
            for i in plan['shards'][shard]['tests']}


def matrix(plans):
    require(type(plans) is list and len(plans) == len(PYTHONS), 'All Python plans required')
    contexts = []; versions = []; include = []
    for plan in plans:
        validate_plan(plan)
        context = dict(plan['context']); version = context.pop('python')
        versions.append(version); contexts.append(context)
        for shard in plan['shards']:
            job = dict(python=version, shard=shard['shard'])
            if shard['estimated_seconds'] > plan['rules']['target_seconds']:
                job['dedicated'] = True
            include.append(job)
    require(sorted(versions) == list(PYTHONS) and all(c == contexts[0] for c in contexts),
            'Mixed, duplicate or missing Python plans')
    def planning_policy(plan):
        if plan['format_version'] == 1:
            return (1, plan['rules'])
        return (2, {k:v for k,v in plan['rules'].items() if k != 'workers'},
                plan['host_resources']['worker_limit'])
    require(all(all(p[k] == plans[0][k] for k in
            ('bindings', 'runtime_estimates_sha256'))
            and planning_policy(p) == planning_policy(plans[0]) for p in plans),
            'Mixed source, catalog, estimates or planning policy')
    require(len(include) <= 256, 'Matrix exceeds 256 jobs')
    return {'include': sorted(include, key=lambda r: (PYTHONS.index(r['python']), r['shard']))}


def merge_shards(plan, receipts):
    validate_plan(plan)
    return merge_planned_packages(plan, receipts)


def merge_planned_packages(plan, receipts):
    """Check every observation against a validated full or recomputed dev plan."""
    require(type(receipts) is list and len(receipts) == len(plan['shards']), 'Missing CI packages')
    found = {}; runtime = None
    all_pairs = {}; outcomes = {}; counts = {}
    for receipt in receipts:
        require(type(receipt) is dict and receipt.get('kind') == 'specroad-ci-package-result-v' + str(plan['format_version'])
                and receipt.get('format_version') == plan['format_version'] and type(receipt['format_version']) is int
                and receipt.get('context') == plan['context']
                and receipt.get('plan_sha256') == plan['plan_sha256']
                and receipt.get('bindings') == plan['bindings']
                and type(receipt.get('workers')) is int
                and receipt['workers'] >= 1
                and (plan['format_version'] == 2 or receipt['workers'] == plan['rules']['workers'])
                and receipt.get('distribution') == DEFAULT_DISTRIBUTION
                and receipt.get('full_suite_passed') is None
                and receipt.get('selected_passed') is True
                and receipt.get('errors') == []
                and type(receipt.get('process_exit_code')) is int
                and receipt['process_exit_code'] == 0
                and type(receipt.get('exit_code')) is int and receipt['exit_code'] == 0,
                'Failed, unbound or incompatible CI package')
        shard = receipt.get('shard'); pairs = selected_pairs(plan, shard)
        require(shard not in found, 'Duplicate CI package')
        found[shard] = receipt
        observed = receipt.get('observation')
        verify_observation(observed, sorted({n.split('::',1)[0] for n in pairs}), len(pairs))
        require(observed['nodeid_to_test_id'] == pairs, 'Unexpected package test identities')
        if plan['format_version'] == 2:
            resources = validate_resources(receipt['host_resources'])
            require(resources['worker_limit'] == plan['host_resources']['worker_limit']
                    and resources['workers'] == receipt['workers'] and not resources['nested']
                    and resources['workers'] == min(resources['available_cpus'], resources['worker_limit']),
                    'CI job must use its own maximal bounded worker count')
            verify_resources(observed, resources)
            require(receipt['estimated_seconds_actual_host'] == estimate_on_host(plan, shard, receipt['workers']),
                    'Wrong actual-host estimate')
        actual_runtime = receipt.get('runtime')
        require(type(actual_runtime) is dict and actual_runtime.get('implementation') == 'cpython'
                and type(actual_runtime.get('python')) is str
                and actual_runtime['python'].startswith(plan['context']['python'] + '.'),
                'Wrong package interpreter')
        if runtime is None:
            runtime = actual_runtime
        require(runtime == actual_runtime, 'Mixed package platforms')
        for worker, count in observed['worker_test_counts'].items():
            require(re.fullmatch('gw[0-9]+', worker) and int(worker[2:]) < receipt['workers'],
                    'Unexpected package worker')
            counts[f'shard{shard}-{worker}'] = count
        require(not set(all_pairs) & set(pairs), 'Overlapping CI packages')
        all_pairs.update(pairs); outcomes.update(observed['test_outcomes'])
    expected = {t['nodeid']: t['test_id'] for t in plan['tests']}
    require(all_pairs == expected and set(found) == set(range(len(plan['shards']))),
            'Incomplete package coverage')
    observation = dict(observation_format_version=1, engine='pytest', nodeids=sorted(all_pairs),
        nodeid_to_test_id=dict(sorted(all_pairs.items())), test_outcomes=dict(sorted(outcomes.items())),
        tests_run=len(all_pairs), suite_passed=True, pytest_exit_code=0,
        workers=sorted(counts), worker_test_counts=dict(sorted(counts.items())), errors=[])
    return observation, runtime


def verify_aggregate(plan, receipts, report):
    observation, runtime = merge_shards(plan, receipts)
    execution = report.get('execution')
    require(type(execution) is dict and execution.get('engine') == 'pytest'
            and execution.get('workers') == (max(r['workers'] for r in receipts) if plan['format_version'] == 2 else plan['rules']['workers'])
            and execution.get('distribution') == DEFAULT_DISTRIBUTION
            and type(execution.get('ci_shards')) is int
            and execution['ci_shards'] == len(plan['shards'])
            and report.get('platform_sha256') == digest(runtime)
            and report.get('configuration_sha256') == digest(execution),
            'Aggregate execution or platform binding changed')
    if plan['format_version'] == 2:
        require(execution.get('ci_worker_counts') == [r['workers'] for r in sorted(receipts, key=lambda r:r['shard'])],
                'Aggregate worker counts differ from executed CI jobs')
    require(report.get('observation') == observation and report.get('runtime') == runtime
            and report.get('test_outcomes') == observation['test_outcomes']
            and report.get('tests_run') == len(plan['tests'])
            and report.get('tool_build_sha256') == plan['bindings']['source_sha256']
            and all(report.get(k) == plan['bindings'][k] for k in ('catalog_sha256','specification_sha256'))
            and report.get('ci_packages') == {'plan_sha256': plan['plan_sha256'],
                                             'count': len(plan['shards'])},
            'Aggregate does not match its complete native package receipts')


def estimate_on_host(plan, shard, workers):
    """Bound estimate for the actual initial queues; never a runtime guarantee."""
    require(type(workers) is int and workers > 0, 'Positive actual worker count required')
    indices = plan['shards'][shard]['tests']
    offset = 0; remaining = len(indices); loads = []
    for left in range(workers, 0, -1):
        count = remaining // left
        loads.append(sum(plan['tests'][i]['estimate_ns'] for i in indices[offset:offset+count]))
        offset += count; remaining -= count
    return math.ceil(max(loads) / 1e9) + plan['rules']['overhead_seconds']
