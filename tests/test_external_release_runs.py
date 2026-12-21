"""Small synthetic trusted inventory. Actual native checks, selection, gates and CLI."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256

import pytest

from specroad.authoring._inspection_snapshot import InspectionSnapshot
from specroad.cli import verification_reads
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.cli.result_schemas import validate_result_document
from specroad.cli.self_description import describe_command
from specroad.exchange._export_scope import native_scope_bindings
from specroad.model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from specroad.model.errors import ModelError
from specroad.planning import ReleaseReadinessContext, assess_release_readiness
from specroad.planning.external_runs import ExternalRunGrant, external_run_request
from specroad.qualification.project import project_validation_inputs
from specroad.qualification.services import QualificationServices
from specroad.storage.domain_artifact import DomainArtifact
from specroad.storage.record_artifact import RecordArtifact
from specroad.verification import (VerificationContext, VerificationContract, VerificationTest,
                                   assess_verification_context)
from support.acceptance_cli import project
from support.domain import domain_value
from support.languages import small_restore_registry
from support.read_only import inventory, no_write_attempts
from support.records import record_value, ref
from support.relations import edge
from test_release_readiness import NOW, RELEASE, SCOPE_RELEASE, POLICY, context, gates, release_case, services
from test_release_readiness_right import refresh_reviews
from test_verification_evaluation import INPUTS, descriptor
from test_verification_run_selection import observation


def fixture(*, run='ci:first'):
    key = dict(subject_artifact_id=ref(), contract_id=ref('VER'), test_id=ref('TEST'), check_id='overall')
    evaluation = descriptor(required_runs=[dict(key, run_ids=[run])])
    release = domain_value('release', scope_descriptor=SCOPE_RELEASE,
        readiness_policy=dict(POLICY, verification_evaluation=evaluation.data))
    subject = domain_value('requirement', verification_plan_status='planned', relations=[
        edge('scheduled_for', RELEASE, 1), edge('verified_by', ref('VER'), 2)])
    contract = record_value('verification', subjects=[ref()], configuration_policy='independent',
        evidence_slots=[dict(check_id='overall', test_id=ref('TEST'), dimension='overall')])
    return [release, subject, contract, record_value('test')], evaluation


def package(ctx, values, evaluation, *, token='1', result='passed'):
    request = external_run_request(ctx)
    rows = []
    for position, (slot, binding) in enumerate(request['slots'].items()):
        evidence = observation(values, evaluation, binding['key'], run=binding['run_id'],
            token=str(int(token) + position), result=result, produced_at='2026-10-21T18:00:00Z')
        evidence['configuration_policy'] = 'independent'
        rows.append(dict(slot_sha256=slot, evidence=evidence))
    return dict(format_version='external-runs-v1', target_sha256=request['target_sha256'],
                observations=rows)


def authority(document):
    # Freeze the independent original before handing any caller bytes to the reader.
    return ExternalRunGrant('release-office', 'approval-127', document['target_sha256'],
        sha256(jcs(document)).hexdigest(), 'ci', 'test-ci', '2026-10-21T00:00:00Z',
        '2026-10-23T00:00:00Z', False)


def test_native_release_passes_with_authorized_technical_evidence_only_for_this_call():
    values, evaluation = release_case()
    values = [v for v in values if v['artifact_type'] != 'evidence']
    for value in values:
        if value['artifact_type'] == 'verification':
            value['relations'] = []
    values = refresh_reviews(values)
    ctx = context(values, language_registry=small_restore_registry())
    before = ctx._verification.sha256, ctx.work_input, ctx._model.source_files
    document = package(ctx, values, evaluation)
    grant = authority(document)
    native = services(ctx)
    with no_write_attempts():
        strict = assess_release_readiness(ctx, gates=native)
        admitted = assess_release_readiness(ctx, gates=native, explain=True,
            external_runs=jcs(document), run_authority=lambda request: grant)
        again = assess_release_readiness(ctx, gates=native)
    assert strict.sha256 == again.sha256 and strict.exit_code == 3
    assert 'external_runs' not in strict.data
    assert before == (ctx._verification.sha256, ctx.work_input, ctx._model.source_files)
    report = admitted.data
    validate_result_document('release-readiness-v2', report)
    assert admitted.exit_code == 0 and report['ready'] and not report['provisional'], [
        f for gate in report['gates'] for f in gate['findings']]
    assert not report['approval_granted'] and not report['release_baseline_authorized']
    assert not report['write_authorized'] and report['input_sha256'] == digest(report['binding'])
    detail = report['external_runs']
    assert detail['status'] == 'verified' and report['binding']['external_runs_sha256'] == digest(detail)
    assert len(detail['assignments']) == 3
    assert all(r['machine_verified'] and r['result'] == 'passed' for r in detail['assignments'])
    assert gates(admitted)['relations']['findings'] == gates(strict)['relations']['findings'] == []
    view = report['explanation']['groups']
    assert all(e['producer']['producer_type'] == 'ci' for row in view['checks']['items']
               for run in row['runs'] for e in run['evidence'])
    assert all(r['relation_type'] != 'produces' for r in view['relations']['items'])
    for item in detail['assignments']:
        [evidence] = item['evidence']
        assert evidence['evidence_id'] not in gates(admitted)['approval']['subject_ids']
        assert evidence['freshness'] == 'current'
    # Existing role/permission and result contracts are closed.
    detail['assignments'][0]['approval_granted'] = True
    with pytest.raises(ModelError):
        validate_result_document('release-readiness-v2', report)


def test_cli_request_and_api_use_one_independent_inventory_and_preserve_unreviewed_edges(tmp_path, monkeypatch):
    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz == timezone.utc
            return cls(2026, 10, 22, tzinfo=tz)

    monkeypatch.setattr(verification_reads, 'datetime', FixedClock)
    root = tmp_path / 'project'
    values, evaluation = fixture()
    project(root, artifacts=values)
    for name, content in INPUTS.items():
        path = tmp_path / 'product' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    roles = {name: 'input' for name in INPUTS}
    files, bundle = tmp_path / 'files.json', tmp_path / 'runs.json'
    files.write_bytes(jcs(dict(format_version='verification-files-v1',
                               root=str(tmp_path / 'product'), roles=roles)))
    snapshot = InspectionSnapshot(root, None, include_archive_objects=True, include_plan_sources=True)
    ctx = ReleaseReadinessContext(snapshot.model, RELEASE, evaluated_at=NOW,
        scope_bindings=native_scope_bindings(snapshot.model)[3], inputs=dict(INPUTS), input_roles=roles)
    document = package(ctx, values, evaluation)
    bundle.write_bytes(jcs(document))
    grant = authority(document)
    calls = []

    def provider(request):
        calls.append(request['target_sha256'])
        return grant if request['target_sha256'] == grant.target_sha256 else None

    host = QualificationServices(external_runs=provider)
    builder = InvocationContextBuilder(restore_services=host)
    options = {'--evaluation-inputs': str(files), '--external-runs': str(bundle), '--explain': True,
               '--format': 'json'}
    args = ['release', 'readiness', RELEASE, '--external-runs', str(bundle),
            '--evaluation-inputs', str(files), '--explain', '--format', 'json']
    before = inventory(root)
    with no_write_attempts():
        _, _, native, _ = project_validation_inputs({**snapshot.raw, **snapshot.receipts.payloads}, services=host)
        api = assess_release_readiness(ctx, gates=native, external_runs=bundle.read_bytes(),
                                       run_authority=provider, explain=True)
        cli = execute(args, cwd=root, context_builder=builder).result
        structured = execute_request(dict(command_id='release.readiness', arguments={'id': RELEASE},
            options=options), cwd=root, context_builder=builder).result
        unauthorized = execute(args, cwd=root).result
    assert inventory(root) == before and calls == [grant.target_sha256] * 3
    assert api.exit_code == cli.exit_code == structured.exit_code == 3
    assert cli.as_dict()['result'] == structured.as_dict()['result'] == api.data
    validate_result_document('release-readiness-v2', api.data)
    assert api.data['external_runs']['status'] == 'verified'
    assert gates(api)['verification']['status'] == gates(api)['coverage']['status'] == 'passed'
    assert gates(api)['relations']['findings'] and gates(api)['approval']['findings']
    assert unauthorized.exit_code == 3
    assert unauthorized.as_dict()['result']['external_runs']['reasons'] == ['external_run_authority_unavailable']


def test_generated_label_wrong_producer_and_a_changed_file_cannot_authorize_a_run():
    values, evaluation = fixture()
    ctx = context(values, language_registry=small_restore_registry())
    document = package(ctx, values, evaluation)
    assert document['observations'][0]['evidence']['origin'] == 'generated_internal'
    grant = authority(document)
    raw = jcs(document)
    for service, payload, reason in [
            (None, raw, 'external_run_authority_unavailable'),
            (lambda _: True, raw, 'external_run_grant_required'),
            (lambda _: replace(grant, producer_id='other'), raw, 'external_run_producer_forbidden'),
            (lambda _: grant, raw + b'\n', 'external_run_file_changed'),
            (lambda _: replace(grant, target_sha256='0'*64), raw, 'external_run_grant_target_changed')]:
        result = assess_release_readiness(ctx, external_runs=payload, run_authority=service)
        detail = result.data['external_runs']
        assert result.exit_code == 3 and detail['status'] == 'rejected'
        assert detail['reasons'] == [reason] and not detail['assignments']
        assert any(row['reason'] == reason for row in gates(result)['verification']['findings'])
    with pytest.raises(ModelError, match='external_run_file_invalid'):
        assess_release_readiness(ctx, external_runs=jcs(dict(document, authorized=True)))


def _compare_mixed_contexts(result, values, submitted):
    """Compare all three bindings per observation with the public single-pair API."""
    [coverage] = [row['observation'] for row in gates(result)['coverage']['evidence_bindings']
                  if 'observation' in row]
    replaced = coverage['aggregation']['replacement_assessment']
    assessment = replaced['assessment']
    assert replaced['assessment_sha256'] == digest(assessment)
    assert assessment['selection_sha256'] == digest(assessment['selection'])
    [check] = assessment['checks']
    [run] = check['runs']
    _, requirement, verification, test, stored = values
    contract = VerificationContract(jcs(verification))
    subjects = {requirement['id']: DomainArtifact(jcs(requirement)), verification['id']: contract,
                test['id']: VerificationTest(jcs(test))}
    contexts = [VerificationContext(subjects[key], configuration=None) for key in sorted(subjects)]
    originals = {value['id']: value for value in (submitted, stored)}
    assert [row['evidence_id'] for row in run['evidence']] == sorted(originals)
    for row in run['evidence']:
        record = RecordArtifact(jcs(originals[row['evidence_id']]), expected_type='evidence')
        expected = [assess_verification_context(ctx, record, contract=contract).data for ctx in contexts]
        assert jcs(row['context_assessments']) == jcs(expected)


def test_current_failure_from_either_inventory_remains_blocking():
    values, evaluation = fixture()
    [key] = evaluation.data['required_runs']
    failed = observation(values, evaluation, key, run='ci:first', token='3')
    failed['configuration_policy'] = 'independent'
    values.append(failed)
    ctx = context(values, language_registry=small_restore_registry())
    document = package(ctx, values, evaluation)
    grant = authority(document)
    result = assess_release_readiness(ctx, external_runs=jcs(document), run_authority=lambda _: grant)
    assert gates(result)['verification']['status'] == 'failed'
    assert 'required_evidence_outside_scope' in {row['reason'] for row in gates(result)['coverage']['findings']}
    [assignment] = result.data['external_runs']['assignments']
    assert not assignment['machine_verified'] and assignment['result'] == 'failed'
    assert [row['evidence_id'] for row in assignment['evidence']] == [ref('EVD', '1')]
    _compare_mixed_contexts(result, values, document['observations'][0]['evidence'])
    # An additional authenticated failure in the same slot must also survive.
    fresh = context(values[:-1], language_registry=small_restore_registry())
    document = package(fresh, values[:-1], evaluation)
    other = deepcopy(document['observations'][0])
    other['evidence'].update(id=ref('EVD', '2'), result='failed')
    document['observations'].insert(0, other)
    grant = authority(document)
    result = assess_release_readiness(fresh, external_runs=jcs(document), run_authority=lambda _: grant)
    assert gates(result)['verification']['status'] == 'failed'
    [assignment] = result.data['external_runs']['assignments']
    assert [e['result'] for e in assignment['evidence']] == ['passed', 'failed']
    assert assignment['machine_verified'] is False


def test_discovery_limits_external_runs_to_readiness_and_keeps_strict_example():
    registry = builtin_registry()
    flag = '--external-runs'
    assert [cmd.command_id for cmd in registry.commands
            if any(option.flag == flag for option in cmd.options)] == ['release.readiness']
    surface = describe_command(registry, 'release.readiness')
    options = surface['request_schema']['properties']['options']
    assert flag not in options.get('required', [])
    assert 'external-runs-v1' in options['properties'][flag]['description']
    assert flag not in surface['examples'][0].get('options', {})
