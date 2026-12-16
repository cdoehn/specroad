"""Native read-only plan context registration, lazy model imports."""
from dataclasses import replace

from .contracts import CommandProtocol, WorkContract
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile


def step_contract(command):
    """The step selector shares the reader, without the file-based Work protocol."""
    options = tuple(replace(o, required=True) if o.flag == '--step' else o for o in command.options)
    example = {'command_id': 'plan.context', 'options': {'--step': '15.C', '--format': 'json'}}
    return replace(command, options=options, protocol=replace(command.protocol, example=example,
        result_schema='plan-step-context-v1',
        handler_exit_codes=tuple(code for code in command.protocol.handler_exit_codes if code != 8),
        work=WorkContract('plan_step_context', ('complete_current_plan_inventory', 'bound_original_snapshot'))))


def context_command(invocation):
    from pathlib import Path
    from ..model.errors import ModelError
    from ..storage.json_syntax import parse_json_object
    from ..security import ProjectBoundary, SafetyViolation
    from ..query._read_errors import read_failure, read_details
    from ..query.plan_context import _plan_context_steps
    from ..query.read_work import complete_read_steps
    try:
        page={}
        for flag,default in (('--offset',0),('--limit',100)):
            value=invocation.options.get(flag,str(default))
            if type(value) is not str or not value.isascii() or not value.isdigit():
                raise ModelError('plan_context_nonnegative_page_required')
            page[flag[2:]]=int(value)
        if '--step' in invocation.options:
            return complete_read_steps(_plan_context_steps(invocation.resolved.project_root, None,
                step=invocation.options['--step'], plan_id=invocation.options.get('--plan'),
                services=invocation.restore_services, **page), call=invocation.consumption_call)
        path=Path(invocation.options['--input'])
        if not path.is_absolute():path=invocation.resolved.working_directory/path
        boundary=ProjectBoundary(path.parent);raw=boundary.read_bytes(path.name)
        request=parse_json_object(raw)
        from .plan_work import selected, start
        if selected(invocation):
            from ..graph._plan_context_request import context_request
            request = context_request(request)
            return start(invocation,selection=request)
        return complete_read_steps(_plan_context_steps(invocation.resolved.project_root,request,
            **page,input_binding=(boundary,path.name,raw)),call=invocation.consumption_call)
    except (ModelError,SafetyViolation,OSError) as error:
        return read_failure('plan.context',error,None,read_details())


def context_commands():
    return (CommandSpec('plan.context',('plan','context'),CommandClass.READ_ONLY,
        PreflightProfile.PROJECT_READ,EffectScope.EXTERNAL_OUTPUT,handler=context_command,
        requires_project=True,configuration_schema_required=True,budget_policy_version='runtime-budget-v2',
        options=(OptionSpec('--input', takes_value=True, excludes=('--step', '--plan', '--code-root')),
            OptionSpec('--step', takes_value=True, excludes=('--work-dir',)),
            OptionSpec('--plan', takes_value=True), OptionSpec('--code-root', takes_value=True),
            OptionSpec('--offset',takes_value=True),OptionSpec('--limit',takes_value=True),
            OptionSpec('--project',takes_value=True),
            OptionSpec('--format',takes_value=True,choices=('pretty','json')),
            OptionSpec('--quiet'),OptionSpec('--no-color'), OptionSpec('--work-dir',takes_value=True)),
        protocol=CommandProtocol('plan-context-v1',{'command_id':'plan.context',
            'options':{'--input':'selection.json','--format':'json'}},
            handler_exit_codes=(0,2,3,4,5,6,7,8),diagnostic_codes=(
                'CORE_USAGE','CORE_MODEL','CORE_SECURITY','CORE_CONFLICT','CORE_ENVIRONMENT'),
            work=WorkContract('plan_context',('complete_current_plan_inventory','bound_original_snapshot','full_global_closure'), continuation_supported=True, checkpoint_algorithms=('work-manifest-segments-v1',), external_side_effects=('external_work_directory',)))),)
