"""Actual full reference measurements, bound to the current native build."""
import ast
import gzip

import pytest

from analyzer_benchmark.frozen import BUILDS, FIXTURES, INDEX, REFERENCE, read_frozen
from analyzer_benchmark.verify import assess, digest, load, object_bytes, process_inventory, verify_process_samples
from analyzer_benchmark.acceptance import WAIVED, evaluate
from build_core import build_core
from support.analyzer_observations import ROOT, reference
from verification_support.common import CatalogError
from verification_support.final_inputs import bind_analyzer_receipt

BUILD_EVIDENCE = ROOT / FIXTURES / BUILDS
FROZEN_BUILDS = (
    '112275dd2b4b7db0a726414721c3273d7c6e579c1057fadc108182cb7d5b7139',
    '1393923b615fa15db89295f7f690b15ee527287b1d6e7086102477464991b2e2',
    '186d0998254ec5ba6ea24194d9377b80d26884a305f786ba8987779d65090b68',
    '311975993091508149567b2ac61699bfa10b2e88e14ccd7bdb20c8f6dd102804',
    '51f32744745365840d4fd7b5a028ccbcb05dbf6859f203ca31f3b20857181a8f',
    '598c884f3d36a2b64faeac0563610f6feaab40addf641fbcb5ed66da743f9084',
    '5fb01944988b112d21a606d857565285059b362c016966a8b09071772d2802fc',
    '6e1e9eb8f528ed065ca7472418714cea5e47fd245e22ec65859fae9b38876daa',
    '72c9c58a06dcf9a8f66ab19ce1eba4c34b38215d56b57fab2bb8ffb6c0ae9990',
    '8a0d320e09693d48f535e32c4753794c3446b729300ea10ff2a51ebf601f8a79',
    'a237a748eaf4fef698652f8d04f50c9168c8cb3e98e48781033d47ef27e6e2d7',
    'add82a4f74d65d63b9a8f6e60d76f9396cf0e29c45eae0d1b147aca2c81966c4',
    'aec3365aaffa2b443d84c64bc0494d1a55de2b4574eb9944ac292e9a801e8c14',
    'c7d816153a8330d818742b2b888cd9feaf951caf6f885be1cf1a90be6e4acd73',
    'dcc48b7abd623f8c95d95cb871d3704cf9dd4db67299867e1392c2078411f2d0',
    'f14b149048d13c9f72f590c4de5cee0509fdbb68c8eb9d0c337dd0632768f1ab',
)


def test_measured_full_adapter_stays_within_total_cpu_and_memory_limits(tmp_path, pytestconfig):
    module, _ = build_core(ROOT / 'src', tmp_path / 'core')
    node = ast.parse((module / 'specroad/_build.py').read_bytes()).body[-1]
    build = ast.literal_eval(node.value)['build_sha256']
    records = load(reference())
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
        assert build not in FROZEN_BUILDS and not (BUILD_EVIDENCE / build).exists()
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
    stored = read_frozen(ROOT)
    assert set(stored) == {REFERENCE, *(BUILDS + '/' + build for build in FROZEN_BUILDS)}
    assert sum(map(len, stored.values())) == 816
    later = sorted(BUILD_EVIDENCE.iterdir()) if BUILD_EVIDENCE.exists() else []
    for source in (*stored.values(), *later):
        records = load(source)
        summary = object_bytes(records['summary.json'])
        assert summary['measurement_scripts_sha256'] in published
        assert summary['apply_gate_passed'] is False
        assert summary['release_approved'] is summary['human_corpus_review_completed'] is False


@pytest.mark.parametrize('build', FROZEN_BUILDS, ids=lambda build: build[:12])
def test_archived_observation_passes_for_its_own_build_only(build):
    # Keep one worker-sized assessment per build, including the full six trials.
    result = evaluate(ROOT, expected_build=build, final=True)
    assert result['status'] == result['measurement_status'] == 'passed', result
    assert result['measurement']['build_sha256'] == build
    assert result['measurement']['scope'] == 'historical_reference_adapter_measurement'
    assert result['release_approved'] is result['human_corpus_review_completed'] is False

    if build == FROZEN_BUILDS[0]:
        receipt = object_bytes((ROOT / INDEX).read_bytes())['files'][BUILDS + '/' + build + '/receipt.json']
        measured = result['measurement']
        candidate = {'addon_sha256': {measured['python_minor']: measured['reference_package_sha256']}}
        bind_analyzer_receipt(ROOT, build, candidate, receipt['sha256'], result)
        with pytest.raises(CatalogError):
            bind_analyzer_receipt(ROOT, build, candidate, '0' * 64, result)
