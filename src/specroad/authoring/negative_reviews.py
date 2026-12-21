"""Human review outcomes and coupled withdrawals through native publication.

The host supplies complete project inputs, authentic history and authority.
Computed Requirement withdrawals and subsequent confirmations preserve all
unrelated write gates. The first-confirmation API retains its earlier scope.
"""
from ..changes import (AuthoringError, ChangeOperation, TargetModel, TargetPolicy,
                       PublicationAuthority, prepare_authoring_request,
                       prepare_publication_check, project_lock)
from ..changes._common import _text, _reference
from ..changes._fold_inputs import _inventory, _relation_inventory, _check_expected
from .plans import prepare_authoring_target as prepare_change_target
from ..changes._journal_codec import _transaction
from ..changes._publication_observation import _root
from ..changes._schema_fields import expected
from ..changes.reviews import review_context, review_time
from ..changes.negative_reviews import (prepare_negative_review_record,
    required_review_withdrawals, prepare_review_outcome_gates)
from ..model._schema import validate_builtin
from ..model.audit_values import UtcTimestamp
from ..model.errors import ModelError
from ..model.identities import IdentityInventory, allocate_artifact_identity
from ..model.relation_values import RelationIdentity
from ..storage.project import ProjectSource
from ._review_operations import confirmed_data, operation_data
from ._review_receipts import coupled_result, replay_single

_UNSPECIFIED = object()
_POLICY = TargetPolicy('relation.review', 'review-outcome-v1', ('extension:review-withdrawal',))
_SCOPE = {'scope_version': 'scope-v1', 'scope_kind': 'project', 'selector': {},
    'configuration_id': None, 'closure_profile': 'core-closure-v1', 'boundary_policy': 'closed'}


def _intent(source_id, relation_id, decision, reason, comment, guards):
    _reference(source_id, '/source')
    RelationIdentity(relation_id, 'random128-v1')
    validate_builtin(guards, expected({}, []))
    if type(decision) is not str or decision not in ('confirmed', 'rejected'):
        raise AuthoringError('review_decision_invalid', exit_code=3)
    _text(reason, '/reason')
    value = {'source': source_id, 'relation_id': relation_id, 'decision': decision,
             'reason': reason, **guards}
    if comment is not None:
        _text(comment, '/comment')
        value['comment'] = comment
    return value


def _preflight_context(model, intent):
    """Reject an inconsistent supplied graph/guard before locking or allocation.

    The immutable observation is still checked against the bound model by the
    target planner and against actual files at every publication boundary.
    This early check is neither a live snapshot nor a write capability.
    """
    state, _, _ = _inventory(model.artifacts, [*model.reserved_artifact_ids,
        *model.reservations['previously_approved_ids']])
    _relation_inventory(state, model.reserved_relation_ids)
    context = review_context(list(state.values()), intent['source'], intent['relation_id'])
    _check_expected(state[intent['source']], intent)
    return context


def record_coupled_relation_review(model, source_id, relation_id, *, reason, decision,
        inventory, actor, planned_at, change_plan_id, transaction_id, authority,
        expected_revision=_UNSPECIFIED, expected_sha256=_UNSPECIFIED, comment=None,
        request_id=None, gates=(), strict=False, package_files=()):
    """Publish a review and every required supported withdrawal atomically.

    Explicit source guards, composed profile and exact saved-plan recomputation
    are mandatory. Publication is never retried; native recovery evidence stays.
    The result reports this recorded outcome, not complete CLI validation.
    """
    if (type(model) is not TargetModel or type(inventory) is not IdentityInventory
            or type(authority) is not PublicationAuthority):
        raise AuthoringError('typed_review_inputs_required')
    if type(gates) not in (list, tuple) or type(strict) is not bool:
        raise AuthoringError('explicit_review_options_required')
    gates = tuple(gates)
    _text(change_plan_id, '/change_plan_id')
    _transaction(transaction_id)
    request = prepare_authoring_request(command_id='relation review', actor=actor,
        operations=[], request_id=request_id)
    actor, request_id = request.data['actor'], request.data['request_id']
    try:
        guards = {}
        if expected_revision is not _UNSPECIFIED: guards['expected_revision'] = expected_revision
        if expected_sha256 is not _UNSPECIFIED: guards['expected_sha256'] = expected_sha256
        intent = _intent(source_id, relation_id, decision, reason, comment, guards)
        UtcTimestamp(planned_at)
        inventory = IdentityInventory(inventory.id_prefix, inventory.current_ids,
            inventory.archived_ids, inventory.reserved_ids)
    except ModelError as error:
        raise AuthoringError(error.reason, pointer=error.pointer, exit_code=3) from error
    from ..changes.normal_access import require_normal_access
    require_normal_access(model.binding.source_root, expected_project_id=model.binding.project_id)
    source = ProjectSource(model.binding.source_root, expected_project_id=model.binding.project_id)
    if source.boundary._root_identity != model.binding.root_identity:
        raise AuthoringError('review_project_changed', exit_code=6)
    replay = replay_single(source, intent, actor, request_id, coupled=True)
    if replay is not None:
        return replay
    model = model.snapshot()
    if (inventory.id_prefix != model.configuration.id_prefix
            or inventory.current_ids != {a['id'] for a in model.artifacts}
            or not set(model.reserved_artifact_ids) <= inventory.reserved_ids | inventory.archived_ids
            or not set(model.reservations['previously_approved_ids']) <=
                inventory.current_ids | inventory.archived_ids | inventory.reserved_ids):
        raise AuthoringError('review_identity_inventory_mismatch', exit_code=6)
    context = _preflight_context(model, intent)
    withdrawals = (required_review_withdrawals(model.artifacts, source_id, relation_id, profile=model.profile)
                   if decision == 'rejected' else [])
    planned_at = review_time(model.artifacts, context, planned_at)
    with project_lock(source.boundary.root, kind='writer', command='change apply',
            project_id=model.configuration.project_id, request_id=request_id,
            transaction_id=transaction_id) as held:
        replay = replay_single(source, intent, actor, request_id, coupled=True)
        if replay is not None:
            return replay
        current = _root(model)
        held.require_publication(current, command='change apply', request_id=request_id,
                                 transaction_id=transaction_id)
        try:
            identity = allocate_artifact_identity('relation_review', inventory).identity
        except ModelError as error:
            raise AuthoringError(error.reason, pointer=error.pointer, exit_code=5) from error
        if decision == 'rejected':
            record = prepare_negative_review_record(context, identity, actor=actor,
                planned_at=planned_at, reason=reason, comment=comment)
            fields = operation_data(intent, record, withdrawals)
        else:
            fields = confirmed_data(intent, context, identity, actor=actor, planned_at=planned_at)
        operation = ChangeOperation(fields)
        gates += prepare_review_outcome_gates(model, operation, actor=actor, planned_at=planned_at)
        checked = prepare_change_target(model, [operation.data], change_plan_id=change_plan_id,
            request_id=request_id, actor=actor, planned_at=planned_at, scope_descriptor=_SCOPE,
            metadata_policy_version='change-metadata-v1', policy=_POLICY, gates=gates, strict=strict)
        checked.require_valid()
        preflight = prepare_publication_check(checked.plan, model, policy=_POLICY,
            gates=gates, strict=strict, package_files=package_files)
        from ..changes.guarded_write import publish_guarded_change
        completion = publish_guarded_change(preflight, held_lock=held,
                                            authority=authority, gates=gates)
        return coupled_result(operation, completion, plan_sha256=checked.plan.sha256,
                              target_root=checked.data['binding']['target_model_root'])


def record_negative_relation_review(model, source_id, relation_id, *, decision='rejected', **options):
    """The original API remains explicitly restricted to a negative decision."""
    if type(decision) is not str or decision != 'rejected':
        raise AuthoringError('negative_review_decision_required', exit_code=3)
    return record_coupled_relation_review(model, source_id, relation_id, decision=decision, **options)
