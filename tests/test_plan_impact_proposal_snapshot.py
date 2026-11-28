"""Native Proposal checks retain and recheck original Markdown carriers."""
import pytest

from specroad.authoring.native_generic import author_generic
from specroad.model.paths import artifact_path
from specroad.proposals import check
from support.native_plan_authoring import ACTOR, ALLOW, files, proposal_input
from support.plan_impact import native


def proposed(root):
    root, data, _ = native(root, stale=False)
    requirement = data[0]
    outcome = author_generic(root, {
        'command_id': 'artifact.update', 'target': requirement['id'],
        'expected_revision': requirement['revision'],
        'patch': [{'op': 'replace', 'path': '/title', 'value': 'Proposed requirement'}]},
        actor=ACTOR, authority=ALLOW, request_id='plan-carrier-proposal',
        as_proposal=True, proposal_fields=proposal_input())
    path = artifact_path('implementation_plan', data[3]['id'], 'SR')
    return outcome['proposal']['id'], path


@pytest.mark.parametrize('change', ['bytes', 'added', 'removed'])
def test_final_plan_reread_rejects_competing_bytes_or_membership(tmp_path, monkeypatch, change):
    root = tmp_path / 'project'
    identifier, path = proposed(root)
    isolate = check._isolated
    expected = {}

    def race(*args):
        isolate(*args)  # Real basis/target validation, lint, rendering and diff.
        report = args[3]
        assert report['plan_impact']['complete'] and len(report['plan_impacts']) == 4
        for side in ('basis', 'target'):
            assert report['checks']['validation'][side]['model_valid'] is True
        if change == 'bytes':
            carrier = root / path
            carrier.write_bytes(carrier.read_bytes() + b'\nConcurrent human note.\n')
        elif change == 'removed':
            (root / path).unlink()
        else:
            from support.model import put
            from support.plan_coverage import pair
            from support.plan_sources import block
            plan, entry = pair(79, [], [])
            put(root, artifact_path('implementation_plan', plan['id'], 'SR'),
                block('# [P79] Plan', plan) + block('## [ ] [E79] Work', entry))
        expected.update(files(root))

    monkeypatch.setattr(check, '_isolated', race)
    outcome = check.check_proposal_project(root, identifier)
    result = outcome.as_dict()['result']
    assert outcome.exit_code == 6, outcome.as_dict()
    assert not result['passed'] and not result['full_semantic_validation']
    assert result['audit']['outcome'] == 'failed' and result['audit']['diagnostics']
    assert result['workspace']['cleanup'] == 'removed'
    assert not result['approval_granted'] and not result['write_authorized']
    assert expected and files(root) == expected


@pytest.mark.parametrize('side', ['basis', 'target'])
def test_private_plan_carrier_tampering_cannot_pass_the_bound_check(tmp_path, monkeypatch, side):
    root = tmp_path / 'project'
    identifier, path = proposed(root)
    before = files(root)
    materialize = check.CheckWorkspace.materialize
    touched = []

    def corrupt(workspace, name, contents):
        isolated = materialize(workspace, name, contents)
        if name == side:
            carrier = isolated / path
            carrier.write_bytes(carrier.read_bytes() + b'\nChanged isolated carrier.\n')
            touched.append(name)
        return isolated

    monkeypatch.setattr(check.CheckWorkspace, 'materialize', corrupt)
    outcome = check.check_proposal_project(root, identifier)
    result = outcome.as_dict()['result']
    assert touched == [side]
    assert outcome.exit_code == 6, outcome.as_dict()
    assert not result['passed'] and not result['full_semantic_validation']
    assert result['audit']['outcome'] == 'failed' and result['audit']['diagnostics']
    assert result['workspace']['cleanup'] == 'removed'
    assert not result['approval_granted'] and not result['write_authorized']
    assert files(root) == before
