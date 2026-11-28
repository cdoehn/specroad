"""Native read-only plan context registration, lazy model imports."""
from .contracts import CommandProtocol, WorkContract
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile


def context_command(invocation):
    from pathlib import Path
    from ..model.errors import ModelError
    from ..storage.json_syntax import parse_json_object
    from ..security import ProjectBoundary, SafetyViolation
    from ..query._read_errors import read_failure, read_details
    from ..query.plan_context import _plan_context_steps
    from ..query.read_work import complete_read_steps
    try:
        path=Path(invocation.options['--input'])
        if not path.is_absolute():path=invocation.resolved.working_directory/path
        boundary=ProjectBoundary(path.parent);raw=boundary.read_bytes(path.name)
        request=parse_json_object(raw)
        page={}
        for flag,default in (('--offset',0),('--limit',100)):
            value=invocation.options.get(flag,str(default))
            if type(value) is not str or not value.isascii() or not value.isdigit():
                raise ModelError('plan_context_nonnegative_page_required')
            page[flag[2:]]=int(value)
        return complete_read_steps(_plan_context_steps(invocation.resolved.project_root,request,
            **page,input_binding=(boundary,path.name,raw)),call=invocation.consumption_call)
    except (ModelError,SafetyViolation,OSError) as error:
        return read_failure('plan.context',error,None,read_details())


def context_commands():
    return (CommandSpec('plan.context',('plan','context'),CommandClass.READ_ONLY,
        PreflightProfile.PROJECT_READ,EffectScope.EXTERNAL_OUTPUT,handler=context_command,
        requires_project=True,configuration_schema_required=True,
        options=(OptionSpec('--input',takes_value=True,required=True),
            OptionSpec('--offset',takes_value=True),OptionSpec('--limit',takes_value=True),
            OptionSpec('--project',takes_value=True),
            OptionSpec('--format',takes_value=True,choices=('pretty','json')),
            OptionSpec('--quiet'),OptionSpec('--no-color')),
        protocol=CommandProtocol('plan-context-v1',{'command_id':'plan.context',
            'options':{'--input':'selection.json','--format':'json'}},
            handler_exit_codes=(0,2,3,4,5,6,7),diagnostic_codes=(
                'CORE_USAGE','CORE_MODEL','CORE_SECURITY','CORE_CONFLICT','CORE_ENVIRONMENT'),
            work=WorkContract('plan_context',('complete_current_plan_inventory',
                'bound_original_snapshot','full_selection_before_page','revalidate_before_delivery')))),)
