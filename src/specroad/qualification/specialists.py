"""Native specialist checks over the exact owned project model."""
from ..graph.review_status import RelationReviewStatuses
from ..graph.relation_obligations import RelationObligations
from ..validation.approval import _assess
from ..validation.approval_values import _ApprovalSources
from .services import RequirementReviewInputs
from ._inputs import ProjectInputs
from .errors import MissingInputProvider, require


def _provider(services, name, *, path=None, reason=None):
    provider = getattr(services, name)
    if provider is None:
        raise MissingInputProvider(name, path=path, reason=reason)
    return provider


def approval_checks(project, services):
    """Rebind every current human review to the complete original stored model."""
    from ..validation._formal_batch import prepare
    from ..validation._inventory import current_inventory
    model = project.model
    results = {}
    sources = batch = None
    for artifact in project.state.values():
        if artifact['artifact_type'] != 'requirement' or artifact['maturity'] != 'approved':
            continue
        identity = artifact['id']
        review = _provider(services, 'requirement_review', path=identity)
        inputs = review(model.snapshot(), identity)
        require(type(inputs) is RequirementReviewInputs,
                'restore_native_approval_inputs_required', path=identity)
        if sources is None:
            sources = _ApprovalSources(model.documents)
            if model.legacy_manifest is None and current_inventory() is not None:
                batch = prepare(model.documents, project.records, model.profile)
        supplied = inputs.context._fields
        context = sources.context(identity, profile=model.profile,
            candidate=None if batch is None else batch.records[identity].source_bytes,
            configuration=model.configuration.data, mode='stored',
            quality_fields=supplied['quality_fields'], interface_fields=supplied['interface_fields'])
        require(inputs.context.input_sha256 == context.input_sha256,
                'restore_approval_context_changed', path=identity, exit_code=6)
        assessment = _assess(context, batch=batch, review=inputs.review,
            verifier=inputs.verifier, prerequisites=inputs.prerequisites)
        if not assessment.data['requirements_satisfied']:
            findings = assessment.data['findings']
            require(False, findings[0]['reason'] if findings else 'restore_requirement_review_invalid',
                    path=identity)
        results[identity] = (context, assessment)
    return results


def review_checks(model):
    return _review_checks(ProjectInputs(model))


def _review_checks(project):
    """Keep historic negative/stale records; never turn them into approval."""
    model, records = project.model, project.records
    statuses = RelationReviewStatuses(records, force_provenance=model.force_provenance)
    by_relation = {s.relation_id: s for s in statuses.statuses}
    approved = {a['id'] for a in project.state.values() if a['maturity'] == 'approved'
                and a.get('schema_version') == '0.2.0'}
    obligations = RelationObligations(records, profile_rules=model.profile.minimum_relation_rules())
    for check in obligations.checks:
        if check.artifact_id in approved and check.minimum > 0 and check.severity == 'error':
            require(check.satisfied and all(by_relation[key].status == 'current'
                    for key in check.relation_ids), 'restore_retained_approval_review_invalid',
                    path=check.artifact_id)
    return statuses


def proposal_checks(project, services):
    from ..proposals import ProposalOriginal, ProposalInputs, assess_proposal
    model = project.model
    results = {}
    for document in project.native_documents('proposal'):
        original = ProposalOriginal(document.content, path=document.path)
        originals = _provider(services, 'proposal_inputs', path=document.path,
                              reason='restore_proposal_original_contexts_required')
        inputs = originals(model.snapshot(), original)
        require(type(inputs) is ProposalInputs, 'restore_native_proposal_inputs_required', path=document.path)
        results[original.binding.proposal_id] = assess_proposal(original, inputs, model, services=services)
    return results


def configuration_checks(model):
    from ..configurations.evaluation import evaluate_configuration
    from ..configurations.applicability import evaluate_applicability
    from ..migration.model_inputs import records as model_records
    records = model_records(model)
    configurations = [r.identity.id for r in records if r.identity.artifact_type == 'configuration']
    for identity in configurations:
        value = evaluate_configuration(records, identity).data
        require(not value['inconsistent_dependencies'], 'configuration_dependency_excluded', path=identity)
    # Applicability contracts are checked by evaluate_configuration, including
    # inheritance and native expressions. The unconfigured project is retained.
    for record in records:
        if record.storage_class != 'legacy_immutable':
            evaluate_applicability(record)


def task_gate(project, services):
    from ..planning.task_implementation import task_done_read_gate
    if not any(a['artifact_type'] == 'task' and a['implementation_status'] == 'implemented'
               for a in project.state.values()):
        return ()
    model = project.model
    task_done = _provider(services, 'task_done')
    return (task_done_read_gate(model, task_done(model.snapshot())),)


def external_checks(project, services, subjects, *, refresh_preimage=None):
    # Resolve each selector in turn so a later lookup cannot mask the
    # first provider failure. Retain the native inputs, never a response.
    originals = ((i, project.native[i], project.state[i]['artifact_type']) for i in subjects)
    return check_external_records(project.model, services, originals, refresh_preimage=refresh_preimage)


def check_external_records(model, services, observations, *, refresh_preimage=None):
    """Always open the current provider, even for an already checked native record."""
    from ..storage.record_artifact import RecordArtifact
    from ..verification.code_reference_state import CodeReferenceState
    preimage = refresh_preimage.data if type(refresh_preimage) is CodeReferenceState else None
    originals = []
    for row in observations:
        identity, document, kind = row
        originals.append(row)
        if kind == 'source':
            from hashlib import sha256
            record = RecordArtifact(document.content, expected_type='source', path=document.path)
            value = record.data
            if 'content_sha256' not in value and 'excerpt' not in value:
                # The source contract permits unapproved locator metadata.
                # A restore must not invent a byte binding or require fetching
                # an external document merely to retain that valid metadata.
                require(value['maturity'] != 'approved',
                        'restore_source_content_binding_required', path=identity)
                continue
            content = _provider(services, 'source_content', path=identity)
            raw = content(model.snapshot(), record)
            require(type(raw) is bytes, 'restore_source_content_bytes_required', path=identity)
            if 'content_sha256' in value:
                require(sha256(raw).hexdigest() == value['content_sha256'],
                        'restore_source_content_changed', path=identity, exit_code=6)
            else:
                require('excerpt' in value and raw == value['excerpt'].encode('utf-8'),
                        'restore_source_content_binding_required', path=identity)
            continue
        if kind != 'code_ref':
            # Source metadata and bound attachments are checked by the native
            # record/model readers. A URI is data and never triggers a fetch.
            continue
        record = RecordArtifact(document.content, expected_type='code_ref', path=document.path)
        code_source = _provider(services, 'code_source', path=identity)
        from ..authoring.code_qualification import assessed, native_reader, selected_checkout
        commit = preimage['git_commit'] if preimage is not None and preimage['reference'] == record.data else None
        observation = assessed(native_reader(code_source, model, record, commit), record,
                               selected_checkout(services))
        if observation.data['state'] != 'current':
            # A guarded repair may start with its exact observed preimage.
            # All other records and the separately validated target must be current.
            require(type(refresh_preimage) is CodeReferenceState and refresh_preimage.sha256 == observation.sha256,
                    'restore_code_reference_not_current', path=identity)
    return tuple(originals)
