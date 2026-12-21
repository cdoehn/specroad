"""Small native projects and independently checked human decisions."""
import pytest

from specroad.authoring.project_sources import AuthoringSources
from specroad.authoring.relation_status import relation_status_report
from specroad.changes import AuthoringError, TargetError
from specroad.changes._review_confirmation import authenticate, claim_for
from specroad.changes.reviews import prepare_review_record, review_context
from specroad.cli.application import execute, execute_request
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.cli.result_schemas import validate_result_document
from specroad.model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from specroad.model.identity_values import artifact_identity
from specroad.qualification.services import QualificationServices
from specroad.validation import ReviewVerification, ReviewVerifier
from support.model import put
from support.native_plan_authoring import ACTOR, ALLOW, files, setup, values
from support.read_only import no_write_attempts
from support.records import record_value
from test_document_structure import contains, section


def example(root):
    sections = [section(str(i), title=f'Chapter {i}') for i in (1, 2)]
    links = [contains(value['id'], str(i), i) for i, value in enumerate(sections, 1)]
    document = record_value('document', relations=links)
    setup(root, with_plan=False, bundled=False, artifacts=[document, *sections])
    return [edge['relation_id'] for edge in links]


def decisions(ids, view):
    return dict(format_version='relation-review-set-v1', displayed_ids=ids,
                selection_sha256=view['selection_sha256'],
                confirmations=[dict(relation_id=key, decision='confirmed',
                                    reason=f'Chapter {i} belongs in this document.')
                               for i, key in enumerate(ids, 1)])


def host(check):
    native = QualificationServices(relation_reviewer=ReviewVerifier('synthetic-reviewer', '1', check))
    return InvocationContextBuilder(publication_authority=ALLOW, restore_services=native)


def write(root, data, builder):
    put(root, 'review.json', jcs(data))
    return execute(['relation', 'review', '--input', 'review.json', '--request-id', 'read-17',
                    '--actor-type', 'human', '--actor-id', ACTOR['actor_id'], '--format', 'json'],
                   cwd=root, context_builder=builder).result


def test_preview_matches_native_model_and_preserves_every_original(tmp_path):
    ids = example(tmp_path)
    before = files(tmp_path)
    with no_write_attempts():
        model = AuthoringSources(tmp_path).model
        report = relation_status_report(model, review_ids=ids)
        cli = execute(['relation', 'status', '--review-set', ids[1], '--review-set', ids[0],
                       '--format', 'json'], cwd=tmp_path).result
        structured = execute_request(dict(command_id='relation.status',
            options={'--review-set': ids, '--format': 'json'}), cwd=tmp_path).result
    assert files(tmp_path) == before
    assert cli.exit_code == structured.exit_code == report['exit_code']
    actual = cli.as_dict()['result']
    assert actual == structured.as_dict()['result']
    validate_result_document('acceptance-read-v1', actual)
    assert actual['observation'] == report
    view = report.pop('review_set')
    assert report == relation_status_report(model)
    scope = view['selection']
    assert view['selection_sha256'] == digest(scope) and not view['approval_granted']
    assert scope['rules']['profile'] == model.profile.binding()
    assert [row['relation_id'] for row in scope['relations']] == ids
    for row in scope['relations']:
        assert row['history'] == [] and row['status']['status'] == 'unreviewed'
        assert row['relation']['type'] == 'contains'
        for side in ('source', 'target'):
            endpoint = row[side]
            value = scope['artifacts'][endpoint['artifact_id']]
            assert value in model.artifacts and digest(value) == endpoint['artifact_sha256']


def test_confirm_two_edges_in_one_transaction_and_recover_original_receipt(tmp_path):
    ids = example(tmp_path)
    original = values(tmp_path)
    model = AuthoringSources(tmp_path).model
    view = relation_status_report(model, review_ids=ids)['review_set']
    data = decisions(ids, view)
    approved = dict(data, reviewer=ACTOR, request_id='read-17')
    calls = []

    def check(selection, claim):
        calls.append((selection, claim))
        return ReviewVerification(view['selection_sha256'], digest(approved),
                                  claim == approved and selection == view['selection'], True)

    builder = host(check)
    result = write(tmp_path, data, builder)
    assert result.exit_code == 0, result
    outcome = result.as_dict()['result']['outcome']
    assert outcome['completion']['commit_completed'] and not outcome['approval_granted']
    assert len(calls) >= 2 and all(pair == (view['selection'], approved) for pair in calls)
    operations = outcome['audit']['operations']
    assert len(operations) == 2 and 'review_set' not in operations[1]
    assert operations[0]['review_set']['review_sha256'] == digest(approved)
    # Rebuild each decision with the individual API on the original endpoints.
    # Only the shared marker sits outside the single-operation contract.
    for op, row, answer in zip(operations, view['selection']['relations'], data['confirmations'], strict=True):
        source_id = row['source']['artifact_id']
        context = review_context(model.artifacts, source_id, answer['relation_id'])
        identity = artifact_identity(op['record'])
        single = prepare_review_record(context, identity, actor=ACTOR,
            planned_at=outcome['audit']['planned_at'], decision=answer['decision'], reason=answer['reason'])
        expected = dict(op='relation_review_record', record=single, approval_withdrawals=[],
                        source=source_id, target=row['target']['artifact_id'],
                        expected_sha256=digest(original[source_id]))
        assert jcs({k: v for k, v in op.items() if k != 'review_set'}) == jcs(expected)
        assert (tmp_path / identity.path).read_bytes() == jcs(single)
    current = values(tmp_path)
    assert {key: current[key] for key in original} == original
    assert set(current) - set(original) == {op['record']['id'] for op in operations}
    observed = relation_status_report(AuthoringSources(tmp_path).model, review_ids=ids)['review_set']
    assert observed['selection_sha256'] != view['selection_sha256']
    for op, row, answer in zip(operations, observed['selection']['relations'], data['confirmations'], strict=True):
        record = current[op['record']['id']]
        assert record == op['record'] and row['history'] == [record]
        assert row['status']['status'] == 'current' and row['status']['selected_review_id'] == record['id']
        assert record['reviewer'] == ACTOR and record['reviewed_at'] == outcome['audit']['planned_at']
        assert {k: record[k] for k in answer} == answer
        assert record['relation_content_sha256'] == row['relation_sha256']
        for side in ('source', 'target'):
            assert record[side + '_context_sha256'] == row[side]['context_sha256']
    before = files(tmp_path)
    retry = write(tmp_path, data, builder)
    assert retry.exit_code == 0 and retry.result['outcome']['replayed']
    assert retry.as_dict()['result']['outcome']['audit']['operations'] == operations
    assert files(tmp_path) == before


def test_publication_authority_alone_cannot_confirm_a_set(tmp_path):
    ids = example(tmp_path)
    view = relation_status_report(AuthoringSources(tmp_path).model, review_ids=ids)['review_set']
    data = decisions(ids, view)
    put(tmp_path, 'review.json', jcs(data))
    before = files(tmp_path)
    result = write(tmp_path, data, InvocationContextBuilder(publication_authority=ALLOW))
    assert result.exit_code == 7 and files(tmp_path) == before


def test_verification_must_bind_the_observation_reviewer_and_request():
    view = {'project_id': 'synthetic'}
    data = decisions(['edge'], {'selection_sha256': digest(view)})
    intent = dict(data, command_id='relation.review')
    claim = claim_for(intent, ACTOR, 'request-a')
    proof = ReviewVerification(digest(view), digest(claim), True, True)
    verifier = ReviewVerifier('synthetic', '1', lambda selection, decision: proof)
    for altered in (dict(claim, request_id='request-b'), dict(claim, reviewer=dict(ACTOR, actor_id='other'))):
        with pytest.raises(AuthoringError, match='review_set_authentication_failed'):
            authenticate(verifier, view, altered)
    with pytest.raises(AuthoringError, match='review_set_authentication_failed'):
        authenticate(verifier, dict(view, project_id='different'), claim)
    with pytest.raises(AuthoringError, match='human_review_required'):
        claim_for(intent, dict(ACTOR, actor_type='ai'), 'request-a')
    with pytest.raises(TargetError, match='review_relation_not_displayed'):
        claim_for(dict(intent, displayed_ids=['other']), ACTOR, 'request-a')
