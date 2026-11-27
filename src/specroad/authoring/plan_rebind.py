"""Explicit bound selection, preserving all unrelated plan and Task data."""
from copy import deepcopy
from ..model.errors import ModelError
from ..graph.plan_bindings import requirement_contexts
from ..graph.plan_impact import _bindings
from .plan_operations import _resolve, require


def _selection(values, intent):
    target = _resolve(values,intent.get('target'),intent.get('plan_id'))
    fields = intent.get('fields')
    require(type(fields) is dict and set(fields)=={'binding_ids','reason'},'plan_rebind_fields_required')
    ids, reason = fields['binding_ids'], fields['reason']
    require(type(ids) is list and bool(ids) and all(type(i) is str and i for i in ids)
        and len(ids)==len(set(ids)) and type(reason) is str and bool(reason.strip()) and '\0' not in reason,
        'plan_rebind_selection_required')
    bindings = _bindings(values[target])
    selected = [b for b in bindings if b['binding_id'] in ids]
    require(len(selected)==len(ids) and len({b['binding_id'] for b in selected})==len(ids),
            'plan_rebind_binding_missing_or_ambiguous')
    return target, sorted(selected,key=lambda b:b['binding_id'])


def targets(values, intent):
    index = {v['id']:v for v in values if v.get('artifact_type') in ('implementation_plan','plan_entry')}
    _, selected = _selection(index,intent)
    contexts = requirement_contexts(values)
    result = []
    for binding in selected:
        found = contexts.get(binding['requirement_id'],[])
        require(len(found)==1,'plan_rebind_requirement_missing_or_ambiguous')
        context = found[0]
        result.append(dict(binding_id=binding['binding_id'],requirement_id=context.artifact_id,
            requirement_revision=context.revision,requirement_context_sha256=context.context_sha256))
    return result


def reduce(values, intent):
    target, selected = _selection(values,intent)
    supplied = intent.get('rebind_targets')
    require(type(supplied) is list and len(supplied)==len(selected),'plan_rebind_native_targets_required')
    for old,new in zip(selected,supplied):
        require(type(new) is dict and set(new)=={'binding_id','requirement_id','requirement_revision','requirement_context_sha256'}
            and new['binding_id']==old['binding_id'] and new['requirement_id']==old['requirement_id'],
            'plan_rebind_target_mismatch')
        require(type(new['requirement_revision']) is int and new['requirement_revision']>0
            and type(new['requirement_context_sha256']) is str and len(new['requirement_context_sha256'])==64
            and all(c in '0123456789abcdef' for c in new['requirement_context_sha256']), 'plan_rebind_target_binding_required')
    wanted = {b['binding_id']:b for b in supplied}
    value = values[target]
    for b in value.get('requirement_bindings',[]) + value.get('coverage_claims',[]):
        key = b.get('relation_id',b.get('claim_id'))
        if key in wanted:
            for field in ('requirement_revision','requirement_context_sha256'):
                b[field] = wanted[key][field]


def audit(operation):
    if operation['intent']['command_id']!='plan.rebind':
        return []
    from ..changes.plan_source_operation import sources
    values = {p.data['id']:p.data for s in sources(operation,'before') for p in s.projections}
    target, selected = _selection(values,operation['intent'])
    return [dict(target=target,binding_id=old['binding_id'],old_binding={k:old[k] for k in
        ('requirement_id','requirement_revision','requirement_context_sha256')},
        new_binding={k:v for k,v in new.items() if k!='binding_id'},reason=operation['intent']['fields']['reason'])
        for old,new in zip(selected,operation['intent']['rebind_targets'])]
