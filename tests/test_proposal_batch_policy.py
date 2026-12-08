"""Small projects exercise one atomic edit and policy-bound decisions through the native writer."""
from copy import deepcopy
import json

import pytest

from specroad.changes import PublicationAuthority
from specroad.cli.commands import builtin_registry
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.errors import ModelError
from specroad.proposals.apply import apply_project
from specroad.proposals.review_decision import review_project
from support.acceptance_cli import example
from support.proposal_decisions import ReviewCase
from support.read_only import inventory, no_write_attempts
from test_legacy_cli_completion import call


def test_ordered_batch_commits_one_revision_and_replays_its_original_ids(tmp_path):
    from specroad.authoring._inspection_snapshot import InspectionSnapshot
    root = tmp_path / 'project'
    request = example(root, builtin_registry().resolve('proposal.change.add-batch'))
    doc = next(a for a in InspectionSnapshot(root, None).model.artifacts if a['artifact_type'] == 'document')
    source = root / 'operations.json'
    first, = json.loads(source.read_bytes())
    second = deepcopy(first)
    second['operation'].update(target=doc['id'], expected_revision=doc['revision'],
        patch=[{'op': 'replace', 'path': '/title', 'value': 'Updated document title'}])
    second['explanation']['rationale'] = 'Clarify the document title.'
    source.write_bytes(jcs([first, second]))
    request['options'].pop('--dry-run')
    request['options']['--request-id'] = 'batch-once'
    authority = PublicationAuthority('batch-test-host', '1', lambda request: True)
    applied = call(request, root, authority=authority)
    assert applied.exit_code == 0, applied.as_dict()
    data = applied.as_dict()['result']
    record = data['proposal']
    assert record['revision'] == record['content_revision'] == 2 and record['proposal_status'] == 'draft'
    assert record['change_plan']['operations'] == [first['operation'], second['operation']]
    ids = [row['change_id'] for row in record['changes']]
    assert ids == data['changed_change_ids'] and len(set(ids)) == 2
    assert data['outcome']['completion']['current_target_verified'] and not data['approval_granted']
    before = inventory(root)
    with no_write_attempts():
        replay = call(request, root, authority=authority)
    assert replay.exit_code == 0 and replay.result['outcome']['replayed']
    assert replay.as_dict()['result']['changed_change_ids'] == ids and inventory(root) == before
    for new_id, documents in [('batch-once', [second, first]), ('different-request', [first, second])]:
        request['options']['--request-id'] = new_id
        source.write_bytes(jcs(documents))
        before = inventory(root)
        with no_write_attempts():
            assert call(request, root, authority=authority).exit_code == 6
        assert inventory(root) == before


def test_invalid_batch_item_identifies_its_index_and_leaves_no_partial_write(tmp_path, monkeypatch):
    root = tmp_path / 'project'
    request = example(root, builtin_registry().resolve('proposal.change.add-batch'))
    source = root / 'operations.json'
    good, = json.loads(source.read_bytes())
    request['options'].pop('--dry-run')
    request['options']['--request-id'] = 'invalid-batch'
    authority = PublicationAuthority('batch-test-host', '1', lambda request: True)
    import io
    import sys
    stream = io.TextIOWrapper(io.BytesIO(jcs([good])))
    monkeypatch.setattr(sys, 'stdin', stream)
    stdin_request = deepcopy(request)
    stdin_request['options'].update({'--input': '-', '--dry-run': True})
    before = inventory(root)
    with no_write_attempts():
        preview = call(stdin_request, root)
    assert preview.exit_code == 0, preview.as_dict()
    assert len(preview.result['changed_change_ids']) == 1 and inventory(root) == before
    bad = dict(good, operation={'op': 'unknown'})
    for content, index in [(jcs([good, bad, good]), 1), (b'[]', None), (jcs(good), None)]:
        source.write_bytes(content)
        before = inventory(root)
        with no_write_attempts():
            outcome = call(request, root, authority=authority)
        assert outcome.exit_code in (2, 3) and inventory(root) == before
        if index is not None:
            assert outcome.details['operation_index'] == index and outcome.details['pointer'].startswith('/1/operation')


AUTHOR = {'actor_type': 'ai', 'actor_id': 'draft-agent'}


def ai_draft(model):
    from specroad.model.proposal_fields import MODEL_FIELDS
    from test_proposal_basis import planned_change
    supplied = planned_change(model, actor=AUTHOR, request_id='ai-draft')
    supplied['model_provenance'] = {**dict.fromkeys(MODEL_FIELDS, 'unknown'),
            'unknown_reasons': dict.fromkeys(MODEL_FIELDS, 'Synthetic offline host.')}
    return supplied


def ai_options(case, name):
    return {**case.options(), 'actor': dict(AUTHOR, actor_id=name), 'comment': 'Reviewed the proposed goal edit.',
            'request_id': 'decision-' + name + '-' + str(case.original.data['revision'])}


def test_default_ai_self_review_is_explicit_replayable_and_qualifies_for_apply(tmp_path):
    from specroad.authoring._initial_content import project_configuration
    from support.languages import small_restore_registry
    defaults = project_configuration('Example', 'sample-project', small_restore_registry(), ()).data['validation_policy']
    assert defaults['proposal_reviewers'] == 'human_or_ai' and defaults['minimum_human_proposal_approvals'] == 0
    case = ReviewCase(tmp_path / 'project', minimum=0, reviewers=defaults['proposal_reviewers'], plan_factory=ai_draft)
    target = case.original.data['id']
    options = ai_options(case, AUTHOR['actor_id'])
    with no_write_attempts():
        preview = review_project(case.root, target, **options, dry_run=True)
    assert preview['dry_run'] and not preview['approval_granted'] and not preview['project_writes_performed']
    assert case.original.data['proposal_status'] == 'in_review'
    from specroad.cli.application import execute_request
    from specroad.cli.invocation_context import InvocationContextBuilder
    public = execute_request(dict(command_id='proposal.review', arguments={'proposal': target},
        options={'--expected-revision': str(options['expected_revision']), '--decision': 'approved',
                 '--actor-type': 'ai', '--actor-id': AUTHOR['actor_id'], '--comment': options['comment'],
                 '--request-id': options['request_id']}), cwd=case.root, context_builder=InvocationContextBuilder(
                     restore_services=case.services, publication_authority=case.authority)).result
    assert public.exit_code == 0, public.as_dict()
    decision = public.result
    case.capture()
    assert decision['review_validity'] == dict(current_approval=True, effective_human_approvals=0,
        effective_ai_approvals=1, minimum_human_approvals=0)
    assert case.original.data['reviews'][-1]['reviewer'] == case.original.data['created_by'] == AUTHOR
    assert case.original.data['control_history'][-1]['reason'] == 'ai_review'
    with no_write_attempts():
        assert review_project(case.root, target, **options)['replayed']
    goal = case.original.data['change_plan']['result_artifacts'][0]['artifact']
    result = apply_project(case.root, target, expected_revision=case.original.data['revision'],
        actor=AUTHOR, planned_at=case.original.data['updated_at'], change_plan_id='approved-plan',
        transaction_id='approved-apply', authority=case.authority, request_id='apply-once', services=case.services)
    assert result['proposal_status'] == 'applied' and result['completion']['current_target_verified']
    from specroad.model.paths import artifact_path
    assert json.loads((case.root / artifact_path('goal', goal['id'], 'SR')).read_bytes()) == goal


def test_independent_ai_and_human_quorum_use_distinct_typed_identities(tmp_path):
    case = ReviewCase(tmp_path / 'project', minimum=1, reviewers='human_or_independent_ai', plan_factory=ai_draft)
    target = case.original.data['id']
    before = inventory(case.root)
    with no_write_attempts(), pytest.raises(ModelError) as denied:
        review_project(case.root, target, **ai_options(case, AUTHOR['actor_id']))
    assert denied.value.exit_code == 7 and inventory(case.root) == before
    result = review_project(case.root, target, **ai_options(case, 'reviewer'))
    case.capture()
    assert result['proposal_status'] == 'in_review'
    assert result['review_validity']['effective_ai_approvals'] == 1
    assert result['review_validity']['effective_human_approvals'] == 0
    decided = case.decide('reviewer')
    assert decided['proposal_status'] == 'approved'
    assert decided['review_validity']['effective_human_approvals'] == decided['review_validity']['effective_ai_approvals'] == 1


def test_human_only_with_zero_floor_still_requires_a_real_human(tmp_path):
    case = ReviewCase(tmp_path / 'project', minimum=0, reviewers='human_only', plan_factory=ai_draft)
    before = inventory(case.root)
    with no_write_attempts(), pytest.raises(ModelError) as denied:
        review_project(case.root, case.original.data['id'], **ai_options(case, 'another-agent'))
    assert denied.value.reason == 'human_review_required' and inventory(case.root) == before
    result = case.decide()
    assert result['review_validity']['minimum_human_approvals'] == 1
    assert result['review_validity']['current_approval']
