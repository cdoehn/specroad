"""One native assessment, with an optional non-authorizing work list."""
from collections import Counter
from datetime import datetime, timezone

import pytest

from specroad.authoring._inspection_snapshot import InspectionSnapshot
from specroad.cli import verification_reads
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.result_schemas import validate_result_document
from specroad.exchange._export_scope import native_scope_bindings
from specroad.model.canonical import canonical_json_bytes, canonical_json_sha256
from specroad.model.errors import ModelError
from specroad.planning import ReleaseReadinessContext, assess_release_readiness
from specroad.qualification.project import project_validation_inputs
from support.acceptance_cli import example
from support.domain import domain_value
from support.languages import small_restore_registry
from support.read_only import inventory, no_write_attempts
from support.records import ref, record_value
from support.relations import edge, rid
from test_release_readiness import NOW, POLICY, RELEASE, SCOPE_RELEASE, context, services
from test_release_readiness_right import blocker_case, passive, trusted, HUMAN
from test_relation_review_status import review, ACTOR


def work_list(data):
    validate_result_document('release-readiness-v2', data)
    view = data['explanation']
    assert view['input_sha256'] == data['input_sha256']
    assert not view['write_authorized'] and not view['approval_granted']
    findings = {gate['gate_id']: gate['findings'] for gate in data['gates']}
    traced = set()
    for name, group in view['groups'].items():
        items = group['items']
        for item in items:
            if name == 'checks':
                continue  # The verification and coverage gates report per subject.
            gate_id = item.get('gate_id', 'approval' if name == 'approvals' else name)
            assert item['finding_indices'] == sorted(set(item['finding_indices']))
            for position in item['finding_indices']:
                finding = findings[gate_id][position]
                assert finding['subject_id'] == item['subject_id']
                assert finding['reason'] in item['reasons']
                if name == 'relations':
                    assert item['id'] in finding['relation_ids']
                traced.add((gate_id, position))
        assert len(items) == group['total'] == len({row['id'] for row in items})
        assert group['by_status'] == Counter(row['status'] for row in items)
        assert group['open_count'] == sum(row['open'] for row in items)
        assert all(row['reasons'] and row['next_action'] and row['required_actor']
                   for row in items if row['open'])
    assert traced == {(gate, i) for gate, entries in findings.items() for i in range(len(entries))}
    return view


def test_cli_request_and_api_explain_the_same_provisional_release(tmp_path, monkeypatch):
    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz == timezone.utc
            return cls(2026, 10, 22, tzinfo=tz)

    monkeypatch.setattr(verification_reads, 'datetime', FixedClock)
    root = tmp_path / 'project'
    request = example(root, builtin_registry().resolve('release.readiness'))
    release_id = request['arguments']['id']
    request['options']['--explain'] = True
    before = inventory(root)
    with no_write_attempts():
        result = execute_request(request, cwd=root).result
        cli = execute(['release', 'readiness', release_id, '--project', str(root),
                       '--explain', '--format', 'pretty'], cwd=root).result
        snapshot = InspectionSnapshot(root, None, include_archive_objects=True, include_plan_sources=True)
        _, _, gates, _ = project_validation_inputs({**snapshot.raw, **snapshot.receipts.payloads})
        ctx = ReleaseReadinessContext(snapshot.model, release_id, evaluated_at=NOW,
                                      scope_bindings=native_scope_bindings(snapshot.model)[3])
        native = assess_release_readiness(ctx, gates=gates, explain=True)
    assert inventory(root) == before
    assert native.exit_code == cli.exit_code == result.exit_code == 3
    assert native.data == cli.as_dict()['result'] == result.as_dict()['result']
    view = work_list(native.data)
    assert view['provisional'] and 'stored_evaluation_missing' in view['provisional_reasons']
    row = next(item for item in view['groups']['approvals']['items'] if item['id'] == release_id)
    assert row['maturity'] == 'draft' and 'artifact_not_approved' in row['reasons']
    assert row['next_action'] == 'obtain_approval'
    seed = next(path for path in view['scope_paths'] if path['id'] == release_id)
    assert seed['via'] == 'seed' and seed['parent'] is None
    assert view['scope_error'] is None and row['finding_indices']
    invalid = native.data
    invalid['explanation']['approval_granted'] = True
    with pytest.raises(ModelError):
        validate_result_document('release-readiness-v2', invalid)


def test_explanation_keeps_all_native_gates_and_authenticated_risk_decision():
    records, decision = blocker_case()
    ctx = context(records, language_registry=small_restore_registry())
    options = dict(gates=services(ctx), blocker_reviews=[passive(decision)], blocker_verifier=trusted())
    with no_write_attempts():
        plain = assess_release_readiness(ctx, **options)
        shown = assess_release_readiness(ctx, explain=True, **options)
    assert plain.exit_code == shown.exit_code == 0
    data = shown.data
    view = work_list(data)
    assert not view['provisional'] and len(data['gates']) == 8
    del data['explanation']
    assert canonical_json_bytes(data) == canonical_json_bytes(plain.data)
    groups = view['groups']
    assert all(group['open_count'] == 0 for group in groups.values())
    [risk] = groups['risks']['items']
    assert risk['review_verified'] and risk['review']['reviewer'] == HUMAN
    assert risk['impact'] == 'high' and risk['decision'] == 'risk_accepted'
    assert risk['mitigation_ids'] == [ref()] and risk['acceptance_rationale']
    checks = groups['checks']['items']
    assert len(checks) == 3
    [check] = [row for row in checks if row['id'] in risk['check_ids']]
    assert check['key']['subject_artifact_id'] == ref()
    assert check['id'] == canonical_json_sha256(check['key'])
    [run] = check['runs']
    assert run['id'] == 'ci:expected' and run['result'] == 'passed'
    assert run['evidence'][0]['producer']['producer_type'] == 'ci'
    assert all(row['status'] == 'current' and row['review']['selected']
               for row in groups['relations']['items'])


def test_open_risk_and_required_check_remain_visible_without_a_run():
    release = domain_value('release', scope_descriptor=SCOPE_RELEASE, readiness_policy=POLICY)
    risk = domain_value('risk')
    contract = record_value('verification', subjects=[ref()], configuration_policy='independent')
    source = domain_value('requirement', verification_plan_status='planned', relations=[
        edge('scheduled_for', RELEASE, 1), edge('mitigates', risk['id'], 2),
        edge('verified_by', contract['id'], 3)])
    ctx = context([release, source, risk, contract], language_registry=small_restore_registry())
    report = assess_release_readiness(ctx, explain=True)
    assert report.exit_code == 3
    view = work_list(report.data)
    assert view['provisional']
    [check] = view['groups']['checks']['items']
    assert check['status'] == 'unselected' and check['runs'] == []
    assert check['key'] == dict(subject_artifact_id=ref(), contract_id=contract['id'],
                                test_id=None, check_id='overall')
    [item] = view['groups']['risks']['items']
    assert item['required_actor'] == 'authenticated_human'
    assert item['check_ids'] == [check['id']] and item['review'] is None
    assert item['acceptance_rationale'] is None and not item['review_verified']
    assert 'risk_status_open' in item['reasons']
    assert view['groups']['relations']['by_status'] == {'missing': 3}
    steps = {step['id']: step for step in view['scope_paths'] if step['kind'] == 'artifact'}
    assert steps[RELEASE]['parent'] is None
    assert steps[ref()]['via'] == 'incoming_seed' and steps[ref()]['parent']['identity'] == RELEASE
    assert steps[risk['id']]['parent']['identity'] == ref()
    assert steps[risk['id']]['relation_id'] == rid(2)


def test_rejection_has_its_own_reason_and_actor_even_when_another_link_is_missing():
    release = domain_value('release', scope_descriptor=SCOPE_RELEASE, readiness_policy=POLICY)
    target = domain_value('decision')
    source = domain_value('requirement', relations=[edge('scheduled_for', RELEASE, 6),
                                                    edge('derived_from', target['id'], 7)])
    rejected = review(dict(source, relations=source['relations'][1:]), target, decision='rejected')
    ctx = context([release, source, target, rejected], language_registry=small_restore_registry())
    report = assess_release_readiness(ctx, explain=True)
    assert not report.data['ready']
    group = work_list(report.data)['groups']['relations']
    assert group['by_status'] == {'missing': 1, 'rejected': 1}
    missing, denied = group['items']
    assert missing['review'] is None and missing['next_action'] == 'review_relation'
    assert denied['id'] == rid(7) and denied['relation_type'] == 'derived_from'
    assert denied['target_id'] == target['id'] and denied['subject_id'] == source['id']
    assert denied['review']['reviewer'] == ACTOR and denied['review']['decision'] == 'rejected'
    assert denied['review']['reason'] == rejected['reason'] and denied['review_in_scope'] is True
    assert missing['review_in_scope'] is None and denied['review']['selected']
    assert 'current_review_rejected' in denied['reasons']
    assert denied['next_action'] == 'resolve_rejection'


def test_explanation_has_no_implicit_or_repeatable_activation(tmp_path):
    request = example(tmp_path / 'project', builtin_registry().resolve('release.readiness'))
    args = ['release', 'readiness', request['arguments']['id']]
    assert execute([*args, '--explain', '--explain'], cwd=tmp_path / 'project').result.exit_code == 2
    assert execute(['coverage', '--explain'], cwd=tmp_path / 'project').result.exit_code == 2
    with pytest.raises(ModelError, match='readiness_explain_boolean_required'):
        assess_release_readiness(None, explain='true')
