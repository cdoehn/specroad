"""Complete Plan Work adapter over the existing immutable native journal.

The contract, saved originals and exact successor construction are separate
from computation. Only the registered adapter can execute the next unit.
"""
from copy import deepcopy
from hashlib import sha256
from ..cli.requests import CommandRequest
from ..model.canonical import canonical_json_bytes as jcs
from ..storage.json_syntax import parse_json_object as parsed
from ..qualification.errors import require
from ..migration.plan_values import b64
from .manifest import _create_manifest, partition_work_manifest, complete_work_manifest
from ._request_binding import _command
from .resume import _runtime_build
from .control import _initial
from ._completion import read_completion
from ._plan_inputs import describe, capture, seal, units
from ._plan_contract import COMMANDS, checked, protected_paths, window_successor, _next_scan, _next_window
from ._plan_bytes import _files, _scan_state
from ._plan_transition import _insert

def prepare(invocation, *, selection=None, options=None):
    command = invocation.command.command_id
    flags = {k:v for k,v in (options or dict(invocation.options)).items()
             if k in ('--input','--offset','--limit','--configuration','--summary')}
    request = CommandRequest(command, arguments=dict(invocation.arguments), options=flags)
    binding = _command(invocation.registry, request)
    control = describe(invocation.resolved.project_root, command,
                       dict(invocation.arguments), flags, selection)
    return _create_manifest(invocation.registry, binding, tool_build=_runtime_build(),
        source_bindings=dict(project_id=control['project_id'],scope=['project'],model_root_sha256=None),
        inputs=[dict(root_id='control',path='request.json',raw=jcs(control))], units=units(control))


def advance(current):
    control, tasks, done, evidence = checked(current)
    if current.as_dict()['state'] == 'completed':
        return current
    require(current.as_dict()['state'] == 'running', 'plan_work_not_running', exit_code=6)
    if len(done) == len(tasks):
        data = evidence['context_finalize' if control['command_id']=='plan.context' else 'evaluate']
        return complete_work_manifest(current, data['document'], exit_code=data['exit_code'])
    task = tasks[len(done)]; phase, part = task['phase'], task['range']
    if phase in ('capture','validate'):
        raw = capture(control,part)
        digest = sha256(raw).hexdigest()
        if phase == 'capture':
            data = dict(bytes_base64=b64(raw),sha256=digest)
        else:
            require(evidence[f"capture:{part['file']}:{part['offset']}"]['sha256'] == digest,
                    'plan_work_source_changed', exit_code=6, path=control['files'][part['file']]['path'])
            data = dict(sha256=digest)
    else:
        files = {} if phase=='context_walk' else _files(control,evidence,
            only=part['file'] if phase in ('scan','compile') else None)
        if phase == 'seal':
            data = seal(control,files)
        elif phase == 'scan':
            from ..storage._plan_scan import scan_window
            index = part['file']; path = control['files'][index]['path']
            state = _scan_state(tasks,done,evidence,index)
            data = scan_window(files[path],path,state)
            # Keep closed records once; only the last open body span crosses a window.
            records = data['records']
            data['closed_records'] = records if data['complete'] else records[:-1]
            data['records'] = [] if data['complete'] else records[-1:]
            declaration = _next_scan(task,data)
            if declaration is not None:
                require(state is None or data['line'] > state['line'], 'plan_work_scan_no_progress')
                return _insert(current,task,data,declaration)
        elif phase == 'compile':
            from ..storage.plan_markdown import _compile_records
            index = part['file']; path = control['files'][index]['path']
            state = _scan_state(tasks,done,evidence,index)
            require(state is not None and state['complete'], 'plan_work_scan_incomplete')
            records = [row for t in tasks[:len(done)]
                if t['phase'] == 'scan' and t['range']['file'] == index
                for row in evidence[t['key']]['closed_records']]
            from ..model.configuration import ProjectConfiguration
            prefix=ProjectConfiguration(parsed(files['specroad.json'])).id_prefix
            plan = _compile_records(files[path],path,prefix,deepcopy(records))
            data = dict(projections=[p.data for p in plan.projections])
        elif phase == 'context_walk':
            from ..graph.plan_context import context_window
            prepared=evidence['evaluate']['prepared']
            previous=[evidence[t['key']] for t in tasks[:len(done)] if t['phase']=='context_walk']
            state=previous[-1] if previous else dict(included=prepared['starts'],pending=prepared['starts'],current=None,edge=0)
            data=context_window(prepared['adjacent'],prepared['decisions'],prepared['configuration'] is None,state)
            declaration=_next_window(task,data)
            if declaration is not None:
                require(data != state,'plan_work_graph_no_progress')
                return _insert(current,task,data,declaration)
        elif phase == 'context_finalize':
            from ._plan_evaluate import close_context
            states=[evidence[t['key']] for t in tasks[:len(done)] if t['phase']=='context_walk']
            require(bool(states),'plan_work_graph_incomplete')
            result=close_context(control,files,evidence['evaluate']['prepared'],states[-1])
            from ._plan_evaluate import evaluate
            projections={row['path']:evidence[f'compile:{index}']['projections']
                for index,row in enumerate(control['files']) if f'compile:{index}' in evidence}
            # This separate declared closing proof checks the retained graph
            # result against the complete owned inventory, not live sources.
            expected=evaluate(control,files,projections)
            require(result.as_dict()==expected.as_dict(),'plan_work_graph_result_changed')
            data=dict(document=result.as_dict(),exit_code=result.exit_code)
        else:
            from ._plan_evaluate import evaluate
            projections = {row['path']:evidence[f'compile:{index}']['projections']
                for index,row in enumerate(control['files']) if f'compile:{index}' in evidence}
            # The global closing phase independently proves the full carriers.
            # It is declared once and never replays on completed-result retries.
            from ..storage.plan_markdown import parse_plan
            for path, values in projections.items():
                require(values == [p.data for p in parse_plan(files[path],path=path).projections],
                        'plan_work_projection_changed')
            if control['command_id']=='plan.context':
                data=dict(prepared=evaluate(control,files,projections,prepare=True))
            else:
                result = evaluate(control,files,projections)
                data = dict(document=result.as_dict(),exit_code=result.exit_code)
    return partition_work_manifest(current, {task['unit_id']:jcs(dict(phase=phase,data=data))})


def resume(store):
    _initial(store,_runtime_build())
    return store._update(advance)


def outcome(manifest):
    checked(manifest)
    require(manifest.as_dict()['state'] == 'completed', 'plan_work_incomplete')
    record = read_completion(manifest.as_dict(),manifest.objects,manifest._registry)
    return record['outcome'], record['exit_code']
