"""One native journal successor, retaining every completed Plan unit."""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs
from .manifest import _task_binding, _put, _tree, _partition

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
