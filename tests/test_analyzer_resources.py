"""Actual full reference measurements, bound to the current native build."""
import ast
import gzip
from pathlib import Path

from analyzer_benchmark.verify import assess, digest, load, object_bytes, process_inventory, verify_process_samples
from analyzer_benchmark.acceptance import WAIVED, evaluate
from build_core import build_core

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'verification/fixtures/analyzer-resources-20261121'
BUILD_EVIDENCE = ROOT / 'verification/fixtures/analyzer-resources-builds'


def test_measured_full_adapter_stays_within_total_cpu_and_memory_limits(tmp_path, pytestconfig):
    module, _ = build_core(ROOT / 'src', tmp_path / 'core')
    node = ast.parse((module / 'specroad/_build.py').read_bytes()).body[-1]
    build = ast.literal_eval(node.value)['build_sha256']
    records = load(EVIDENCE)
    for trial in ('run-3', 'run-4'):
        prefix = 'results/' + trial + '/'
        row = object_bytes(records[prefix + 'result.json'])
        parent = object_bytes(records[prefix + 'parent.json'])
        worker = object_bytes(records[prefix + 'worker.json'])
        original = [dict(p) for p in row['processes']]
        assert next(p for p in original if p['pid'] == parent['pid'])['role'] == 'worker'
        known = process_inventory(row, parent, worker)
        assert known[parent['pid']]['role'] == 'parent'
        assert known[worker['pid']]['role'] == 'worker'
        samples = [object_bytes(line) for line in gzip.decompress(records[prefix + 'rss-samples.jsonl.gz']).splitlines()]
        verify_process_samples(samples, known, parent['pid'], worker['pid'])
        assert row['processes'] == original
    historical_build = '797fa5577f38ce87e0e62df7cecbe03fca370f1bbfa65efb7781b9592575663f'
    result = assess(records, expected_build=historical_build)
    assert result['status'] == 'passed'
    assert result['cpu_max_seconds'] == 6.92
    assert result['cpu_max_seconds'] <= 120
    assert result['sampled_simultaneous_rss_max_bytes'] == 236290048
    for role in ('parent', 'worker'):
        assert 0 < result[role + '_sampled_rss_max_bytes'] <= result['sampled_simultaneous_rss_max_bytes']
    platform = object_bytes(records['benchmark-platform.json'])
    assert result['reference_package_sha256'] == platform['package_sha256']
    assert result['interpreter_sha256'] == platform['python']['executable_sha256']
    assert result['rss_upper_bound_bytes'] == 381419520 <= 512 * 1024**2
    assert result['release_approved'] is result['human_corpus_review_completed'] is False

    # The current build carries either its own observations or the explicit policy outcome.
    stage = getattr(pytestconfig, 'workerinput', {}).get(
        'sr_apply_commit_id', pytestconfig.getoption('sr_apply_commit_id'))
    result = evaluate(ROOT, expected_build=build, commit_id=stage)
    if result['status'] == WAIVED:
        assert result['final_obligation'] == WAIVED and not result['final_required']
        assert result['measurement_status'] == 'missing' and result['measurement'] is None
        assert not (BUILD_EVIDENCE / build).exists()
    elif result['final_required']:
        assert result['status'] == 'passed' and result['final_obligation'] == 'satisfied'
        assert result['measurement']['cpu_max_seconds'] + 0.02 <= 120
        assert result['measurement']['sampled_simultaneous_rss_max_bytes'] <= result['measurement']['rss_upper_bound_bytes'] <= 512 * 1024**2
    else:
        assert result['status'] == 'deferred' and result['final_obligation'] == 'pending'
    assert result['expected_build_sha256'] == build
    assert result['release_approved'] is result['human_corpus_review_completed'] is False


def test_measured_sources_and_all_original_hash_chains_are_preserved():
    scripts = ROOT / 'tools/analyzer_benchmark'
    names = ('benchmark.py', 'prepare.py', 'parent.py', 'worker.py')
    v1 = {name: scripts / 'measured_v1' / (name + '.gz') for name in names}
    v2 = {**v1, 'benchmark.py': scripts / 'measured_v2/benchmark.py.gz'}
    v3 = {**v1, 'benchmark.py': scripts / 'measured_v3/benchmark.py.gz'}
    # Accept only explicitly archived, complete measurement scripts.
    # No partial inventories, arbitrary script digests or modified old sources.
    published = [{name: digest(gzip.decompress(path.read_bytes()))
                  for name, path in version.items()} for version in (v1, v2, v3)]
    for directory in (EVIDENCE, *sorted(BUILD_EVIDENCE.iterdir())):
        records = load(directory)
        summary = object_bytes(records['summary.json'])
        assert summary['measurement_scripts_sha256'] in published
        assert summary['apply_gate_passed'] is False
        assert summary['release_approved'] is summary['human_corpus_review_completed'] is False
