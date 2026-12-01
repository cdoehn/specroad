"""Complete planning selection over the same admitted graph as plan impact."""
from collections import deque
from copy import deepcopy
from hashlib import sha256
from ..configurations import resolve_configuration, evaluate_applicability
from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from ._plan_impact_inventory import _inventory
from ._plan_context_request import context_request
from .scope_descriptors import ScopeDescriptor
from .scope_inputs import ScopeSeedInputs
from .scope_seeds import resolve_scope_seeds


def prepare_context(records, configuration, request, sources, carriers):
    """Bind all sources, then select; no pagination or I/O can remove a node."""
    request = context_request(request)
    records = tuple(records)
    index, adjacent, contexts = _inventory([r.data for r in records], records)
    by_id = {r.identity.id:r for r in records}
    def require(identity, kind=None):
        if identity not in index or kind is not None and index[identity]['artifact_type'] != kind:
            raise ModelError('plan_context_target_missing_or_wrong_type')
    for identity in request['requirement_ids']: require(identity,'requirement')
    for identity in request['context_ids']: require(identity)
    config_id = request['configuration_id']
    if config_id is not None: require(config_id,'configuration')
    effective = None if config_id is None else resolve_configuration(records,config_id)
    decisions = {identity:evaluate_applicability(record,effective).data for identity,record in by_id.items()}
    def includes(identity):
        return effective is None or decisions[identity]['status'] == 'applicable'
    release = request['release_id']
    if release is not None:
        require(release,'release')
        descriptor = ScopeDescriptor(dict(scope_version='scope-v1',scope_kind='release',
            selector={'release_id':release},configuration_id=None,
            closure_profile='core-closure-v1',boundary_policy='closed'))
        candidates = set(resolve_scope_seeds(descriptor,ScopeSeedInputs(configuration,records)).artifact_ids)
    elif request['requirement_ids']:
        candidates = set(request['requirement_ids'])
    else:
        candidates = {i for i,v in index.items() if v['artifact_type']=='requirement'}
    selected = {i for i in candidates if index[i]['artifact_type']=='requirement' and includes(i)}
    starts = {i for i in candidates | set(request['context_ids']) if includes(i)}
    return dict(request=request,index=index,adjacent=adjacent,decisions=decisions,
        configuration=None if effective is None else effective.binding,
        candidates=sorted(candidates),selected=sorted(selected),starts=sorted(starts),
        by_id={i:dict(path=r.path,sha256=sha256(r.source_bytes).hexdigest(),
            carrier_sha256=getattr(r,'carrier_sha256',None)) for i,r in by_id.items()},
        requirements=[dict(id=i,revision=contexts[i][0].revision,
            context_sha256=contexts[i][0].context_sha256,artifact_sha256=contexts[i][0].artifact_sha256)
            for i in sorted(selected)],sources=deepcopy(sources),carriers=deepcopy(carriers))


def context_window(adjacent, decisions, unrestricted, state, *, max_steps=128):
    """Retain the actual frontier and edge cursor; never restart the closure."""
    if type(max_steps) is not int or max_steps < 1:
        raise ValueError('Positive graph window required')
    included = set(state['included']); pending = deque(state['pending'])
    current, edge_index = state['current'], state['edge']
    steps = 0
    while steps < max_steps and (current is not None or pending):
        if current is None:
            current, edge_index = pending.popleft(), 0
            steps += 1
            if steps >= max_steps:
                break
        edges = adjacent[current]
        if edge_index < len(edges):
            target = edges[edge_index]['target_id']; edge_index += 1; steps += 1
            if target not in included and (unrestricted or decisions[target]['status']=='applicable'):
                included.add(target); pending.append(target)
        else:
            current, edge_index = None, 0
    from ..runtime.plan_work import boundary
    boundary('plan_context_graph')
    return dict(included=sorted(included),pending=list(pending),current=current,edge=edge_index)


def finish_context(prepared, state):
    """Global result construction only after the complete admitted closure."""
    if state['pending'] or state['current'] is not None:
        raise ModelError('plan_context_closure_incomplete')
    request,index,adjacent,decisions,by_id = (prepared[k] for k in
        ('request','index','adjacent','decisions','by_id'))
    candidates,selected,starts = (set(prepared[k]) for k in ('candidates','selected','starts'))
    included = set(state['included']); sources,carriers = prepared['sources'],prepared['carriers']
    # Keep physical Markdown carriers whole, without changing semantic selection.
    plans = {index[i]['plan_id'] if index[i]['artifact_type']=='plan_entry' else i
             for i in included if index[i]['artifact_type'] in ('implementation_plan','plan_entry')}
    carrier_nodes = {i for i,v in index.items() if i in plans or v.get('plan_id') in plans}
    transported = included | carrier_nodes
    nodes = [dict(id=i,artifact_type=index[i]['artifact_type'],
        role='selected_requirement' if i in selected else 'context' if i in included else 'carrier_context',
        artifact=index[i],source_path=by_id[i]['path'],
        projection_sha256=by_id[i]['sha256'],
        carrier_sha256=by_id[i]['carrier_sha256'],applicability=decisions[i])
        for i in sorted(transported)]
    edges = [deepcopy(e) for i in sorted(adjacent) for e in adjacent[i]
             if e['direction']=='outgoing' and (i in included or e['target_id'] in included)]
    edges.sort(key=lambda e:(e['source_id'],e['relation_id'] or e['claim_id'],e['target_id']))
    boundaries = [dict(edge=e,target_id=e['target_id'] if e['target_id'] not in included else e['source_id'],
        artifact_type=index[e['target_id'] if e['target_id'] not in included else e['source_id']]['artifact_type'],
        reason='configuration_excluded',applicability=decisions[e['target_id'] if e['target_id'] not in included else e['source_id']],
        source_sha256=by_id[e['target_id'] if e['target_id'] not in included else e['source_id']]['sha256'])
        for e in edges if e['target_id'] not in included or e['source_id'] not in included]
    result = dict(selection=request,selected_requirement_ids=sorted(selected),
        candidate_ids=sorted(candidates),context_ids=sorted(included),nodes=nodes,relations=edges,
        boundary_references=boundaries,excluded_candidates=[dict(id=i,applicability=decisions[i])
            for i in sorted((candidates | set(request['context_ids']))-starts)],
        configuration=prepared['configuration'],
        requirements=deepcopy(prepared['requirements']),
        plan_carriers=[deepcopy(c) for c in sorted(carriers,key=lambda c:c['path']) if c['plan_id'] in plans],
        sources=sorted(deepcopy(sources),key=lambda s:s['path']),
        complete=True,validation_scope='complete_current_project_planning_context',
        atomic_snapshot=False,approval_granted=False,write_authorized=False)
    return dict(format_version='plan-context-v1',context=result,
                context_sha256=canonical_json_sha256(result))


def planning_context(records, configuration, request, sources, carriers):
    """One-shot and Work share the same complete native graph algorithm."""
    prepared=prepare_context(records,configuration,request,sources,carriers)
    state=dict(included=prepared['starts'],pending=prepared['starts'],current=None,edge=0)
    while state['pending'] or state['current'] is not None:
        state=context_window(prepared['adjacent'],prepared['decisions'],prepared['configuration'] is None,state)
    return finish_context(prepared,state)
