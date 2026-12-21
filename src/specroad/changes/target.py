"""One target-evaluation path for explicit direct and saved-plan adapters.

Complete supplied-model checks, recomputed metadata/root and semantic diff do
not replace live inventory, durable transaction preparation or authorization.
Negative review writes retain their failed review assessment separately from
the mandatory whole-target write gates; unrelated errors remain blocking.
"""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..model.paths import artifact_path
from ..storage.json_syntax import parse_json_object
from ..validation import ModelDocument, validate_model, assess_validation
from .values import ChangePlan
from .lifecycle import prepare_plan_lifecycle, prepare_change_lifecycle
from .reviews import review_mode, prepare_review_candidates
from .negative_reviews import review_assessment
from .core import prepare_change_plan
from .target_values import TargetError, TargetPolicy, TargetAssessment, TARGET_VERSION
from .target_model import TargetModel, _sequence, _project_scope
from ._target_checks import _gates, _empty_target_gates, _describe
from ._normalization_target import normalization_mode, normalization_documents
from ._target_materialization import materialize_target, validation_resources

def assess_change_target(plan, model, *, policy, gates=(), strict=False):
    """Recompute every result and validate ALL target artifacts, not touched IDs.

    Failure reports can be inspected but cannot be promoted to a prepared
    transaction. Mandatory command gates and missing model services fail closed.
    """
    from .baselines import baseline_mode, prepare_baseline_candidates, object_documents
    from .evidence import evidence_mode, prepare_evidence_candidates
    from .evidence_import import import_mode, prepare_import_candidates
    if type(plan) is not ChangePlan or type(model) is not TargetModel or type(policy) is not TargetPolicy:
        raise TargetError('target_plan_model_policy_required')
    if type(strict) is not bool: raise TargetError('target_strict_boolean_required')
    model = model.snapshot()
    policy = TargetPolicy(policy.command_id, policy.version, policy.required_gate_ids)
    plan = ChangePlan(plan.source_bytes)  # Enforce the unchanged self-hash again.
    value = plan.data
    scope = _project_scope(value['base']['scope_descriptor'])
    base = model.manifest(model.artifacts, scope)
    if value['base']['model_root_sha256'] != base.sha256:
        raise TargetError('target_base_root_mismatch', pointer='/base/model_root_sha256')
    from .standard_approval import require_gate
    require_gate(gates, value['operations'], model, actor=value['actor'], planned_at=value['planned_at'])
    from .requirement_approval import require_requirement_approval_gate
    require_requirement_approval_gate(gates, value['operations'], model,
        actor=value['actor'], planned_at=value['planned_at'])
    if any('review_set' in op for op in value['operations']):
        from ._review_set_gate import require_set_gate
        require_set_gate(gates, value, model, policy)
    from ._saved_plan_fold import fold_saved_plan
    folded, normalize, baseline = fold_saved_plan(plan, model,
        observed_base_root=base.sha256, observed_scope=scope)
    artifacts = folded.artifacts
    originals = {parse_json_object(d.content)['id']:d for d in model.documents}
    documents = []
    for artifact in artifacts:
        if artifact['artifact_type'] in ('implementation_plan', 'plan_entry'):
            continue
        old = originals.get(artifact['id'])
        raw = old.content if old is not None and canonical_json_sha256(parse_json_object(old.content)) == canonical_json_sha256(artifact) else canonical_json_bytes(artifact)
        documents.append(ModelDocument(artifact_path(artifact['artifact_type'],artifact['id'],model.configuration.id_prefix), raw))
    documents = tuple(sorted(documents,key=lambda d:d.path))
    representation = {}
    from .incoming_resources import documents as attachment_documents
    resource_documents = (*tuple(ModelDocument(s.path, s.source_bytes) for s in model.plan_sources),
        *attachment_documents(model, value['operations']),
        *(object_documents(value['operations'][0]) if baseline else ()))
    target_model = materialize_target(model, documents + resource_documents)
    if hasattr(folded, 'target_model'):
        target_model = materialize_target(folded.target_model, attachment_documents(model, value['operations']))
        documents = target_model.documents
        artifact_paths = {d.path for d in documents}
        resource_documents = tuple(ModelDocument(p, raw) for p, raw in sorted(target_model.source_files.items())
            if p not in artifact_paths and model.source_files.get(p) != raw)
    target = target_model.manifest(artifacts, scope)
    if target.sha256 != value['expected_result']['model_root_sha256']:
        raise TargetError('target_result_root_mismatch', pointer='/expected_result/model_root_sha256')
    if normalize:
        documents, resource_documents, representation = normalization_documents(model, value['operations'])
        target_model = materialize_target(model, documents + resource_documents)
        if target_model.manifest(target_model.artifacts, scope).sha256 != target.sha256:
            raise TargetError('normalization_semantic_root_changed')
    registered, missing = _gates(gates,policy,plan,target_model)
    from .requirement_approval import approval_target_contexts
    report = validate_model(documents, profile=target_model.profile, gates=registered,
                            resources=validation_resources(target_model), plan_sources=target_model.plan_sources,
                            approval_contexts=approval_target_contexts(gates, documents, target_model))
    report = _empty_target_gates(report, registered, target_model.profile)
    assessment = assess_validation(report, fail_on=target_model.configuration.data['validation_policy'].get('fail_on','error'),
                                   strict=strict, documents=target_model.validation_documents)
    negative_review = (len(value['operations']) == 1
        and value['operations'][0]['op'] == 'relation_review_record'
        and value['operations'][0]['record']['decision'] == 'rejected')
    valid = assessment.passed and report.complete and not missing
    if valid and policy.command_id == 'change.batch':
        from ._batch_work import describe_target
        diff, impact = describe_target(model, target_model, plan, policy, strict,
            lambda: _describe(model, artifacts, target_model=target_model))
    else:
        diff, impact = _describe(model, artifacts, target_model=target_model)
    binding = {'version':TARGET_VERSION, 'plan_sha256':plan.sha256, 'base_model_root':base.sha256,
        'target_model_root':target.sha256, 'resources_sha256':model.resources_sha256,
        'validation_input_sha256':report.data['input_sha256'], 'command':policy.data(),
        'strict':strict, 'source_files':[{'path':p,'sha256':sha256(b).hexdigest()}
                                      for p,b in sorted(model.source_files.items())]}
    return TargetAssessment._create({'format_version':TARGET_VERSION,
        'input_sha256':canonical_json_sha256(binding), 'binding':binding,
        'base_manifest':base.data, 'target_manifest':target.data,
        'target_validated':bool(valid), 'checks_complete':report.complete and not missing,
        'missing_command_gates':missing,
        'validation':assessment.as_dict(), 'diff':diff, 'impact':impact,
        **{key:impact[key] for key in ('plan_impacts','plan_impact')},
        **({'review_assessment': review_assessment(folded,
            fail_on=target_model.configuration.data['validation_policy'].get('fail_on', 'error'),
            strict=strict)} if negative_review else {}),
        **({'representation':representation} if normalize else {}),
        'lifecycle':{'metadata_applied':False if normalize else folded.metadata_applied, 'decisions':list(folded.decisions),
                     'history_complete':False, 'previously_approved_ids':list(folded.previously_approved_ids)},
        'validation_scope':'complete_supplied_project_target', 'project_files_verified':False,
        'atomic_snapshot':False, 'transaction_prepared':False, 'execution_ready':False,
        'approval_granted':False, 'write_authorized':False},plan,documents,
        resource_documents=resource_documents)


def prepare_change_target(model, operations, *, change_plan_id, request_id, actor,
        planned_at, scope_descriptor, metadata_policy_version, policy, gates=(),
        preconditions=(), strict=False):
    """Create a regular plan from explicit inputs, then use the saved-plan path.

    No ID/time/user discovery. Both entry paths run the same full target gates.
    An invalid target can be inspected, never passed off as a prepared write.
    Operations are explicit prepared data, not raw CLI drafts: create payloads
    must satisfy the existing plan contract, including bound creation metadata.
    """
    from .baselines import baseline_mode, prepare_baseline_candidates, object_documents
    from .evidence import evidence_mode, prepare_evidence_candidates
    from .evidence_import import import_mode, prepare_import_candidates
    if type(model) is not TargetModel or type(policy) is not TargetPolicy:
        raise TargetError('target_model_policy_required')
    from .values import ChangeOperation
    from ._patch_values import _snapshot
    model = model.snapshot()
    scope = _project_scope(scope_descriptor)
    operations = [ChangeOperation(v).data for v in _sequence(operations, 'target_operations_required')]
    preconditions = _snapshot(list(_sequence(preconditions, 'target_preconditions_required')), '/preconditions').data
    from ..proposals._control_dispatch import control_mode as review_start_mode, prepare_candidates as prepare_control_candidates
    from .requirement_approval import (approval_mode, prepare_requirement_candidates,
        require_requirement_approval_gate)
    require_requirement_approval_gate(gates, operations, model, actor=actor, planned_at=planned_at)
    from .standard_approval import mode as standard_mode, prepare as prepare_standard, require_gate
    require_gate(gates, operations, model, actor=actor, planned_at=planned_at)
    approving = approval_mode(operations)
    controlled = review_start_mode(operations)
    normalize = not controlled and normalization_mode(operations)
    baseline = not controlled and baseline_mode(operations)
    evidence = not controlled and evidence_mode(operations)
    imported = not controlled and import_mode(operations)
    from .plan_candidates import mode as plan_mode, prepare as prepare_plans
    if plan_mode(operations):
        folded = prepare_plans(model, operations, metadata_policy_version=metadata_policy_version,
            actor=actor, planned_at=planned_at, preconditions=preconditions)
        target_model = folded.target_model
    elif standard_mode(operations):
        folded = prepare_standard(model, operations, metadata_policy_version=metadata_policy_version,
            actor=actor, planned_at=planned_at, preconditions=preconditions)
        target_model = model
    elif approving:
        folded = prepare_requirement_candidates(model, operations,
            metadata_policy_version=metadata_policy_version, actor=actor,
            planned_at=planned_at, preconditions=preconditions)
        target_model = model
    elif controlled:
        folded = prepare_control_candidates(model, operations,
            metadata_policy_version=metadata_policy_version, actor=actor,
            planned_at=planned_at, preconditions=preconditions)
        target_model = getattr(folded, 'target_model', model)
    elif evidence or imported:
        prepare = prepare_import_candidates if imported else prepare_evidence_candidates
        folded = prepare(model, operations,
            metadata_policy_version=metadata_policy_version, actor=actor,
            planned_at=planned_at, preconditions=preconditions)
        target_model = model
    elif baseline:
        folded = prepare_baseline_candidates(model, operations, metadata_policy_version=metadata_policy_version,
            actor=actor, planned_at=planned_at, preconditions=preconditions)
        target_model = materialize_target(model, tuple(ModelDocument(
            artifact_path(a['artifact_type'], a['id'], model.configuration.id_prefix), canonical_json_bytes(a))
            for a in folded.artifacts if a['artifact_type'] not in ('implementation_plan', 'plan_entry')) + object_documents(operations[0]))
    else:
        prepare = prepare_review_candidates if review_mode(operations) else prepare_change_lifecycle
        folded = prepare(model.artifacts, [] if normalize else operations,
            metadata_policy_version=metadata_policy_version, actor=actor, planned_at=planned_at,
            preconditions=preconditions, source_files=model.source_files, **model.reservations,
            **({'profile': model.profile, 'model': model} if review_mode(operations) else {}))
        target_model = model
    from .incoming_resources import documents as attachment_documents
    incoming = attachment_documents(model, operations)
    if incoming or any(op['op'] in ('attachment_add', 'attachment_remove') for op in operations):
        target_model = materialize_target(target_model, tuple(ModelDocument(
            artifact_path(a['artifact_type'], a['id'], model.configuration.id_prefix), canonical_json_bytes(a))
            for a in folded.artifacts if a['artifact_type'] not in ('implementation_plan', 'plan_entry')) + incoming)
    plan = prepare_change_plan({'format_version':'1.2.0',
        'metadata_policy_version':metadata_policy_version, 'change_plan_id':change_plan_id,
        'request_id':request_id, 'actor':actor, 'planned_at':planned_at,
        'base':{'scope_descriptor':scope, 'model_root_sha256':model.manifest(model.artifacts,scope).sha256},
        'operations':operations, 'preconditions':preconditions,
        'result_artifacts':[{'artifact':c.data, 'sha256':c.candidate_sha256} for c in folded.candidates],
        'expected_result':{'model_root_sha256':target_model.manifest(folded.artifacts,scope).sha256}})
    return assess_change_target(plan, model, policy=policy, gates=gates, strict=strict)
