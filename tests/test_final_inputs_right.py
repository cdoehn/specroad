"""Case and artifact identities bound to the final release assessment."""
from hashlib import sha256
from itertools import product
import json

import pytest

from verification_support.common import CatalogError
from verification_support.final_candidate import candidate_evidence
from verification_support.final_inputs import operator_coverage
from verification_support.final_references import MINORS, PRESETS, reference_matrix


def write_json(path, value):
    raw = json.dumps(value, sort_keys=True).encode()
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


def test_candidate_receipt_binds_the_version_core_and_every_language_package(tmp_path):
    build = {'build_sha256': 'b' * 64}
    files = {'core/specroad.pyz': {'sha256': 'a' * 64}, 'language/cp310.zip': {'sha256': 'c' * 64}}
    manifest = {'core_build': build, 'program_version': '0.2.0', 'python_support': {'declared_minors': ['3.10']},
                'language_packages': {'3.10': {'path': 'language/cp310.zip'}}, 'files': files,
                'patchharbor': {'runtime': {'sha256': 'd' * 64}}, 'release_approved': False}
    manifest_hash = write_json(tmp_path / 'candidate-manifest.json', manifest)
    receipt = {'core_build': build, 'candidate_sha256': 'e' * 64, 'manifest_sha256': manifest_hash,
               'integrity_verified': True, 'release_approved': False}
    receipt_file = tmp_path / 'candidate-verification.json'
    receipt_hash = write_json(receipt_file, receipt)
    candidate = {'candidate_sha256': 'e' * 64, 'core_build_sha256': 'b' * 64, 'zipapp_sha256': 'a' * 64,
                 'patchharbor_runtime_sha256': 'd' * 64, 'manifest_sha256': manifest_hash,
                 'addon_sha256': {'3.10': 'c' * 64}, 'version': '0.2.0', 'declared_minors': ['3.10']}
    verified = candidate_evidence(tmp_path, candidate, receipt_hash)
    assert verified['integrity_verified'] and verified['receipt_sha256'] == receipt_hash
    for changed in ({'candidate_sha256': '0' * 64}, {'addon_sha256': {'3.10': 'f' * 64}},
                    {'version': '0.1.0'}, {'declared_minors': ['3.10', '3.11']}):
        with pytest.raises(CatalogError):
            candidate_evidence(tmp_path, {**candidate, **changed}, receipt_hash)
    other_manifest = dict(manifest, program_version='0.1.0')
    other_manifest_hash = write_json(tmp_path / 'candidate-manifest.json', other_manifest)
    with pytest.raises(CatalogError):
        candidate_evidence(tmp_path, dict(candidate, manifest_sha256=other_manifest_hash, version='0.1.0'), receipt_hash)
    write_json(tmp_path / 'candidate-manifest.json', manifest)
    other_hash = write_json(receipt_file, dict(receipt, release_approved=True))
    for digest in (receipt_hash, other_hash):
        with pytest.raises(CatalogError):
            candidate_evidence(tmp_path, candidate, digest)


def test_personal_review_cannot_transfer_to_another_case_commit_or_build(tmp_path):
    path = 'docs/implementation/history/bundle-900-bedienabnahme.md'
    build, commit = 'a' * 64, 'c' * 40
    original = tmp_path / path
    original.parent.mkdir(parents=True)
    raw = (build + '\n' + commit).encode()
    original.write_bytes(raw)
    digest = sha256(raw).hexdigest()
    operator = {'path': path, 'record_sha256': digest, 'reviewed_core_build_sha256': build,
                'reviewed_base_commit': commit, 'reviewed_case_ids': ['t1']}
    oracle = {'review_evidence': {'path': path, 'sha256': digest, 'base_commit': commit}}
    cases = [{'test_case_id': key, 'method': 'manual_presentation', 'oracle': oracle} for key in ('t1', 't2')]
    result = operator_coverage(tmp_path, operator, cases, build)
    assert result['covered_case_ids'] == ['t1'] and result['outstanding_manual_case_ids'] == ['t2']
    assert operator_coverage(tmp_path, operator, cases, 'b' * 64)['covered_case_ids'] == []
    historical = {k: v for k, v in operator.items() if k not in ('reviewed_case_ids', 'reviewed_base_commit')}
    assert operator_coverage(tmp_path, historical, cases, build)['covered_case_ids'] == []
    oracle['review_evidence']['base_commit'] = 'f' * 40
    assert operator_coverage(tmp_path, operator, cases, build)['covered_case_ids'] == []
    with pytest.raises(CatalogError):
        operator_coverage(tmp_path, dict(operator, reviewed_base_commit='f' * 40), cases, build)
    archived = tmp_path / 'docs/development/archive/history/bundle-900-bedienabnahme.md'
    archived.parent.mkdir(parents=True)
    original.rename(archived)
    oracle['review_evidence']['base_commit'] = commit
    assert operator_coverage(tmp_path, operator, cases, build)['covered_case_ids'] == ['t1']
    assert archived.read_bytes() == raw
    current = archived.with_name('bundle-900-operator-acceptance.md')
    archived.rename(current)
    moved = operator_coverage(tmp_path, operator, cases, build)
    assert moved == result and moved['path'] == path
    archived.write_bytes(raw)
    with pytest.raises(CatalogError):
        operator_coverage(tmp_path, operator, cases, build)
    archived.unlink()
    current.write_bytes(raw + b'changed')
    with pytest.raises(CatalogError):
        operator_coverage(tmp_path, operator, cases, build)
    current.unlink()
    original.write_bytes(raw)
    current.symlink_to(original)
    with pytest.raises(CatalogError):
        operator_coverage(tmp_path, operator, cases, build)


def test_only_independently_bound_reference_cells_can_complete_the_matrix(tmp_path):
    # Each contractual cell needs only a small receipt to exercise this aggregation.
    records = []
    build = 'd' * 64
    for preset, minor, dist in product(PRESETS, MINORS, ('module', 'pyz')):
        filename = f'{preset}-{minor}-{dist}-check.json'
        raw_hash = sha256(filename.encode()).hexdigest()
        binding = dict.fromkeys(('method_sha256', 'runtime_sha256', 'fixture_sha256',
                                 'platform_sha256', 'plan_sha256'), 'a' * 64)
        binding.update(preset=preset, python_minor=minor, distribution=dist, core_build_sha256=build)
        kind = 'specroad-low-resource-check' if preset == 'constrained' else 'specroad-standard-performance-check'
        check = {'kind': kind, 'results_sha256': raw_hash, 'failures': [], 'reference_binding': binding,
                 'measurement_status': 'verified_observations', 'release_accepted': False}
        digest = write_json(tmp_path / filename, check)
        records.append(dict(binding, results_sha256=raw_hash, native_check_sha256=digest))
    summary = reference_matrix(tmp_path, records, build, MINORS)
    assert summary['all_cells_reported_within_targets'] and len(summary['cells_within_targets']) == 60
    with pytest.raises(CatalogError):
        reference_matrix(tmp_path, [records[0], {**records[1], 'results_sha256': records[0]['results_sha256']}], build, MINORS)
    first = records[0]
    path = tmp_path / f"{first['preset']}-{first['python_minor']}-{first['distribution']}-check.json"
    original = json.loads(path.read_bytes())
    original['reference_binding']['python_minor'] = '3.14'
    first['native_check_sha256'] = write_json(path, original)
    with pytest.raises(CatalogError):
        reference_matrix(tmp_path, [first], build, MINORS)
    del original['reference_binding']
    first['native_check_sha256'] = write_json(path, original)
    legacy = reference_matrix(tmp_path, records, build, MINORS)
    assert not legacy['all_cells_reported_within_targets'] and len(legacy['cells_within_targets']) == 59


def test_plan_duration_decision_matches_candidate_and_preserves_native_findings(tmp_path):
    from verification_support.final_references import plan_duration_decision

    candidate = {'candidate_sha256': 'a' * 64, 'core_build_sha256': 'b' * 64}
    matrix = {'observed_cells': [{'native_check_sha256': 'c' * 64}],
              'unmeasured_cells': [('plans-overlap', '3.14', 'module')],
              'all_cells_reported_within_targets': False}
    decision = dict(candidate, plan_commit='20.n.C', scope='section14_duration_for_plan_completion',
                    decision='accepted_by_project_owner', release_approved=False,
                    interrupted_cell=['plans-overlap', '3.14', 'module'], native_check_sha256=['c' * 64])
    path = tmp_path / 'section14-plan-decision.json'
    digest = write_json(path, decision)
    assert plan_duration_decision(tmp_path, digest, candidate, matrix) == dict(decision, record_sha256=digest)
    assert not matrix['all_cells_reported_within_targets']
    with pytest.raises(CatalogError):
        plan_duration_decision(tmp_path, '0' * 64, candidate, matrix)
    for change in ({'candidate_sha256': '0' * 64}, {'core_build_sha256': '0' * 64},
                   {'native_check_sha256': []}, {'interrupted_cell': ['plans-deep', '3.14', 'module']},
                   {'plan_commit': '20.n.R'}, {'scope': 'product_release'}, {'release_approved': True}):
        other = write_json(path, dict(decision, **change))
        with pytest.raises(CatalogError):
            plan_duration_decision(tmp_path, other, candidate, matrix)
