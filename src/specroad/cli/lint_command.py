"""Read-only CLI lint over complete native sources and explicit selections."""
from .contracts import CommandProtocol, PositionalSpec, WorkContract, CommandUsageError
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .options import global_options
from .results import CommandResult, FailureKind, OperationFailure


def command(invocation):
    from ..authoring._inspection_snapshot import InspectionSnapshot
    from ..lint.project import lint_model
    from ..query.show import _preflight
    from ..query._read_errors import read_failure, read_details
    from ..model.errors import ModelError
    from ..bundles.errors import BundleError
    from ..security import SafetyViolation
    from .changed_selection import changed_selection, lint_dependency_scope
    project = None
    try:
        snapshot = InspectionSnapshot(invocation.resolved.project_root, None, include_plan_sources=True)
        _preflight(snapshot.source)
        model = snapshot.model
        project = dict(project_id=model.configuration.project_id,
            project_root=str(snapshot.source.boundary.root))
        selected = invocation.arguments.get('ids') or None
        selected, changed, captured = changed_selection(invocation, model, selected)
        selected = lint_dependency_scope(model, selected)
        assessment, payload = lint_model(model, selected_ids=selected,
            allow_empty_selection=changed is not None,
            **{k: invocation.resolved.values[k] for k in ('fail_on', 'strict')})
        payload['changed_selection'] = changed
        for item in captured:
            item.verify_before_result()
        snapshot.verify_current()
        _preflight(snapshot.source)
        if assessment.exit_code:
            return CommandResult.failed('lint', FailureKind(assessment.exit_code),
                complete=assessment.complete, result=payload,
                diagnostics=assessment.diagnostics, project=project, details=read_details())
        return CommandResult('lint', result=payload, diagnostics=assessment.diagnostics,
            project=project, details=read_details())
    except (ModelError, BundleError, OperationFailure, SafetyViolation, OSError) as error:
        return read_failure('lint', error, project, read_details())


def spec():
    return CommandSpec('lint', ('lint',), CommandClass.READ_ONLY,
        PreflightProfile.PROJECT_READ, EffectScope.NONE, requires_project=True,
        configuration_schema_required=True, handler=command,
        positionals=(PositionalSpec('ids', required=False, repeatable=True),),
        options=(OptionSpec('--project', takes_value=True), OptionSpec('--changed-only'),
            OptionSpec('--against', takes_value=True), *global_options('--fail-on', '--strict'),
            OptionSpec('--format', takes_value=True, choices=('pretty', 'json', 'sarif')),
            OptionSpec('--quiet'), OptionSpec('--no-color')),
        protocol=CommandProtocol('native-lint-v1', {'command_id': 'lint'},
            handler_exit_codes=tuple(range(8)), diagnostic_codes=('CORE_USAGE', 'CORE_MODEL',
                'CORE_POLICY', 'CORE_ENVIRONMENT', 'CORE_CONFLICT', 'CORE_SECURITY',
                'SRV001', 'SRV002', 'SRV023', 'SRV030', 'SRV031', 'SRV032', 'SRV033', 'SRV182'),
            work=WorkContract('current_native_lint', ('complete_current_sources', 'native_rule_dependencies'))))
