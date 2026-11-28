"""Public Proposal Apply: exact inner plan through the shared native writer."""
from ..qualification.owned import owned_checks
from ..authoring._inspection_snapshot import InspectionSnapshot
from ..changes import (PublicationAuthority, TargetPolicy, prepare_change_target,
    prepare_authoring_request, project_lock)
from ..changes._journal_codec import _transaction
from ..changes.target_model import _default_scope
from ..model.audit_values import UtcTimestamp
from ..qualification.services import native_services
from ..storage.project import ProjectSource
from ._apply_control import (COMMAND, GATE, assessment, operation,
                            prepare_apply_candidates)
from ._apply_checks import gates as apply_gates
from ._check_report import _initial, _now
from ._review_transaction import _publish
from ._validation_input import ProposalInput
from .project_validation import _preflight
from .values import ProposalOriginal, require
from ._apply_result import _result
from ._apply_transaction import _replay, _verify_completion

POLICY = TargetPolicy(COMMAND, '1', (GATE,))


def _failure_reason(error):
    from collections.abc import Mapping
    from ..cli.results import OperationFailure
    reason = getattr(error, 'reason', None)
    if reason is None and isinstance(error, OperationFailure):
        reason = error.details.get('reason')
        preflight = error.details.get('preflight')
        if reason is None and isinstance(preflight, Mapping):
            reason = preflight.get('reason')
    return reason if type(reason) is str and reason else 'proposal_apply_failed'


@owned_checks
def apply_project(root, operand, *, expected_revision, actor, planned_at, change_plan_id,
                  transaction_id, authority=None, request_id=None, dry_run=False, cwd=None, services=None, checked_work=None, force=False, force_reason=None):
    from ..force import ForceRequest
    if ForceRequest(force, force_reason).requested:
        from .force import author
        return author(root, operand, command='proposal.apply', expected_revision=expected_revision,
            actor=actor, request_id=request_id, dry_run=dry_run, authority=authority, services=services,
            force=True, force_reason=force_reason, cwd=cwd, execution_binding=dict(planned_at=planned_at,
                change_plan_id=change_plan_id, transaction_id=transaction_id), checked_work=checked_work)
    audit = _initial()['audit']
    try:
        return _apply(root, operand, expected_revision=expected_revision, actor=actor,
            planned_at=planned_at, change_plan_id=change_plan_id, transaction_id=transaction_id,
            authority=authority, request_id=request_id, dry_run=dry_run, cwd=cwd,
            services=services, audit=audit, checked_work=checked_work)
    except Exception as error:
        audit.update(ended_at=_now(), outcome='failed',
            diagnostics=[{'reason': _failure_reason(error)}])
        error.proposal_audit = audit
        raise


def _apply(root, operand, *, expected_revision, actor, planned_at, change_plan_id,
           transaction_id, authority, request_id, dry_run, cwd, services, audit, checked_work):
    require(type(expected_revision) is int and expected_revision > 0,
            'proposal_expected_revision_required', exit_code=2)
    require(type(dry_run) is bool, 'proposal_dry_run_boolean_required', exit_code=2)
    require(dry_run or type(authority) is PublicationAuthority,
            'proposal_host_publication_authority_required', exit_code=7)
    UtcTimestamp(planned_at); _transaction(transaction_id)
    require(type(change_plan_id) is str and bool(change_plan_id.strip()),
            'proposal_change_plan_identity_required', exit_code=2)
    services = native_services(services)
    request = prepare_authoring_request(command_id='proposal apply', actor=actor,
        operations=[], request_id=request_id, dry_run=dry_run)
    actor, request_id = request.data['actor'], request.data['request_id']
    source = ProjectSource(root); _preflight(source)
    supplied = ProposalInput(source, operand, cwd)
    initial = supplied.original()
    audit.update(proposal_id=initial.data['id'], base=initial.data['base'])
    require(supplied.path == source.boundary.root / initial.path,
            'proposal_apply_requires_managed_original', exit_code=7)
    if not dry_run:
        replay = _replay(source, initial.data['id'], expected_revision, actor, request_id, audit)
        if replay is not None:
            return replay
    require(initial.data['revision'] == expected_revision, 'proposal_revision_conflict', exit_code=6)

    def prepare():
        original = supplied.original()
        require(original.data['revision'] == expected_revision, 'proposal_revision_conflict', exit_code=6)
        snapshot = InspectionSnapshot(root, None, include_archive_objects=True, include_plan_sources=True)
        require(snapshot.raw.get(original.path) == original.source_bytes, 'proposal_input_changed', exit_code=6)
        if checked_work is not None:
            from ._work_handoff import check_work_handoff
            check_work_handoff(checked_work, snapshot, original, services)
        evidence = assessment(snapshot, original, services)
        operations = [*original.data['change_plan']['operations'], operation(original, evidence)]
        preconditions = original.data['change_plan']['preconditions']
        folded = prepare_apply_candidates(snapshot.model, operations, metadata_policy_version='change-metadata-v1',
            actor=actor, planned_at=planned_at, preconditions=preconditions)
        target = folded.target_model
        after = ProposalOriginal(target.source_files[original.path], path=original.path)
        gates = apply_gates(snapshot, original, target, after, operations[-1], services)
        checked = prepare_change_target(snapshot.model, operations, change_plan_id=change_plan_id,
            request_id=request_id, actor=actor, planned_at=planned_at, scope_descriptor=_default_scope(),
            metadata_policy_version='change-metadata-v1', policy=POLICY, gates=gates, preconditions=preconditions)
        checked.require_valid()
        supplied.verify_current(); snapshot.verify_current()
        return snapshot, original, operations, checked, gates, target, after

    if dry_run:
        snapshot, original, operations, checked, gates, target, after = prepare()
        _preflight(source); snapshot.verify_current()
        return _result(operations, None, audit, dry_run=True,
            impact={key:checked.data[key] for key in ('plan_impacts','plan_impact')})
    initial_snapshot = InspectionSnapshot(root, None, include_archive_objects=True, include_plan_sources=True)
    if checked_work is not None:
        from ._work_handoff import check_work_handoff
        check_work_handoff(checked_work, initial_snapshot, initial, services)
    assessment(initial_snapshot, initial, services)
    supplied.verify_current(); initial_snapshot.verify_current()
    with project_lock(source.boundary.root, kind='writer', command='change apply',
            project_id=source.configuration.project_id, request_id=request_id,
            transaction_id=transaction_id) as held:
        replay = _replay(source, initial.data['id'], expected_revision, actor, request_id, audit)
        if replay is not None:
            return replay
        snapshot, original, operations, checked, gates, target, after = prepare()
        completion = _publish(snapshot, checked, gates, policy=POLICY, held=held,
                              transaction_id=transaction_id, authority=authority)
        _verify_completion(transaction_id, checked.plan, snapshot.model, target, original, after)
        return _result(operations, completion, audit)


def apply_command(invocation):
    from uuid import uuid4
    from ..bundles.errors import BundleError
    from ..model.errors import ModelError
    from ..security import SafetyViolation
    from ..srx.errors import SrxError
    from ..cli.results import CommandResult, FailureKind, OperationFailure
    audit = _initial()['audit']
    try:
        options = invocation.options
        if options.get('--force', False):
            from ..cli.force_domain_result import proposal_command
            return proposal_command(invocation)
        revision = options['--expected-revision']
        require(revision.isascii() and revision.isdecimal() and int(revision) > 0,
                'proposal_expected_revision_required', exit_code=2)
        result = apply_project(invocation.resolved.project_root, invocation.arguments['proposal'],
            expected_revision=int(revision), actor={'actor_type': options['--actor-type'],
                'actor_id': options['--actor-id']}, planned_at=_now(), change_plan_id='apply-' + uuid4().hex,
            transaction_id='apply-' + uuid4().hex, authority=invocation.publication_authority,
            request_id=options.get('--request-id'), dry_run=options.get('--dry-run', False),
            cwd=invocation.resolved.working_directory, services=invocation.restore_services,
            checked_work=options.get('--checked-work'))
        return CommandResult(COMMAND, result=result)
    except (ModelError, BundleError, SrxError, SafetyViolation, OSError, OperationFailure) as error:
        code = (int(error.kind) if isinstance(error, OperationFailure) else 7 if isinstance(error, SafetyViolation)
                else 5 if isinstance(error, OSError) else getattr(error, 'exit_code', 3))
        reason = _failure_reason(error)
        audit.update(ended_at=_now(), outcome='failed', diagnostics=[{'reason': reason}])
        facts = {**(dict(error.details) if isinstance(error, OperationFailure) else {}),
                 'reason': reason, 'audit': getattr(error, 'proposal_audit', audit)}
        if hasattr(error, 'write_state'):
            facts['write_state'] = error.write_state
        raise OperationFailure(FailureKind(code), reason, details=facts) from error
