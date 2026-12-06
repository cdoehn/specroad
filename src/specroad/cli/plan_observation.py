"""Read-only plan observations; checkbox reads never infer Git completion."""
from .contracts import CommandProtocol, PositionalSpec, WorkContract
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .results import CommandResult, OperationFailure


def plan_observation_command(invocation):
    # Bootstrap registration must not load model, storage or security services.
    from ..model.errors import ModelError
    from ..security import SafetyViolation
    from ..bundles.errors import BundleError
    from ..query._read_errors import read_failure, read_details
    from ..storage.project import ProjectSource
    from ..query.plan_progress import _read_plan_progress
    from ..query.plan_coverage import _read_plan_coverage
    command = invocation.command.command_id
    project = None
    try:
        from .plan_work import selected, start
        if selected(invocation):
            return start(invocation)
        source = ProjectSource(invocation.resolved.project_root)
        project = {'project_root': str(source.boundary.root),
                   'project_id': source.configuration.project_id}
        if command == 'plan.impact':
            from ..query.plan_impact import _read_plan_impacts
            observation = _read_plan_impacts(source, invocation.arguments['target'])
        elif command == 'plan.progress':
            observation = _read_plan_progress(source, invocation.arguments['target'],
                                              summary_only=invocation.options.get('--summary', False))
        else:
            observation = _read_plan_coverage(source, [invocation.arguments['target']],
                configuration_id=invocation.options.get('--configuration'))
        if command == 'plan.impact' and not observation['plan_impact']['complete']:
            from .results import FailureKind
            return CommandResult.failed(command, FailureKind.MODEL, complete=False, project=project,
                details=read_details(), result={'format_version':'plan-observation-command-v1',
                    'command_id':command,'observation':observation})
        return CommandResult(command, project=project, details=read_details(), result={
            'format_version':'plan-observation-command-v1', 'command_id':command,
            'observation':observation})
    except (OperationFailure, ModelError, SafetyViolation, BundleError, OSError) as error:
        return read_failure(command, error, project, read_details())


def plan_read_commands():
    from .commands import _read_runtime_options
    return tuple(CommandSpec(command, tuple(command.split('.')), CommandClass.READ_ONLY,
        PreflightProfile.PROJECT_READ, EffectScope.EXTERNAL_OUTPUT, handler=plan_observation_command,
        requires_project=True, configuration_schema_required=True,budget_policy_version='runtime-budget-v2',
        positionals=(PositionalSpec('target'),), options=(OptionSpec('--project', takes_value=True),
            OptionSpec('--format', takes_value=True, choices=('pretty','json')),
            OptionSpec('--quiet'), OptionSpec('--no-color'), OptionSpec('--work-dir',takes_value=True), *_read_runtime_options()) +
            {'plan.progress': (OptionSpec('--summary'),),
             'plan.coverage': (OptionSpec('--configuration', takes_value=True),)}.get(command, ()),
        protocol=CommandProtocol('plan-observation-command-v1', {'command_id':command,
            'arguments':{'target':'SR-IPLAN-'+'0'*26}, 'options':{'--format':'json'}},
            handler_exit_codes=(0,2,3,4,5,6,7,8), diagnostic_codes=(
                'CORE_MODEL','CORE_SECURITY','CORE_CONFLICT','CORE_ENVIRONMENT'),
            work=WorkContract('plan_observation',('complete_current_plan_inventory','bound_original_snapshot','full_global_closure'), continuation_supported=True, checkpoint_algorithms=('work-manifest-segments-v1',), external_side_effects=('external_work_directory',))))
        for command in ('plan.progress','plan.coverage','plan.impact'))
