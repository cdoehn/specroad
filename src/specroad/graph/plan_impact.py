"""Complete finite graph reachability for X.8, without any status writes."""
from collections import deque
from copy import deepcopy
from ..model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from ..model.errors import ModelError
from .projected_records import from_values, PLAN_TYPES
from .references import RelationReferences
from .plan_bindings import requirement_contexts, binding_reason


def incomplete(reason, *, mode, inputs=None):
    return {'plan_impacts': [], 'plan_impact': {'format_version': 'plan-impact-v1',
        'mode': mode, 'complete': False, 'reason': reason, 'inputs': inputs,
        'approval_granted': False, 'write_authorized': False}}


def _binding(context):
    return dict(requirement_id=context.artifact_id, requirement_revision=context.revision,
                requirement_context_sha256=context.context_sha256)


def _bindings(value):
    return [dict(binding_id=b.get('relation_id', b.get('claim_id')), **b)
            for b in value.get('requirement_bindings', []) + value.get('coverage_claims', [])]


def _inventory(values, admitted=None):
    values = deepcopy(list(values))
    ids = [v['id'] for v in values]
    if len(ids) != len(set(ids)):
        raise ModelError('plan_impact_ambiguous_artifact')
    records = from_values(values) if admitted is None else tuple(admitted)
    if admitted is not None:
        from .relations import SourceRelations
        if (any(type(r) is not SourceRelations for r in records)
                or sorted(jcs(r.data) for r in records)!=sorted(jcs(v) for v in values)):
            raise ModelError('plan_impact_record_binding_mismatch')
    references = RelationReferences(records)
    from .plan_sources import check_references
    check_references(records)
    index = {v['id']:v for v in values}
    adjacent = {identity:[] for identity in index}
    for edge in references.relations:
        for source, target, direction in ((edge.source.id, edge.target.id, 'outgoing'),
                                         (edge.target.id, edge.source.id, 'incoming')):
            adjacent[source].append(dict(relation_id=edge.relation.identity.id,
                source_id=source, target_id=target, direction=direction, type=edge.relation.type))
    for value in values:
        for claim in value.get('coverage_claims', []):
            requirement = claim['requirement_id']
            if requirement not in index or index[requirement]['artifact_type'] != 'requirement':
                raise ModelError('plan_requirement_target_missing')
            for source,target,direction in ((value['id'],requirement,'outgoing'),(requirement,value['id'],'incoming')):
                adjacent[source].append(dict(relation_id=None,claim_id=claim['claim_id'],source_id=source,
                    target_id=target,direction=direction,type='coverage_claim'))
    for edges in adjacent.values():
        edges.sort(key=lambda e:(e['relation_id'] or e['claim_id'],e['direction'],e['target_id']))
    return index, adjacent, requirement_contexts(values)


def _paths(adjacent, start):
    paths, pending = {start:[]}, deque([start])
    while pending:
        node = pending.popleft()
        for edge in adjacent.get(node, ()):
            target = edge['target_id']
            if target not in paths:
                paths[target] = paths[node] + [edge]
                pending.append(target)
    return paths


def plan_impacts(after, *, before=None, mode='observed', complete=True, after_records=None, before_records=None):
    """All reachable plan places, with both original graph witnesses.

    No baseline means only stale stored bindings are observable; a reader
    cannot invent the previous bytes of an externally edited requirement.
    """
    if mode not in ('observed','expected','actual') or type(complete) is not bool:
        raise ModelError('plan_impact_mode_required')
    after = deepcopy(list(after))
    before = None if before is None else deepcopy(list(before))
    inputs = dict(before=None if before is None else digest(sorted(before,key=lambda v:v['id'])),
                  after=digest(sorted(after,key=lambda v:v['id'])))
    if not complete:
        return incomplete('plan_inventory_incomplete',mode=mode,inputs=inputs)
    try:
        new, new_graph, contexts = _inventory(after, after_records)
        old, old_graph, prior = (new,new_graph,contexts) if before is None else _inventory(before, before_records)
        stale = {}
        for v in new.values():
            for binding in _bindings(v):
                reason = binding_reason(binding,contexts)
                if reason:
                    stale.setdefault(binding['requirement_id'],[]).append(binding)
        changed = set(stale) if before is None else {i for i in old.keys()|new.keys()
            if (old.get(i,{}).get('artifact_type') == 'requirement' or
                new.get(i,{}).get('artifact_type') == 'requirement') and old.get(i)!=new.get(i)}
        rebound = set()
        if before is not None:
            for i in old.keys()|new.keys():
                if _bindings(old.get(i,{})) != _bindings(new.get(i,{})):
                    rebound.update(b['requirement_id'] for v in (old.get(i,{}),new.get(i,{})) for b in _bindings(v))
            changed.update(rebound)
        rows = []
        for requirement in sorted(changed):
            paths = {'before':_paths(old_graph,requirement), 'after':_paths(new_graph,requirement)}
            old_binding = ([_binding(prior[requirement][0])] if requirement in prior else [])
            old_binding.extend({k:b[k] for k in ('requirement_id','requirement_revision','requirement_context_sha256')}
                for value in old.values() for b in _bindings(value) if b['requirement_id']==requirement)
            if before is None:
                old_binding = [{k:b[k] for k in ('requirement_id','requirement_revision','requirement_context_sha256')}
                               for b in stale.get(requirement,[])]
            old_binding = [v for _,v in sorted({jcs(v):v for v in old_binding}.items())]
            new_binding = _binding(contexts[requirement][0]) if requirement in contexts else None
            for identity in sorted(paths['before'].keys()|paths['after'].keys()):
                value = old.get(identity,new.get(identity))
                if value is None or value.get('artifact_type') not in PLAN_TYPES:
                    continue
                plan_id = value.get('plan_id',identity)
                owner = old.get(plan_id,new.get(plan_id))
                own = {side:[b for b in _bindings(index.get(identity,{})) if b['requirement_id']==requirement]
                       for side,index in (('before',old),('after',new))}
                reasons = []
                if new_binding is None:
                    reasons.append('requirement_missing')
                if before is not None and old.get(requirement)!=new.get(requirement):
                    reasons.append('requirement_changed')
                if requirement in stale:
                    reasons.append('requirement_binding_stale')
                if requirement in rebound:
                    reasons.append('plan_binding_changed')
                rows.append(dict(requirement_id=requirement,plan_id=plan_id,
                    entry_id=None if identity==plan_id else identity,
                    plan_display_id=owner['display_id'],display_id=value['display_id'],title=value['title'],
                    stored_completed=value.get('implemented'),old_bindings=old_binding,new_binding=new_binding,
                    stored_bindings=own,paths=[dict(side=side,edges=p[identity]) for side,p in paths.items() if identity in p],
                    review_needed=bool(reasons),reasons=sorted(set(reasons))))
        return {'plan_impacts':rows,'plan_impact':{'format_version':'plan-impact-v1','mode':mode,
            'complete':True,'reason':None,'inputs':inputs,'comparison_basis':before is not None,
            'approval_granted':False,'write_authorized':False}}
    except ModelError as error:
        return incomplete(error.reason,mode=mode,inputs=inputs)
