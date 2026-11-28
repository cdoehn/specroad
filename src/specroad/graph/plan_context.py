"""Complete planning selection over the same admitted graph as plan impact."""
from collections import deque
from copy import deepcopy
from hashlib import sha256
from ..configurations import resolve_configuration, evaluate_applicability
from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from ..model.identity_values import ArtifactIdentity
from ._plan_impact_inventory import _inventory
from .scope_descriptors import ScopeDescriptor
from .scope_inputs import ScopeSeedInputs
from .scope_seeds import resolve_scope_seeds


def context_request(value):
    allowed = {'format_version','requirement_ids','release_id','configuration_id','context_ids'}
    if (type(value) is not dict or set(value)-allowed
            or value.get('format_version') != 'plan-context-request-v1'):
        raise ModelError('plan_context_request_required')
    owned = dict(format_version='plan-context-request-v1')
    for key in ('requirement_ids','context_ids'):
        items = value.get(key, [])
        if type(items) is not list or any(type(v) is not str for v in items):
            raise ModelError('plan_context_id_list_required', pointer='/'+key)
        owned[key] = sorted(set(items))
    for key in ('release_id','configuration_id'):
        owned[key] = value.get(key)
        if owned[key] is not None and type(owned[key]) is not str:
            raise ModelError('plan_context_identity_required', pointer='/'+key)
    if (not (owned['requirement_ids'] or owned['release_id'] or owned['configuration_id'])
            or owned['requirement_ids'] and owned['release_id'] is not None):
        raise ModelError('plan_context_primary_selection_required')
    return owned


def planning_context(records, configuration, request, sources, carriers):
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
    included = set(starts);pending = deque(sorted(starts))
    while pending:
        identity = pending.popleft()
        for edge in adjacent[identity]:
            target = edge['target_id']
            if target not in included and includes(target):
                included.add(target);pending.append(target)
    # Keep physical Markdown carriers whole, without changing semantic selection.
    plans = {index[i]['plan_id'] if index[i]['artifact_type']=='plan_entry' else i
             for i in included if index[i]['artifact_type'] in ('implementation_plan','plan_entry')}
    carrier_nodes = {i for i,v in index.items() if i in plans or v.get('plan_id') in plans}
    transported = included | carrier_nodes
    nodes = [dict(id=i,artifact_type=index[i]['artifact_type'],
        role='selected_requirement' if i in selected else 'context' if i in included else 'carrier_context',
        artifact=index[i],source_path=by_id[i].path,
        projection_sha256=sha256(by_id[i].source_bytes).hexdigest(),
        carrier_sha256=getattr(by_id[i],'carrier_sha256',None),applicability=decisions[i])
        for i in sorted(transported)]
    edges = [deepcopy(e) for i in sorted(adjacent) for e in adjacent[i]
             if e['direction']=='outgoing' and (i in included or e['target_id'] in included)]
    edges.sort(key=lambda e:(e['source_id'],e['relation_id'] or e['claim_id'],e['target_id']))
    boundaries = [dict(edge=e,target_id=e['target_id'] if e['target_id'] not in included else e['source_id'],
        artifact_type=index[e['target_id'] if e['target_id'] not in included else e['source_id']]['artifact_type'],
        reason='configuration_excluded',applicability=decisions[e['target_id'] if e['target_id'] not in included else e['source_id']],
        source_sha256=sha256(by_id[e['target_id'] if e['target_id'] not in included else e['source_id']].source_bytes).hexdigest())
        for e in edges if e['target_id'] not in included or e['source_id'] not in included]
    result = dict(selection=request,selected_requirement_ids=sorted(selected),
        candidate_ids=sorted(candidates),context_ids=sorted(included),nodes=nodes,relations=edges,
        boundary_references=boundaries,excluded_candidates=[dict(id=i,applicability=decisions[i])
            for i in sorted((candidates | set(request['context_ids']))-starts)],
        configuration=None if effective is None else effective.binding,
        requirements=[dict(id=i,revision=contexts[i][0].revision,
            context_sha256=contexts[i][0].context_sha256,artifact_sha256=contexts[i][0].artifact_sha256)
            for i in sorted(selected)],
        plan_carriers=[deepcopy(c) for c in sorted(carriers,key=lambda c:c['path']) if c['plan_id'] in plans],
        sources=sorted(deepcopy(sources),key=lambda s:s['path']),
        complete=True,validation_scope='complete_current_project_planning_context',
        atomic_snapshot=False,approval_granted=False,write_authorized=False)
    return dict(format_version='plan-context-v1',context=result,
                context_sha256=canonical_json_sha256(result))
