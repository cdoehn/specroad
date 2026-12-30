"""Read original final-build inputs. Historical evidence retains its original scope."""
import re

from plan_location import unique_input
from .common import CatalogError, read_object, sha256
from .final_candidate import candidate_evidence


def operator_coverage(root, operator, cases, build):
    locations = (
        'docs/implementation/history/bundle-900-bedienabnahme.md',
        'docs/development/archive/history/bundle-900-bedienabnahme.md',
        'docs/development/archive/history/bundle-900-operator-acceptance.md',
    )
    if operator['path'] not in locations:
        raise CatalogError('Unexpected operator review source')
    # A record may move forward in the archive. Keep the attested path in
    # every case oracle and still verify the original bytes, build and commit.
    try:
        reviewed_path = unique_input(root, locations, 'operator review')
    except ValueError as exc:
        raise CatalogError(str(exc)) from exc
    if reviewed_path is None:
        raise FileNotFoundError(operator['path'])
    if reviewed_path.relative_to(root).as_posix() not in locations[locations.index(operator['path']):]:
        raise CatalogError('Unexpected operator review location')
    review_bytes = reviewed_path.read_bytes()
    review_sha = sha256(review_bytes)
    if (review_sha != operator['record_sha256']
            or operator['reviewed_core_build_sha256'].encode('ascii') not in review_bytes):
        raise CatalogError('Operator review bytes changed')
    manual = {case['test_case_id']: case for case in cases if case['method'] == 'manual_presentation'}
    # Older inventories retain their review document, without a case-level attestation.
    scope = operator.get('reviewed_case_ids', [])
    commit = operator.get('reviewed_base_commit')
    if (not isinstance(scope, list) or not all(isinstance(item, str) for item in scope)
            or len(set(scope)) != len(scope) or not set(scope) <= manual.keys()):
        raise CatalogError('Operator review scope differs')
    if 'reviewed_case_ids' in operator or 'reviewed_base_commit' in operator:
        if ('reviewed_case_ids' not in operator or not isinstance(commit, str)
                or not re.fullmatch('[0-9a-f]{40}', commit) or commit.encode('ascii') not in review_bytes):
            raise CatalogError('Operator review commit differs')
    reference = {'path': operator['path'], 'sha256': review_sha, 'base_commit': commit}
    covered = {case_id for case_id in scope if operator['reviewed_core_build_sha256'] == build
               and manual[case_id]['oracle'].get('review_evidence') == reference}
    return dict(operator, covered_case_ids=sorted(covered),
                outstanding_manual_case_ids=sorted(manual.keys() - covered))


def bind_analyzer_receipt(root, build, candidate, receipt_sha256, resource):
    """Bind a real measurement, or an explicitly unmeasured, owner-waived candidate."""
    from analyzer_benchmark.acceptance import WAIVED
    from analyzer_benchmark.frozen import build_source
    from analyzer_benchmark.records import receipt_bytes
    if resource['expected_build_sha256'] != build:
        raise CatalogError('Analyzer assessment differs from the active build')
    if resource['status'] == WAIVED:
        if (receipt_sha256 is not None or resource['measurement_status'] != 'missing'
                or resource['measurement'] is not None or resource['final_obligation'] != WAIVED):
            raise CatalogError('Unmeasured owner waiver cannot carry an analyzer receipt or measurement')
        return
    if resource['status'] != 'passed':
        raise CatalogError('Final analyzer evidence does not pass for the active build')
    source = build_source(root, build)
    if (source is None or sha256(receipt_bytes(source)) != receipt_sha256 or
            resource['measurement']['reference_package_sha256'] !=
            candidate['addon_sha256'][resource['measurement']['python_minor']]):
        raise CatalogError('Candidate, analyzer package and resource receipt must describe one build')


def assessed_inputs(root, cases, commit_id):
    from analyzer_benchmark.acceptance import evaluate
    from language_packaging.build import core_contents
    from release_packaging.archive import archive_bytes
    from release_packaging.build import literal, runtime_contents
    from reviews.repository import load_repository
    from wheel_distribution import PATCHHARBOR_INPUTS

    directory = root / 'verification/fixtures/final-acceptance'
    inputs, inputs_sha = read_object(directory / 'inputs.json')
    candidate = inputs['candidate']
    candidate_check = (candidate_evidence(directory, candidate, inputs['candidate_verification_sha256'])
                       if 'candidate_verification_sha256' in inputs else None)
    core = core_contents(root / 'src')
    build = literal(core['adapter/specroad/_build.py'], 'BUILD_METADATA')['build_sha256']
    core_members = {name.removeprefix('adapter/'): raw for name, raw in core.items()}
    runtime = runtime_contents(root / PATCHHARBOR_INPUTS)
    if (candidate['core_build_sha256'] != build or
            candidate['zipapp_sha256'] != sha256(archive_bytes(core_members)) or
            candidate['patchharbor_runtime_sha256'] not in {sha256(raw) for raw in runtime.values()}):
        raise CatalogError('Final candidate artifacts differ from the current Core or runtime')
    resource = evaluate(root, expected_build=build, commit_id=commit_id)
    bind_analyzer_receipt(root, build, candidate, inputs['analyzer_receipt_sha256'], resource)

    from .final_references import plan_duration_decision, reference_matrix
    measurements = reference_matrix(directory, inputs['section14'], build, candidate['declared_minors'])
    if commit_id == '20.n.C' and 'section14_plan_decision_sha256' in inputs:
        measurements['plan_decision'] = plan_duration_decision(
            directory, inputs['section14_plan_decision_sha256'], candidate, measurements)
    operator = operator_coverage(root, inputs['operator_review'], cases, build)
    _, corpus = load_repository(root / 'reviews')
    return {
        'input_sha256': inputs_sha, 'candidate': candidate, 'candidate_verification': candidate_check,
        'core_build_sha256': build,
        'analyzer_resources': resource, 'section14': measurements,
        'operator_review': operator,
        'corpus_reviews': [{key: result[key] for key in
            ('module_id', 'module_sha256', 'total', 'accepted', 'open', 'review_coverage_complete')}
            for result in corpus],
    }
