"""Complete read-only Plan work in the existing immutable native journal.

The input contract never changes. A lexical window may insert exactly its next
window before the declared closing phase; already completed evidence is kept.
No imported bytecode, live parser frame or project write is part of a checkpoint.
"""
import re
from copy import deepcopy
from hashlib import sha256

from ..cli.requests import CommandRequest
from ..cli.results import CommandResult
from ..model.canonical import canonical_json_bytes as jcs
from ..storage.json_syntax import parse_json_object as parsed
from ..qualification.errors import require
from ..migration.plan_values import b64, unb64
from ._data_contract import _object, _hash, _path
from .manifest import (_create_manifest, _bytes, _put, _tree, _partition,
    _task_binding, partition_work_manifest, complete_work_manifest)
from ._request_binding import _command
from .resume import _runtime_build
from .control import _initial
from ._completion import read_completion
from ._plan_inputs import describe, capture, seal, units

COMMANDS = ('plan.context','plan.progress','plan.coverage','plan.impact')


def prepare(invocation, *, selection=None, options=None):
    command = invocation.command.command_id
    flags = {k:v for k,v in (options or dict(invocation.options)).items()
             if k in ('--input','--offset','--limit','--configuration')}
    request = CommandRequest(command, arguments=dict(invocation.arguments), options=flags)
    binding = _command(invocation.registry, request)
    control = describe(invocation.resolved.project_root, command,
                       dict(invocation.arguments), flags, selection)
    return _create_manifest(invocation.registry, binding, tool_build=_runtime_build(),
        source_bindings=dict(project_id=control['project_id'],scope=['project'],model_root_sha256=None),
        inputs=[dict(root_id='control',path='request.json',raw=jcs(control))], units=units(control))


def _next_scan(task, state):
    require(type(state) is dict and type(state.get('complete')) is bool
            and type(state.get('line')) is int and state['line'] >= 0
            and type(state.get('records')) is list, 'plan_work_scan_cursor_invalid')
    if state['complete']:
        return None
    index, window = task['range']['file'], task['range']['window'] + 1
    return dict(key=f'scan:{index}:{window}',phase='scan',range=dict(file=index,window=window))


def _next_window(task,data):
    if task['phase']=='scan':
        return _next_scan(task,data)
    _object(data,('included','pending','current','edge'))
    require(type(data['included']) is list and type(data['pending']) is list
        and all(type(i) is str for i in data['included']+data['pending'])
        and type(data['edge']) is int and data['edge']>=0
        and (data['current'] is None or type(data['current']) is str), 'plan_work_graph_cursor_invalid')
    if data['pending'] or data['current'] is not None:
        window=task['range']['window']+1
        return dict(key=f'context_walk:{window}',phase='context_walk',range=dict(window=window))
    return None


def checked(current):
    value = current.as_dict()
    require(value['command_id'] in COMMANDS and value['command_class'] == 'read_only',
            'plan_work_command_changed')
    rows = current.entries('inputs')
    require(len(rows) == 1 and rows[0]['root_id'] == 'control' and rows[0]['path'] == 'request.json',
            'plan_work_inputs_changed')
    control = parsed(current.objects[rows[0]['sha256']])
    _object(control, ('format_version','command_id','arguments','options','selection','project',
        'root_identity','project_id','configuration_sha256','model_paths','files'))
    require(control['format_version'] == 'plan-read-work-v1'
        and control['command_id'] == value['command_id']
        and value['normalized_arguments'] == {'arguments':control['arguments'],'options':control['options']},
        'plan_work_request_changed')
    require(value['source_bindings'] == dict(project_id=control['project_id'],scope=['project'],model_root_sha256=None),
            'plan_work_source_binding_changed')
    require(type(control['project']) is str and control['project'].startswith('/')
        and type(control['root_identity']) is list and len(control['root_identity']) == 2
        and all(type(n) is str and re.fullmatch(r'0|[1-9][0-9]*', n) is not None
                for n in control['root_identity']), 'plan_work_root_binding_invalid')
    _hash(control['configuration_sha256'])
    paths = []
    for row in control['files']:
        _object(row, ('path','size','signature')); _path(row['path']); paths.append(row['path'])
        signature = row['signature']
        require(type(row['size']) is int and row['size'] >= 0
            and type(signature) is list and len(signature) == 4
            and type(signature[0]) is list and len(signature[0]) == 2
            and all(type(n) is str and re.fullmatch(r'0|[1-9][0-9]*', n) is not None for n in signature[0])
            and signature[1] == str(row['size'])
            and all(type(n) is str and re.fullmatch(r'0|-?[1-9][0-9]*', n) is not None for n in signature[2:]),
            'plan_work_file_binding_invalid')
    require(paths == sorted(set(paths)) and 'specroad.json' in paths, 'plan_work_inventory_invalid')
    require(type(control['model_paths']) is list and control['model_paths']==sorted(set(control['model_paths']))
        and set(control['model_paths']) <= set(paths), 'plan_work_model_inventory_invalid')
    if value['command_id'] == 'plan.context':
        from ..graph._plan_context_request import context_request
        from ..query._plan_context_inputs import _page
        context_request(control['selection'])
        _page(int(control['options'].get('--offset','0')),int(control['options'].get('--limit','100')))
    else:
        require(control['selection'] is None, 'plan_work_selection_changed')
    tasks, done = current.entries('tasks'), current.entries('completed')
    require([e['unit_id'] for e in done] == [t['unit_id'] for t in tasks[:len(done)]],
            'plan_work_nonprefix_progress')
    evidence = {}
    expected = units(control)
    for position, (task, entry) in enumerate(zip(tasks, done)):
        require({k:v for k,v in task.items() if k != 'unit_id'} == expected[position],
                'plan_work_task_changed')
        data = parsed(_bytes(entry['evidence'], current.objects))
        _object(data, ('phase','data'))
        require(data['phase'] == task['phase'] and type(data['data']) is dict,
                'plan_work_evidence_invalid')
        evidence[task['key']] = data['data']
        if task['phase'] == 'capture':
            raw = unb64(data['data']['bytes_base64'])
            require(len(raw) == task['range']['length'] and sha256(raw).hexdigest() == data['data']['sha256'],
                    'plan_work_block_invalid')
        if task['phase'] in ('scan','context_walk'):
            next_unit = _next_window(task, data['data'])
            if next_unit is not None:
                expected.insert(position+1, next_unit)
    require([{k:v for k,v in t.items() if k!='unit_id'} for t in tasks] == expected,
            'plan_work_incomplete_task_plan')
    return control, tasks, done, evidence


def protected_paths(initial):
    control, _, _, _ = checked(initial)
    return (control['project'],)


def _files(control, evidence, *, only=None):
    result = {}
    for index, row in enumerate(control['files']):
        if only is not None and index != only and row['path'] != 'specroad.json':
            continue
        pieces = []
        from ._plan_inputs import BLOCK
        for offset in range(0, max(1,row['size']), BLOCK):
            key = f'capture:{index}:{offset}'
            require(key in evidence, 'plan_work_snapshot_incomplete')
            raw=unb64(evidence[key]['bytes_base64'])
            require(len(raw)==min(BLOCK,row['size']-offset)
                and sha256(raw).hexdigest()==evidence[key]['sha256'],'plan_work_block_invalid')
            pieces.append(raw)
        result[row['path']] = b''.join(pieces)
    return result


def _scan_state(tasks, done, evidence, index):
    states = [evidence[t['key']] for t in tasks[:len(done)]
              if t['phase'] == 'scan' and t['range']['file'] == index]
    return states[-1] if states else None


def _insert(current, task, data, declaration):
    value, objects = current.as_dict(), dict(current.objects)
    tasks, done = current.entries('tasks'), current.entries('completed')
    binding = _task_binding({k:value[k] for k in ('command_id','command_class','normalized_arguments')},
        value['source_bindings'], value['input_manifest_sha256'], {})
    identity = 'UNIT-' + sha256(jcs({'binding':binding,'unit':declaration})).hexdigest()
    tasks.insert(len(done)+1, dict(**declaration,unit_id=identity))
    done.append(dict(unit_id=task['unit_id'],evidence=_put(jcs(dict(phase=task['phase'],data=data)),objects)))
    value['manifests']['tasks'] = _tree('tasks',tasks,objects)
    value['checkpoint_generation'] += 1
    return _partition(value,tasks,done,objects,current._registry,value['tool_build'])


def window_successor(previous, current):
    before, after = checked(previous), checked(current)
    _, tasks, done, _ = before
    require(len(done) < len(tasks) and tasks[len(done)]['phase'] in ('scan','context_walk'), 'plan_work_expansion_invalid')
    task = tasks[len(done)]
    require(len(after[2]) == len(done)+1, 'plan_work_expansion_invalid')
    declaration = _next_window(task, after[3][task['key']])
    require(declaration is not None, 'plan_work_expansion_invalid')
    expected = [{k:v for k,v in t.items() if k!='unit_id'} for t in tasks]
    expected.insert(len(done)+1,declaration)
    require([{k:v for k,v in t.items() if k!='unit_id'} for t in after[1]] == expected,
            'plan_work_expansion_invalid')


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
