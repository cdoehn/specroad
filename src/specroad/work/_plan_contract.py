"""Closed passive Plan Work contract: scope, original inputs and exact prefix.

This module validates inert data. It does not evaluate a project, publish a
checkpoint, authorize writes or interpret external executable objects.
"""
import re
from hashlib import sha256
from ..migration.plan_values import unb64
from ..storage.json_syntax import parse_json_object as parsed
from ..qualification.errors import require
from ._data_contract import _object, _hash, _path
from .manifest import _bytes
from ._plan_inputs import units

COMMANDS = ('plan.context','plan.progress','plan.coverage','plan.impact')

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
