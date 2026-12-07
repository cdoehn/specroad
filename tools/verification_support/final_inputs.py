"""Read original final-build inputs. Historical evidence retains its original scope."""
from pathlib import Path

from .common import CatalogError, read_object, sha256


def assessed_inputs(root, cases, commit_id):
    from analyzer_benchmark.acceptance import evaluate
    from language_packaging.build import core_contents
    from release_packaging.archive import archive_bytes
    from release_packaging.build import literal, runtime_contents
    from reviews.repository import load_repository

    directory = root / 'verification/fixtures/final-acceptance'
    inputs, inputs_sha = read_object(directory / 'inputs.json')
    candidate = inputs['candidate']
    core = core_contents(root / 'src')
    build = literal(core['adapter/specroad/_build.py'], 'BUILD_METADATA')['build_sha256']
    core_members = {name.removeprefix('adapter/'): raw for name, raw in core.items()}
    runtime = runtime_contents(root / 'tools/distribution_assets/patchharbor201')
    if (candidate['core_build_sha256'] != build or
            candidate['zipapp_sha256'] != sha256(archive_bytes(core_members)) or
            candidate['patchharbor_runtime_sha256'] not in {sha256(raw) for raw in runtime.values()}):
        raise CatalogError('Final candidate artifacts differ from the current Core or runtime')
    resource = evaluate(root, expected_build=build, commit_id=commit_id)
    if resource['status'] != 'passed':
        raise CatalogError('Final analyzer evidence does not pass for the active build')
    receipt = root / 'verification/fixtures/analyzer-resources-builds' / build / 'receipt.json'
    if (sha256(receipt.read_bytes()) != inputs['analyzer_receipt_sha256'] or
            resource['measurement']['reference_package_sha256'] !=
            candidate['addon_sha256'][resource['measurement']['python_minor']]):
        raise CatalogError('Candidate, analyzer package and resource receipt must describe one build')

    from .final_references import reference_matrix
    measurements = reference_matrix(directory, inputs['section14'], build, candidate['declared_minors'])
    operator = inputs['operator_review']
    reviewed_path = Path('docs/implementation/history/bundle-900-bedienabnahme.md')
    if operator['path'] != reviewed_path.as_posix():
        raise CatalogError('Unexpected operator review source')
    review_bytes = (root / reviewed_path).read_bytes()
    review_sha = sha256(review_bytes)
    if (review_sha != operator['record_sha256']
            or operator['reviewed_core_build_sha256'].encode('ascii') not in review_bytes):
        raise CatalogError('Operator review bytes changed')
    covered = []
    missing = []
    for case in cases:
        if case['method'] != 'manual_presentation':
            continue
        proof = case['oracle'].get('review_evidence', {})
        current = (proof.get('path') == operator['path'] and proof.get('sha256') == review_sha
                   and operator['reviewed_core_build_sha256'] == build)
        (covered if current else missing).append(case['test_case_id'])
    _, corpus = load_repository(root / 'reviews')
    return {
        'input_sha256': inputs_sha, 'candidate': candidate, 'core_build_sha256': build,
        'analyzer_resources': resource, 'section14': measurements,
        'operator_review': dict(operator, covered_case_ids=sorted(covered),
                                outstanding_manual_case_ids=sorted(missing)),
        'corpus_reviews': [{key: result[key] for key in
            ('module_id', 'module_sha256', 'total', 'accepted', 'open', 'review_coverage_complete')}
            for result in corpus],
    }
