"""Differential checks on a single contract and a handful of native records."""
import json
import re
from subprocess import CompletedProcess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from specroad.changes.target_values import TargetError
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.requests import CommandRequest
from specroad.cli.self_description import describe_command
from specroad.model.canonical import canonical_json_bytes as encode
from specroad.qualification import _evidence_jobs as workers, evidence
from specroad.qualification.errors import QualificationError
from specroad.storage.domain_artifact import DomainArtifact
from specroad.storage.record_artifact import RecordArtifact
from specroad.verification import VerificationContext, VerificationContract, assess_verification_context
from support.domain import domain_value
from support.read_only import inventory, no_write_attempts
from support.records import record_value, ref
from support.reference_project import records, write
from support.targets import model
from test_document_reference_pass import invoke


def _sample():
    requirement = domain_value('requirement')
    contract = record_value('verification', configuration_policy='independent')
    subjects = [DomainArtifact(encode(requirement)), VerificationContract(encode(contract))]
    bindings = [VerificationContext(s, configuration=None).subject_binding for s in subjects]
    first = record_value('evidence', id=ref('EVD', '1'), configuration_policy='independent',
                         configuration_hash=None, result='passed', subjects=bindings)
    second = record_value('evidence', id=ref('EVD', '2'), configuration_policy='independent',
                          configuration_hash=None, subjects=bindings)
    return requirement, contract, first, second


def test_cache_reuses_only_contract_inputs_within_one_pass():
    requirement, contract, first, second = _sample()
    for changed in (False, True):
        if changed:
            contract['procedure'] = ['Inspect the revised inputs']
        typed = VerificationContract(encode(contract))
        expected = [assess_verification_context(VerificationContext(subject, configuration=None),
                    RecordArtifact(encode(record)), contract=typed).data
                    for record in (first, second)
                    for subject in (DomainArtifact(encode(requirement)), typed)]
        snapshot = model([second, contract, first, requirement])
        with patch.object(evidence, 'prepare_contract', wraps=evidence.prepare_contract) as prepare:
            actual = evidence.evidence_assessments(snapshot)
        assert prepare.call_count == 1
        assert encode(list(actual)) == encode(expected)
        assert [row['evidence_result'] for row in actual] == ['passed'] * 2 + ['failed'] * 2
        assert all(('contract_context_changed' in row['reasons']) == changed for row in actual)
        actual[0]['contract'].clear()
        assert actual[1]['contract'] == expected[1]['contract']


def test_cli_parallel_full_report_matches_uncached_and_serial_bytes(tmp_path):
    requirement, contract, first, second = _sample()
    bound = record_value('evidence', id=ref('EVD', '3'), configuration_policy='bound',
                         configuration_hash='d' * 64, subjects=first['subjects'][:1])
    root = tmp_path / 'project'
    values = [*records(0)[:2], requirement, contract, first, second, bound]
    write(root, values)
    before = inventory(root)
    argv = ['validate', '--project', str(root), '--strict', '--format', 'json']
    with no_write_attempts():
        with patch.object(evidence, 'cache', lambda prepare: prepare):
            expected = invoke(argv)
        assert expected[0] == 0, expected
        assert invoke([*argv, '--jobs=1']) == expected
    checked = json.loads(expected[1])['result']['checked_ids']
    assert checked == sorted(value['id'] for value in values)
    with no_write_attempts(allow_subprocess=True), patch.object(workers, '_cpu_count', return_value=2), \
         patch.object(workers, 'run_child', wraps=workers.run_child) as children, \
         patch.object(evidence, '_local_reports', side_effect=AssertionError('unexpected serial fallback')):
        observed = invoke([*argv, '--jobs', '4'])
    assert observed == expected
    assert children.call_count == 2
    batches = []
    for call in children.call_args_list:
        assert call.args[0][1:4] == ('-I', '-S', '-B')
        rows = [json.loads(text) for _, text in json.loads(call.kwargs['input_bytes'])]
        assert all(row['artifact_type'] not in ('document', 'section') for row in rows)
        batches.append([row['id'] for row in rows if row['artifact_type'] == 'evidence'])
    assert sorted(batches) == [[first['id'], bound['id']], [second['id']]]
    assert inventory(root) == before


def test_failed_partitions_restore_the_first_serial_diagnostic(tmp_path):
    requirement, contract, first, second = _sample()
    first['run_context']['check_id'] = 'unassigned'
    del second['configuration_hash']
    root = tmp_path / 'project'
    write(root, [*records(0)[:2], requirement, contract, second, first])
    argv = ['validate', requirement['id'], '--project', str(root), '--format', 'json']
    expected = invoke(argv)
    assert expected[0] == 3 and b'restore_evidence_contract_required' in expected[1]
    with patch.object(workers, '_cpu_count', return_value=2), \
         patch.object(workers, 'run_child', wraps=workers.run_child) as children, \
         patch.object(evidence, '_local_reports', wraps=evidence._local_reports) as replay:
        assert invoke([*argv, '--jobs', '2']) == expected
    assert children.call_count == 2 and replay.call_count == 1


def test_run_conflict_across_partitions_is_checked_before_workers():
    requirement, contract, first, second = _sample()
    second['run_context']['subject_state_sha256'] = '0' * 64
    snapshot = model([requirement, contract, first, second])
    with patch.object(workers, 'check_partitions', side_effect=AssertionError('inconsistent index')):
        with pytest.raises(TargetError) as serial:
            evidence.check_evidence(snapshot, jobs=1)
        with pytest.raises(TargetError) as other:
            evidence.check_evidence(snapshot, jobs=2)
    assert other.value.reason == 'evidence_run_identity_conflict'
    assert other.value.diagnostic() == serial.value.diagnostic()


@pytest.mark.parametrize('fault', ['launch', 'incomplete', 'wrong-input'])
def test_unconfirmed_worker_cannot_hide_a_bad_record(fault):
    requirement, contract, first, second = _sample()
    second['run_context']['check_id'] = 'missing'
    snapshot = model([first, second, requirement, contract])

    def interrupted(command, *, input_bytes, **options):
        if fault == 'launch':
            raise OSError('worker unavailable')
        if fault == 'incomplete':
            response = workers._receipt(input_bytes, [])
        else:
            ids = [json.loads(text)['id'] for _, text in json.loads(input_bytes)]
            response = workers._receipt(b'other request', [ids[-1]])
        return CompletedProcess(command, 0, response, b'')

    with patch.object(workers, '_cpu_count', return_value=2), \
         patch.object(workers, 'run_child', side_effect=interrupted) as children, \
         pytest.raises(QualificationError) as error:
        evidence.check_evidence(snapshot, jobs=2)
    assert children.called and error.value.reason == 'restore_evidence_contract_required'
    assert second['id'] in error.value.path


def test_failed_launch_cannot_mask_another_workers_cleanup_failure():
    requirement, contract, first, second = _sample()
    snapshot = model([requirement, contract, first, second])

    def failure(command, *, input_bytes, **options):
        if first['id'].encode() in input_bytes:
            raise OSError('worker unavailable')
        child = SimpleNamespace(pid=1234, returncode=None, stdin=None, stdout=None, stderr=None)
        raise workers.ChildCleanupError(child, [('wait', OSError())], interrupted=False)

    with patch.object(workers, '_cpu_count', return_value=2), \
         patch.object(workers, 'run_child', side_effect=failure), \
         pytest.raises(OSError, match='child_cleanup_incomplete'):
        evidence.check_evidence(snapshot, jobs=2)


def test_no_worker_for_single_record_or_single_cpu():
    requirement, contract, first, second = _sample()
    with no_write_attempts():
        evidence.check_evidence(model([requirement, contract, first]), jobs=4)
        with patch.object(workers, '_cpu_count', return_value=1):
            evidence.check_evidence(model([requirement, contract, first, second]), jobs=4)


def test_validate_jobs_has_one_positive_decimal_cli_and_request_contract():
    registry = builtin_registry()
    schema = describe_command(registry, 'validate')['request_schema']
    jobs = schema['properties']['options']['properties']['--jobs']
    assert jobs['type'] == 'string' and re.fullmatch(jobs['pattern'], '4')
    assert registry.bind_request(CommandRequest('validate', options={'--jobs': '4'})).options['--jobs'] == '4'
    with no_write_attempts():
        for value in ('0', '-1', '+2', '1.0', 'many', '２'):
            assert not re.fullmatch(jobs['pattern'], value)
            assert execute(['validate', '--jobs', value], registry=registry).result.exit_code == 2
            request = {'command_id': 'validate', 'options': {'--jobs': value}}
            assert execute_request(request, registry=registry).result.exit_code == 2
        for argv in (['lint', '--jobs', '2'], ['validate', '--jobs'], ['validate', '--jobs=2', '--jobs=3']):
            assert execute(argv, registry=registry).result.exit_code == 2
