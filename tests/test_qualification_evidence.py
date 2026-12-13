"""Historical Evidence stays record-specific across shared subjects and runs."""
from unittest.mock import Mock, patch

import pytest

from specroad.changes._evidence_runs import RecordedRuns
from specroad.changes.target_values import TargetError
from specroad.model.canonical import canonical_json_bytes as encode
from specroad.model.errors import ModelError
from specroad.qualification.errors import QualificationError
from specroad.qualification.evidence import evidence_assessments
from specroad.storage.domain_artifact import DomainArtifact
from specroad.storage.json_syntax import parse_json_object
from specroad.storage.record_artifact import RecordArtifact
from specroad.verification import (VerificationContext, VerificationContract, VerificationTest,
                                   assess_verification_context)
from support.domain import domain_value
from support.records import record_value, ref
from support.targets import model


def test_consistent_runs_scan_the_snapshot_once_for_all_records():
    first = record_value('evidence')
    run = first['run_context']
    repeated = {**first, 'id': ref('EVD', '1'), 'result': 'passed',
                'run_context': {**run, 'check_id': 'another-check', 'test_id': ref('TEST')}}
    separate = {**first, 'id': ref('EVD', '2'),
                'run_context': {**run, 'run_id': 'ci:other', 'subject_id': 'other-product'}}
    unbound = {**first, 'id': ref('EVD', '3'), 'run_context': None, 'unbound_reason': 'Unknown run'}
    records = [first, repeated, separate, unbound]
    state = Mock(wraps={v['id']: v for v in [domain_value(), *records]})
    history = RecordedRuns(state)
    for record in records:
        history.check(record)
    state.values.assert_called_once_with()


def test_snapshot_reuses_subjects_and_preserves_every_individual_report():
    requirement = domain_value('requirement')
    test = record_value('test')
    slot = {'check_id': 'overall', 'test_id': test['id'], 'dimension': 'overall'}
    contracts = [VerificationContract(encode(record_value('verification', id=ref('VER', digit),
                 evidence_slots=[slot], configuration_policy='independent'))) for digit in ('1', '2')]
    subjects = [DomainArtifact(encode(requirement)), VerificationTest(encode(test)), *contracts]
    bindings = [VerificationContext(subject, configuration=None).subject_binding for subject in subjects]
    run = {**record_value('evidence')['run_context'], 'test_id': test['id']}
    independent = record_value('evidence', id=ref('EVD', '2'), configuration_policy='independent',
                               configuration_hash=None, result='passed', run_context=run, subjects=bindings)
    bound = record_value('evidence', id=ref('EVD', '1'), configuration_policy='bound',
                         configuration_hash='a' * 64, run_context=None, unbound_reason='Manual observation',
                         subjects=bindings[:2])

    for changed in (False, True):
        if changed:
            subjects[0] = DomainArtifact(encode({**requirement, 'title': 'Changed requirement'}))
        snapshot = model([independent, bound, *(subject.data for subject in reversed(subjects))])
        expected = []
        for value in (bound, independent):
            record = RecordArtifact(encode(value))
            for binding in value['subjects']:
                subject_id = binding['artifact_id']
                subject = next(item for item in subjects if item.data['id'] == subject_id)
                if value is bound:
                    matches = [None]
                elif subject in contracts:
                    matches = [subject]
                else:
                    matches = contracts  # The requirement and test belong to both contracts.
                for contract in matches:
                    fresh = VerificationContext(subject, configuration=None)
                    expected.append(assess_verification_context(fresh, record, contract=contract).data)

        with patch('specroad.qualification.evidence.VerificationContext', wraps=VerificationContext) as construct:
            actual = evidence_assessments(snapshot)
        assert sorted(call.args[0].data['id'] for call in construct.call_args_list) == sorted(
            item.data['id'] for item in subjects)
        assert encode(list(actual)) == encode(expected)
        assert len(actual) == 8
        assert all(r['evidence_result'] == 'failed' for r in actual[:2])
        assert all(r['evidence_result'] == 'passed' for r in actual[2:])
        assert ('subject_context_changed' in actual[2]['reasons']) == changed


@pytest.mark.parametrize('field,different', [('subject_id', 'other'), ('subject_state_sha256', 'e' * 64)],
                         ids=['other-subject', 'other-state'])
def test_conflicting_run_is_reported_at_its_first_record(field, different):
    observed = record_value('evidence', id=ref('EVD', '1'), configuration_policy='independent',
                            configuration_hash=None)
    run = observed['run_context']
    changed = {**observed, 'id': ref('EVD', '2'), 'run_context': {**run, field: different}}
    repeated = {**observed, 'id': ref('EVD', '3')}
    # A later conflicting binding takes precedence over the first record's missing subject.
    with pytest.raises(TargetError) as caught:
        evidence_assessments(model([repeated, changed, observed]))
    assert caught.value.reason == 'evidence_run_identity_conflict'
    assert caught.value.pointer == '/evidence/run_context' and caught.value.exit_code == 3

    # An earlier, unrelated record still reports its own failure first.
    earlier = {**observed, 'id': ref('EVD', '0'), 'run_context': {**run, 'run_id': 'other:run'}}
    with pytest.raises(QualificationError) as caught:
        evidence_assessments(model([changed, observed, earlier]))
    assert caught.value.reason == 'restore_evidence_subject_missing'
    assert earlier['id'] in caught.value.path


def test_native_run_is_checked_against_the_qualified_historical_original():
    from specroad.bundles._payload_model import owned_payload_model
    from specroad.profiles import ProfileResource
    from support.legacy_manifest import migrated
    from support.migration_history import EVIDENCE, REQUIREMENT, evidence_source

    _, files, _ = migrated(evidence_source())
    old = parse_json_object(files[EVIDENCE])
    subject = VerificationContext(DomainArtifact(files[REQUIREMENT]), configuration=None)
    record = record_value('evidence', id=ref('EVD', '3'), subjects=[subject.subject_binding],
                          run_context=old['run_context'], configuration_policy='bound',
                          configuration_hash='a' * 64)
    path = 'spec/evidence/' + record['id'] + '.json'

    def snapshot():
        return owned_payload_model({**files, path: encode(record)}, source_label='test:mixed-history',
                                   profile_keys=(ProfileResource(files['profiles/core.json']).key,))

    reports = evidence_assessments(snapshot())
    assert [r['evidence_id'] for r in reports] == [old['id'], old['id'], record['id']]
    assert all(r['historical_integrity_verified'] and r['reasons'] == ['migration_context_unverified']
               for r in reports[:2])
    assert reports[-1]['reasons'] == ['configuration_changed']
    record['run_context'] = {**old['run_context'], 'subject_id': 'another-product'}
    with pytest.raises(TargetError) as caught:
        evidence_assessments(snapshot())
    assert caught.value.reason == 'evidence_run_identity_conflict'


@pytest.mark.parametrize('damage', ['missing-field', 'unhashable-run-id'])
def test_invalid_run_retains_native_diagnostic_and_record_order(damage):
    damaged = record_value('evidence', id=ref('EVD', '2'), configuration_policy='bound',
                           configuration_hash='a' * 64)
    if damage == 'missing-field':
        del damaged['run_context']['subject_state_sha256']
    else:
        damaged['run_context']['run_id'] = []
    snapshot = model([damaged])
    document, = snapshot.documents
    with pytest.raises(ModelError) as expected:
        RecordArtifact(document.content, expected_type='evidence', path=document.path)
    with pytest.raises(ModelError) as caught:
        evidence_assessments(snapshot)
    assert caught.value.diagnostic() == expected.value.diagnostic()

    earlier = record_value('evidence', id=ref('EVD', '1'))
    with pytest.raises(QualificationError) as caught:
        evidence_assessments(model([damaged, earlier]))
    assert caught.value.reason == 'restore_evidence_configuration_provider_required'
    assert earlier['id'] in caught.value.path
