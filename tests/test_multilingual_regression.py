"""Public Plan and requirement hashes, independent analysis IDs and Appendix U.3."""
from hashlib import sha256

from specroad.analyzers.file_adapter import default_inputs
from specroad.analyzers.requests import AnalyzerRequest
from specroad.analyzers.subjects import request_from_project
from specroad.model.canonical import canonical_json_bytes
from support.plan_language import PLAN, project
from support.read_only import inventory
from support.srx_numeric import vectors
from support.srx_vectors import assert_case, numeric_case


def test_analysis_identity_leaves_mixed_subject_hashes_and_u3_results_intact(tmp_path):
    plan, _, requirement, carrier = project(tmp_path)
    originals = {value['id']: value for value in (plan, requirement)}
    before = inventory(tmp_path)
    inputs = default_inputs({})
    selected = [PLAN, requirement['id']]
    first = request_from_project(tmp_path, **inputs, subject_ids=selected, analysis_id='first')
    for index, vector in enumerate(vectors()):
        assert_case(numeric_case(vector, index))
    second = request_from_project(tmp_path, **inputs, subject_ids=selected, analysis_id='second')
    assert first.binding['request_id'] == 'first' and second.binding['request_id'] == 'second'
    assert first.binding['snapshot_sha256'] == second.binding['snapshot_sha256']
    assert first.data['subjects'] == second.data['subjects']
    expected = {(PLAN, '/title'), (PLAN, '/description'), (requirement['id'], '/statement')}
    assert {(s['artifact_id'], s['field_pointer']) for s in second.data['subjects']} == expected
    for subject in second.data['subjects']:
        original = originals[subject['artifact_id']]
        value = original[subject['field_pointer'][1:]]
        assert subject['declared_language'] == original['language']
        assert subject['value'] == value
        assert subject['value_sha256'] == sha256(canonical_json_bytes(value)).hexdigest()
        assert subject['artifact_sha256'] == sha256(canonical_json_bytes(original)).hexdigest()
    resource, = second.data['context']['resources']
    assert resource['value']['byte_sha256'] == sha256(carrier).hexdigest()
    assert AnalyzerRequest(second.canonical_bytes).binding == second.binding
    assert inventory(tmp_path) == before


def test_decimal_context_does_not_change_u3_or_region_and_script_decisions():
    from specroad.analyzers.language_comparison import compare_language
    from specroad.analyzers.language_scores import decide_scores
    from specroad.model.language_packages import range_matches
    from specroad.storage.language_registry import bundled_language_registry
    from support.srx_numeric import changed_defaults, context_state

    registry = bundled_language_registry()
    with changed_defaults() as current:
        before = context_state(current)
        for index, vector in enumerate(vectors()):
            assert_case(numeric_case(vector, index))
        for declared, predicted, other, expected in (
                ('en-IN', 'en', 'de', 'compatible'),
                ('cmn-Hans-CN', 'zh', 'en', 'compatible_coarse'),
                ('cmn-Hant-TW', 'zh', 'en', 'compatible_coarse')):
            decision = decide_scores([(predicted, 0.9), (other, 0.1)])
            assert decision.status == 'detected' and decision.scores[0][1] == '0.900000000000'
            comparison = compare_language(declared, decision, registry=registry).data
            assert comparison['status'] == expected and comparison['declared_language'] == declared
            assert comparison['detected_language'] == predicted
            assert comparison['region_checked'] is comparison['script_checked'] is False
            assert range_matches(predicted, declared) == (expected == 'compatible')
            below = decide_scores([(predicted, 0.8999999999994), (other, 0.1000000000006)])
            assert below.status == 'undetermined' and compare_language(declared, below, registry=registry) is None
        assert context_state(current) == before
