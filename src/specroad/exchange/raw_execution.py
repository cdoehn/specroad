"""Live inputs, whole-target qualification and the sole native import writer."""
from uuid import uuid4
from hashlib import sha256
from ..changes import ChangePlan, TargetPolicy, PublicationAuthority, prepare_authoring_request
from ..changes.request_ids import AuthoringError
from ..model.canonical import canonical_json_bytes as jcs
from ..storage.json_syntax import parse_json_object
from ..validation import ModelGate, ModelDocument
from .raw_import import prepare_raw_import, bound_plan_id, request_value

POLICY = TargetPolicy('import.apply', 'raw-import-publication-v1', ('extension:import-inputs',))


def prepared(sources, raw, input_format, request_bytes, *, guard, services=None,
             transaction_id=None, strict=False):
    from ..changes.target import assess_change_target
    from ..changes._target_materialization import materialize_target
    from ..authoring.native_qualification import publication_gates
    model = sources.model
    preliminary = prepare_raw_import(model, raw, input_format, request_bytes, policy=POLICY, strict=strict)
    plan = ChangePlan(jcs(preliminary.data['change_plan']))
    assessed = assess_change_target(plan, model, policy=POLICY, strict=strict)
    target = materialize_target(model, assessed.publication_documents)
    native = publication_gates(sources, target, services=services, transaction_id=transaction_id,
        request_id=plan.data['request_id'] if transaction_id is not None else None)
    def dependencies(context):
        return context.dependency_result({i: list(context.all_ids) for i in context.subjects})
    def check(context):
        guard()
        return context.result()
    gate = ModelGate('extension:import-inputs', 'raw-import-inputs-v1', dependencies, check,
        sha256(jcs(dict(source_sha256=sha256(raw).hexdigest(), request_sha256=sha256(request_bytes).hexdigest()))).hexdigest())
    gates = (*native, gate)
    report = prepare_raw_import(model, raw, input_format, request_bytes, policy=POLICY, gates=gates, strict=strict)
    sources.verify_current(); guard()
    return report, gates


def execute(root, raw, input_format, request_bytes, saved_bytes, *, expected_plan_sha256,
            actor, request_id, guard, dry_run=False, authority=None, services=None, strict=False,
            as_proposal=False, proposal_fields=None):
    from ..authoring.project_sources import AuthoringSources
    from ..authoring.execution import _apply_saved_plan, _replay
    from ..changes.execution_values import ChangeExecutionResult
    from ..changes.target import assess_change_target
    from ..storage.project import ProjectSource
    from ..qualification.project import validate_project
    if sha256(saved_bytes).hexdigest() != expected_plan_sha256:
        raise AuthoringError('raw_import_plan_bytes_changed', exit_code=6)
    saved = parse_json_object(saved_bytes)
    data = request_value(request_bytes)
    plan = ChangePlan(jcs(saved.get('change_plan')))
    if (actor != data['actor'] or request_id != data['request_id']
            or plan.data['actor'] != actor or plan.data['request_id'] != request_id
            or plan.data['change_plan_id'] != bound_plan_id(raw, input_format, request_bytes)):
        raise AuthoringError('raw_import_request_binding_changed', exit_code=6)
    request = prepare_authoring_request(command_id='import apply', actor=actor,
        request_id=request_id, operations=plan.data['operations'], dry_run=dry_run, as_proposal=as_proposal)
    if not as_proposal and proposal_fields is not None:
        raise AuthoringError('proposal_option_requires_redirect', exit_code=2)
    if not dry_run:
        if type(authority) is not PublicationAuthority:
            raise AuthoringError('authoring_host_authority_required', exit_code=7)
        guard()
        replay = (_proposal_replay(ProjectSource(root), plan, proposal_fields) if as_proposal else
            _replay(ProjectSource(root), request, 'import.apply'))
        if replay is not None:
            if not as_proposal and replay['plan_sha256'] != plan.sha256:
                raise AuthoringError('request_plan_conflict', exit_code=6)
            guard()
            return dict(format_version='raw-import-execution-v1', input_parsed=False,
                source_sha256=sha256(raw).hexdigest(), historical_completion=True,
                import_completed=not as_proposal, outcome=replay, approval_granted=False)
    sources = AuthoringSources(root)
    validate_project({**sources.snapshot.raw, **sources.receipts.payloads}, services=services)
    if not dry_run:
        host_authority = authority
        def authorize(request):
            allowed = host_authority.check(request)
            guard()
            return allowed
        authority = PublicationAuthority(host_authority.authority_id, host_authority.version, authorize)
    txid = 'import-' + str(uuid4())
    report, gates = prepared(sources, raw, input_format, request_bytes, guard=guard, services=services,
        transaction_id=None if dry_run else txid, strict=strict)
    if jcs(saved) != report.canonical_bytes:
        raise AuthoringError('raw_import_plan_observation_changed', exit_code=6)
    report.require_valid(); guard()
    if as_proposal:
        from ..authoring.native_proposal import proposal_metadata
        from ..authoring.proposals import prepare_authoring_proposal, publish_authoring_proposal
        metadata = proposal_metadata(proposal_fields, sources, report.plan)
        if dry_run:
            draft = prepare_authoring_proposal(report.plan, sources.model, command_id='import.apply',
                proposal_fields=metadata, gates=gates, strict=strict)
            outcome = dict(proposal=draft.data, publication_kind='proposal_draft',
                dry_run=True, project_writes_performed=False, approval_granted=False)
        else:
            def current():
                sources.verify_history(transaction_id=txid, request_id=request_id)
                guard()
            outcome = publish_authoring_proposal(report.plan, sources.model, command_id='import.apply',
                proposal_fields=metadata, transaction_id=txid, authority=authority, gates=gates,
                strict=strict, services=services, source_guard=current,
                package_files=tuple(ModelDocument(p, sources.snapshot.raw[p]) for p in sources.packages))
    elif dry_run:
        checked = assess_change_target(report.plan, sources.model, policy=POLICY, gates=gates, strict=strict)
        checked.require_valid()
        outcome = ChangeExecutionResult._create(checked, dry_run=True, fail_on_change=False).data
    else:
        try:
            outcome = _apply_saved_plan(report.plan, sources.model, command_id='import.apply', transaction_id=txid,
                authority=authority, gates=gates, strict=strict, bound_policy=POLICY,
                package_files=tuple(ModelDocument(p, sources.snapshot.raw[p]) for p in sources.packages))
        except Exception:
            # Native gate diagnostics must not hide a changed external input.
            # This recheck grants neither rollback nor a successful completion.
            guard()
            raise
        if outcome['plan_sha256'] != report.plan.sha256:
            raise AuthoringError('request_plan_conflict', exit_code=6)
    return dict(format_version='raw-import-execution-v1', input_parsed=True,
        source_sha256=sha256(raw).hexdigest(), historical_completion=False,
        import_completed=not (dry_run or as_proposal) and outcome.get('completion') is not None, outcome=outcome, approval_granted=False)


def execute_force(root, raw, input_format, request_bytes, saved_bytes, *, expected_plan_sha256,
                  actor, request_id, guard, dry_run=False, authority=None, services=None,
                  strict=False, force_reason=None, as_proposal=False, proposal_fields=None, _fail_on_change=False):
    from ..changes.force_saved import apply_saved
    from ..authoring.project_sources import AuthoringSources
    from ..changes.write_guard_values import require
    saved = parse_json_object(saved_bytes)
    plan = ChangePlan(jcs(saved.get('change_plan')))
    require(actor == plan.data['actor'] and request_id == plan.data['request_id'],
        'raw_import_actor_binding_changed', exit_code=6)
    def observe():
        guard()
        require(sha256(saved_bytes).hexdigest() == expected_plan_sha256,
            'raw_import_plan_bytes_changed', exit_code=6)
        require(plan.data['change_plan_id'] == bound_plan_id(raw, input_format, request_bytes),
            'raw_import_source_binding_changed', exit_code=6)
        report, _ = prepared(AuthoringSources(root), raw, input_format, request_bytes,
            guard=guard, services=services, strict=strict)
        require(jcs(saved) == report.canonical_bytes, 'raw_import_plan_observation_changed', exit_code=6)
        report.require_valid()
    return apply_saved(root, plan, command='import.apply', expected_plan_sha256=plan.sha256,
        authority=authority, dry_run=dry_run, force=True, force_reason=force_reason, _fail_on_change=_fail_on_change,
        observe=observe, services=services, as_proposal=as_proposal, proposal_fields=proposal_fields, execution_binding=dict(
            import_format=input_format, source_sha256=sha256(raw).hexdigest(),
            request_sha256=sha256(request_bytes).hexdigest(), saved_sha256=sha256(saved_bytes).hexdigest(),
            expected_import_plan_sha256=expected_plan_sha256, strict=strict))


def _proposal_replay(source, plan, fields):
    from ..changes.receipt_read import _read_confirmed_request, _CompletionProof
    from ..changes._lock_files import LockFiles
    from ..changes.core import prepare_change_plan
    from ..authoring.native_proposal import proposal_metadata
    from ..authoring.execution import _replay
    value = plan.data
    if value['request_id'] is None:
        return None
    receipt = _read_confirmed_request(source, value['request_id'])
    if receipt is None:
        return None
    with LockFiles(source.boundary.root) as files:
        proof = _CompletionProof(files, source, receipt.data['transaction_id'])
        binding = proof.journal.data['authoring_binding']
        ops = binding['operations']
        if binding['command_id'] != 'proposal create' or binding['actor'] != value['actor'] or len(ops) != 1 or ops[0]['op'] != 'proposal_create':
            raise AuthoringError('proposal_request_conflict', exit_code=6)
        record = ops[0]['record']
        inner = {k:v for k,v in value.items() if k != 'change_plan_sha256'}
        inner.update(base=record['change_plan']['base'], expected_result=record['change_plan']['expected_result'])
        proposal_metadata(fields, None, prepare_change_plan(inner), recorded=record)
        request = prepare_authoring_request(command_id='proposal create', actor=value['actor'],
            request_id=value['request_id'], operations=ops)
        proof.check()
    from ..proposals.review_policy import pending_review
    result = _replay(source, request, 'proposal.create')
    return {**result, 'proposal': record, 'publication_kind': 'proposal_draft',
        'review_validity': pending_review(source.configuration)}
