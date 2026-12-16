# Frozen before persistent reuse. The original pass selectors are bound below.
"""Explicit partial validation using the existing assessment/error contract.

Native closure verification precedes member semantics. Required semantic gates
remain required; unavailable services never become a successful validation.
"""
from dataclasses import replace
from unittest.mock import patch

from specroad.qualification import project as qualification
from support.validation_reference_passes import local_checks, check_evidence

from specroad.bundles.errors import BundleError
from specroad.cli.results import OperationFailure
from specroad.model.errors import ModelError
from specroad.security import SafetyViolation
from specroad.query._read_errors import read_failure, read_details
from specroad.validation import assess_validation
from support.validation_reference import validate_model
from specroad.validation.result_adapter import validation_command_result
from specroad.documents._read_model import PartialDocumentModel
from specroad.bundles._partial_read import partial_read_snapshot
from specroad.bundles._read_context import PartialReadContext


def validate_partial_project(root, *, selected_ids=None, configuration_id=None, gates=(), fail_on='error', strict=False):
    try:
        snapshot = partial_read_snapshot(root)
        if snapshot is None:
            raise ModelError('partial_validation_partial_root_required')
        model = PartialDocumentModel(snapshot)
        report = validate_model(model.documents, profile=model.profile, selected_ids=selected_ids,
                                gates=gates, partial=snapshot, configuration_id=configuration_id, plan_sources=model.plan_sources)
        assessment = assess_validation(report, fail_on=fail_on, strict=strict, documents=model.validation_documents)
        result = validation_command_result('validate', assessment)
        snapshot.verify_current()
        context = PartialReadContext(snapshot)
        return replace(result, details={**result.details, **context.details}, project=context.project)
    except (BundleError, OperationFailure, ModelError, SafetyViolation, OSError) as error:
        return read_failure('validate', error, None, read_details())


@patch.object(qualification, "_check_evidence", check_evidence)
def validate_command(invocation):
    root = invocation.resolved.project_root
    selected = invocation.arguments.get('id')
    # Preserve the existing structured single-ID request while accepting the
    # complete CLI selection. No selected identity becomes an implicit prefix.
    selected = None if selected is None else [selected, *invocation.arguments.get('additional_ids', ())]
    policy = {key: invocation.resolved.values[key] for key in ('fail_on', 'strict')}
    if invocation.options.get('--partial') is True:
        return validate_partial_project(root, selected_ids=selected, configuration_id=invocation.options.get('--configuration'), **policy)
    try:
        from specroad.authoring.project_sources import AuthoringSources
        from specroad.qualification.project import full_model_validation_options, project_validation_inputs
        from specroad.runtime.preflight import require_project_read_preflight
        from specroad.storage.preflight_metadata import MetadataPhases
        sources = AuthoringSources(root)
        source, model = sources.source, sources.model
        require_project_read_preflight(source.boundary, source.configuration_bytes, MetadataPhases())
        from specroad.cli.changed_selection import changed_selection
        selected, changed, comparisons = changed_selection(invocation, model, selected)
        jobs = int(invocation.options.get('--jobs', '1'))
        with local_checks(jobs, model if selected is None or selected else None):
            gates, approvals = (), ()
            if selected is None or selected:
                # Empty Git selections must not request whole-model services.
                model, _, gates, approvals = project_validation_inputs(
                    {**sources.snapshot.raw, **sources.receipts.payloads},
                    services=invocation.restore_services, jobs=jobs)
            report = validate_model(model.documents, selected_ids=selected,
                                    allow_empty_selection=changed is not None,
                                    configuration_id=invocation.options.get('--configuration'),
                                    **full_model_validation_options(model, gates, approvals))
        assessment = assess_validation(report, documents=model.validation_documents, **policy)
        for comparison in comparisons:
            comparison.verify_before_result()
        sources.verify_current()
        require_project_read_preflight(source.boundary, source.configuration_bytes, MetadataPhases())
        result = validation_command_result('validate', assessment)
        return replace(result, details={**result.details, 'changed_selection': changed},
            project={'project_root': str(source.boundary.root),
                     'project_id': model.configuration.project_id})
    except (BundleError, OperationFailure, ModelError, SafetyViolation, OSError) as error:
        from specroad.qualification.errors import QualificationError
        if isinstance(error, QualificationError) and error.reason.endswith('_provider_required'):
            from specroad.cli.results import CommandResult, FailureKind
            from specroad.diagnostics import Diagnostic
            return CommandResult.failed('validate', FailureKind.ENVIRONMENT,
                diagnostics=(Diagnostic('VALIDATION_UNAVAILABLE', 'error', 'validation',
                    'A required native input provider is unavailable.', rationale=error.reason),),
                details={**read_details(), 'native_input_failure': error.diagnostic()})
        return read_failure('validate', error, None, read_details())
