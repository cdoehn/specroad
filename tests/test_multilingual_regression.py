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
