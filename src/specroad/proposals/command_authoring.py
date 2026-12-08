"""Raw Proposal authoring through existing reducers, receipts and guarded writes."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from ..changes import ChangePlan, TargetPolicy, PublicationAuthority, prepare_authoring_request
from ..changes.target import prepare_change_target
from ..changes.target_model import _default_scope
from ..changes.core import prepare_change_plan
from ..changes._target_materialization import materialize_target
from ..model.canonical import canonical_json_bytes as jcs
from ..model.audit import actor as typed_actor
from ..model.audit_values import Revision, UtcTimestamp
from ..model.identities import allocate_artifact_identity
from ..storage.project import ProjectSource
from ..qualification.services import native_services
from ..authoring.project_sources import AuthoringSources
from .authoring import Proposal, prepare_proposal
from .basis import build_proposal_basis
from .values import require
from .review_policy import pending_review

from ..model.authoring_command_ids import PROPOSAL_COMMANDS as COMMANDS


def _inner(model, operations, template):
    # All old operations retain their original metadata domain. Reordering does
    # not invent new creation actors/times, result bytes or a target root.
    checked = prepare_change_target(model, operations,
        **{key: template[key] for key in ('change_plan_id', 'request_id', 'actor',
            'planned_at', 'metadata_policy_version', 'preconditions')},
        scope_descriptor=_default_scope(), policy=TargetPolicy('proposal.inner', '1', ()))
    from ..changes._saved_plan_fold import fold_saved_plan
    folded, _, _ = fold_saved_plan(checked.plan, model,
        observed_base_root=checked.plan.data['base']['model_root_sha256'],
        observed_scope=_default_scope())
    target = (folded.target_model if hasattr(folded, 'target_model') else
              materialize_target(model, checked.publication_documents))
    value = checked.plan.data
    value.pop('change_plan_sha256')
    value['base'] = build_proposal_basis(model).data
    value['expected_result'] = dict(model_root_sha256=build_proposal_basis(target).data['model_root_sha256'])
    return prepare_change_plan(value)


def _provenance(intent, actor):
    supplied = intent.get('model_provenance')
    if supplied is not None or actor['actor_type'] != 'ai':
        return supplied
    from ..model.proposal_fields import MODEL_FIELDS
    return {**{key: 'unknown' for key in MODEL_FIELDS},
        'unknown_reasons': {key: 'Not supplied by the invoking host.' for key in MODEL_FIELDS}}


def _created(sources, intent, actor, time, plan_id, request_id):
    basis = build_proposal_basis(sources.model,
        scope_descriptor=intent.get('base_scope'))
    template = dict(change_plan_id=plan_id, request_id=request_id, actor=actor,
        planned_at=time, metadata_policy_version='change-metadata-v1', preconditions=[])
    inner = _inner(sources.model, [], template)
    require(inner.data['base'] == basis.data, 'proposal_original_basis_mismatch', exit_code=6)
    return prepare_proposal(identity=allocate_artifact_identity('proposal', sources.identities).identity,
        title=intent['title'], rationale=intent['rationale'], change_plan=inner, changes=[],
        model_provenance=_provenance(intent, actor))


def _located(source, intent):
    from ._validation_input import ProposalInput
    supplied = ProposalInput(source, intent['operand'], intent.get('working_directory'))
    original = supplied.original()
    require(supplied.path == source.boundary.root / original.path,
        'proposal_authoring_requires_managed_original', exit_code=7)
    return supplied, Proposal(original.source_bytes, path=original.path)


def _ordered(model, proposal, intent):
    from .change_order import ProposalChanges
    from .batch import batch_inputs, bind_batch_plan, unpack
    action = intent['command_id'].split('.')[-1]
    ordered = ProposalChanges(proposal)
    operations = ordered.change_plan.data['operations']
    fields = {}
    if 'change_id' in intent:
        fields['change_id'] = intent['change_id']
        index = ordered._index(intent['change_id'])
    if 'position' in intent:
        fields['position'] = intent['position']
    if action == 'add-batch':
        appended, explanations = batch_inputs(intent['operations'])
        plan = bind_batch_plan(_inner, model, ordered.change_plan.data, operations, appended)
        return action, plan, {'explanations': explanations}
    if action in ('add', 'update'):
        operation, fields['explanation'] = unpack(intent['operation'])
        if action == 'add':
            index = ordered._position(intent.get('position', len(operations)), len(operations))
            operations.insert(index, operation)
        else:
            operations[index] = operation
    elif action == 'remove':
        operations.pop(index)
    else:
        position = ordered._position(intent['position'], len(operations) - 1)
        operations.insert(position, operations.pop(index))
    template = ordered.change_plan.data
    inner = (ordered.change_plan if operations == template['operations'] else
             _inner(model, operations, template))
    return action, inner, fields


def _edited(model, proposal, intent, actor, time, request_id, dry_run):
    from .editing import prepare_proposal_change_for_model
    require(proposal.data['revision'] == intent['expected_revision'], 'proposal_revision_conflict', exit_code=6)
    action, inner, fields = _ordered(model, proposal, intent)
    return prepare_proposal_change_for_model(model, proposal, action=action, change_plan=inner,
        expected_revision=Revision(intent['expected_revision']), actor=typed_actor(actor),
        planned_at=UtcTimestamp(time), request_id=request_id, dry_run=dry_run, **fields)


def _matches_record(source, intent, record):
    from ..model.identity_values import artifact_identity
    identity = artifact_identity(record)
    operand = intent['operand']
    if operand == identity.id:
        return True
    path = Path(operand)
    if not path.is_absolute():
        path = Path(intent['working_directory']) / path
    return path == source.boundary.root / identity.path


def _replay(source, intent, actor, request_id):
    if request_id is None:
        return None
    from ..changes.receipt_read import _read_confirmed_request, _CompletionProof
    from ..changes._lock_files import LockFiles
    from ..authoring.execution import _replay as native_replay
    receipt = _read_confirmed_request(source, request_id)
    if receipt is None:
        return None
    command = intent['command_id']
    with LockFiles(source.boundary.root) as files:
        proof = _CompletionProof(files, source, receipt.data['transaction_id'])
        binding = proof.journal.data['authoring_binding']
        ops = binding['operations']
        require(binding['command_id'] == command.replace('.', ' ') and binding['actor'] == actor
            and len(ops) == 1, 'proposal_request_conflict', exit_code=6)
        op = ops[0]
        record = op['record']
        if command == 'proposal.create':
            from .scope import require_proposal_scope
            if intent.get('base_scope') is not None:
                require_proposal_scope(intent['base_scope'])
            require(op['op'] == 'proposal_create' and record['title'] == intent['title']
                and record['rationale'] == intent['rationale'], 'proposal_request_conflict', exit_code=6)
            expected = _provenance(intent, actor)
            from ..model.proposal_fields import MODEL_FIELDS
            require({key: record[key] for key in (*MODEL_FIELDS, 'unknown_reasons') if key in record}
                == ({} if expected is None else expected), 'proposal_request_conflict', exit_code=6)
        else:
            require(op['op'] == 'proposal_change' and op['action'] == command.split('.')[-1]
                and op['expected_revision'] == intent['expected_revision']
                and _matches_record(source, intent, record), 'proposal_request_conflict', exit_code=6)
            action = op['action']
            changed = op['changed_change_ids']
            if action == 'add-batch':
                from .batch import matches_batch
                require(matches_batch(record, changed, intent['operations']), 'proposal_request_conflict', exit_code=6)
            else:
                key = changed[0] if action == 'add' else intent['change_id']
                require(action == 'add' or not changed or changed == [key], 'proposal_request_conflict', exit_code=6)
                rows = record['changes']
                if action != 'remove':
                    indexes = [i for i, row in enumerate(rows) if row['change_id'] == key]
                    require(len(indexes) == 1, 'proposal_request_conflict', exit_code=6)
                    index = indexes[0]
                    if action in ('add', 'move'):
                        require(index == intent.get('position', len(rows) - 1), 'proposal_request_conflict', exit_code=6)
                    if action in ('add', 'update'):
                        document = intent['operation']
                        require(type(document) is dict and set(document) == {'format_version', 'operation', 'explanation'}
                            and document['format_version'] == 'proposal-operation-v1'
                            and record['change_plan']['operations'][index] == document['operation']
                            and {k: v for k, v in rows[index].items() if k not in ('change_id', 'targets')}
                                == document['explanation'], 'proposal_request_conflict', exit_code=6)
                else:
                    require(changed == [key], 'proposal_request_conflict', exit_code=6)
        request = prepare_authoring_request(command_id=command.replace('.', ' '),
            actor=actor, request_id=request_id, operations=ops)
        proof.check()
    result = native_replay(source, request, command)
    return result_document(record, result, source.configuration, changed_change_ids=op.get('changed_change_ids', []))


def result_document(record, outcome, configuration, *, changed_change_ids=()):
    return dict(format_version='proposal-authoring-v1', proposal_id=record['id'],
        **{key: record[key] for key in ('revision', 'content_revision', 'content_sha256',
            'proposal_status', 'maturity')}, base_model_root_sha256=record['base']['model_root_sha256'],
        change_plan_sha256=record['change_plan']['change_plan_sha256'], changed_change_ids=list(changed_change_ids),
        review_validity=pending_review(configuration),
        proposal=record, outcome=outcome, approval_granted=False, write_authorized=False)


def author(root, intent, *, actor, request_id=None, dry_run=False, authority=None, services=None):
    command = intent['command_id']
    require(command in COMMANDS, 'proposal_authoring_command_required', exit_code=2)
    request = prepare_authoring_request(command_id=command.replace('.', ' '),
        actor=actor, request_id=request_id, operations=[], dry_run=dry_run).data
    actor, request_id = request['actor'], request['request_id']
    require(actor['actor_type'] in ('human', 'ai', 'ci'), 'proposal_actor_not_allowed', exit_code=7)
    require(dry_run or type(authority) is PublicationAuthority, 'proposal_host_authority_required', exit_code=7)
    source = ProjectSource(root)
    if not dry_run:
        result = _replay(source, intent, actor, request_id)
        if result is not None:
            return result
    services = native_services(services)
    time = datetime.now(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z')
    plan_id, transaction_id = 'proposal-' + uuid4().hex, 'proposal-' + uuid4().hex
    sources = AuthoringSources(root)
    if command != 'proposal.create':
        supplied, proposal = _located(sources.source, intent)
        edit = _edited(sources.model, proposal, intent, actor, time, request_id, dry_run)
        supplied.verify_current()
        sources.verify_current()
        from .change import publish_proposal_change
        outcome = publish_proposal_change(edit, sources.model, change_plan_id=plan_id,
            planned_at=time, transaction_id=transaction_id, authority=authority, services=services)
        return result_document(edit.proposal.data, outcome, sources.model.configuration, changed_change_ids=edit.changed_change_ids)
    proposal = _created(sources, intent, actor, time, plan_id, request_id)
    from ._draft_qualification import publication_gates
    from ._create_control import GATE
    gates = publication_gates(sources.model, proposal, services=services)
    policy = TargetPolicy(command, '1', (GATE,))
    checked = prepare_change_target(sources.model, [dict(op='proposal_create', record=proposal.data)],
        change_plan_id=plan_id, request_id=request_id, actor=actor, planned_at=time,
        scope_descriptor=_default_scope(), metadata_policy_version='change-metadata-v1',
        policy=policy, gates=gates)
    checked.require_valid()
    sources.verify_current()
    if dry_run:
        outcome = dict(dry_run=True, replayed=False, project_writes_performed=False,
            no_change=False, completion=None, plan_sha256=checked.plan.sha256)
    else:
        from ..authoring.execution import _apply_saved_plan
        outcome = _apply_saved_plan(checked.plan, sources.model, command_id=command,
            transaction_id=transaction_id, authority=authority, gates=gates, bound_policy=policy)
    return result_document(proposal.data, outcome, sources.model.configuration)


def force_target(sources, intent, actor, time, decisions, services):
    """Concrete raw intent, with native refusals recorded by the Force engine."""
    from ..authoring.force_compile import _guard, _observe
    require(sources.native is not None, 'proposal_native_description_unavailable')
    command = intent['command_id']
    if command == 'proposal.create':
        proposal = _created(sources.native, intent, actor, time,
            'proposal-' + uuid4().hex, None)
    else:
        supplied, before = _located(sources.native.source, intent)
        _guard(decisions, before.data, dict(op='proposal_change',
            expected_revision=intent['expected_revision']), command)
        adjusted = {**intent, 'expected_revision': before.data['revision']}
        edit = _observe(decisions, lambda: _edited(sources.model, before, adjusted,
            actor, time, None, True), intent)
        # A non-reducible sequence has no uniquely described native target.
        # Do not replace it with a guessed change order, basis or result hash.
        if edit is None:
            from .change_order import ProposalChanges
            from .content import content_sha256
            from ..changes.metadata_update import updated_audit_fields
            action, inner, fields = _ordered(sources.model, before, adjusted)
            sequence = ProposalChanges(before)
            if action == 'add':
                sequence = sequence.add(inner, **fields)
            elif action == 'add-batch':
                sequence = sequence.add_batch(inner, **fields)
            elif action == 'update':
                sequence = sequence.update(change_plan=inner, **fields)
            elif action == 'remove':
                sequence = sequence.remove(change_plan=inner, **fields)
            else:
                sequence = sequence.move(change_plan=inner, **fields)
            value = {**before.data, 'changes': sequence.changes, 'change_plan': inner.data}
            digest = content_sha256(value)
            if digest != before.data['content_sha256']:
                value.update(maturity='draft', proposal_status='draft', content_sha256=digest,
                    content_revision=before.data['content_revision'] + 1,
                    **updated_audit_fields(before.data, actor=actor, planned_at=time))
            proposal = Proposal(jcs(value), path=before.original.path)
        else:
            proposal = edit.proposal
        supplied.verify_current()
    return {**sources.before, proposal.original.path: proposal.source_bytes}
