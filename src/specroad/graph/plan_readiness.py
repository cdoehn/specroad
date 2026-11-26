"""Explicit AND readiness from owned plan values, without scheduling or writes.

Checkboxes are observed facts. Required descendants determine parent completion;
optional nodes count when explicitly required. No label ordering adds work.
"""
from ..model.canonical import canonical_json_bytes
from ..model.errors import ModelError
from .plan_sources import projection_records, check_references, prerequisite_graph


def _result(target, blockers, *, invalid=False, stored=None):
    unique = {canonical_json_bytes(row):row for row in blockers}
    rows = [unique[key] for key in sorted(unique)]
    return dict(target_id=target, ready=not rows, blockers=rows, invalid_graph=invalid,
        stored_completed=stored, contradiction=stored is True and bool(rows),
        approval_granted=False, worker_started=False, validation_scope='supplied_plan_prerequisites')


def _children(index, identity):
    return [child for child in index[identity]['children'] if index[child].get('required', True)]


def _references(index, identity):
    value = index[identity]
    owners = [identity]
    if value['artifact_type'] == 'plan_entry':
        owners.append(value['plan_id'])
    return [(owner, ref) for owner in owners for ref in index[owner]['prerequisites']]


def _work(index):
    counts = {}
    for root in sorted(index):
        stack = [(root, False)]
        while stack:
            node, leaving = stack.pop()
            if node in counts:
                continue
            children = _children(index, node)
            if children and not leaving:
                stack.append((node, True))
                stack.extend((child, False) for child in children)
            else:
                value = index[node]
                counts[node] = sum(counts[child] for child in children) if value['children'] else int(
                    value.get('entry_kind') in ('step', 'commit'))
    return counts


def plan_readiness(values, target):
    """Observe a complete supplied plan inventory; errors never yield ready."""
    if type(values) not in (tuple, list) or any(type(v) is not dict for v in values) or type(target) is not str:
        raise ModelError('plan_readiness_inputs_required')
    selected = [v for v in values if v.get('artifact_type') in ('implementation_plan', 'plan_entry')]
    try:
        records = projection_records(selected)
        # Only prerequisites, not requirement coverage, belong to this reader.
        index = {r.identity.id:r.data for r in records}
        invalid = _invalid_graph(index)
        if invalid:
            return _result(target, invalid, invalid=True, stored=index.get(target, {}).get('implemented'))
        if target not in index:
            raise ModelError('plan_readiness_target_missing')
    except ModelError as error:
        return _result(target, [dict(reason=error.reason, artifact_id=target,
            path=[target], relation_ids=[])], invalid=True)
    work = _work(index)
    blockers = []
    stack = [(target, False, [target], [])]
    while stack:
        node, completion, path, relations = stack.pop()
        value = index[node]
        children = _children(index, node)
        if completion:
            reason = ('no_required_work' if not work[node] else
                'not_completed' if not value['children'] and not value.get('implemented') else None)
            if reason:
                blockers.append(dict(reason=reason, artifact_id=node, path=path, relation_ids=relations))
        for child in reversed(children):
            stack.append((child, completion, path+[child], relations+[index[child]['parent_relation_id']]))
        for owner, ref in reversed(_references(index, node)):
            prefix, inherited = _owner_path(index, node, owner)
            stack.append((ref['entry_id'], True, path+prefix[1:]+[ref['entry_id']],
                relations+inherited+[ref['relation_id']]))
    return _result(target, blockers, stored=index[target].get('implemented'))


def _owner_path(index, node, owner):
    path, relations = [node], []
    while node != owner:
        relations.append(index[node]['parent_relation_id'])
        node = index[node]['parent_id']
        path.append(node)
    return path, relations


def _invalid_graph(index):
    """Keep every bad qualified target and explicit cycle witnesses, without recursion."""
    errors = []
    for identity, value in sorted(index.items()):
        for ref in value['prerequisites']:
            target = index.get(ref['entry_id'])
            reason = ('plan_prerequisite_missing' if target is None else
                'plan_qualified_reference_mismatch' if target.get('plan_id') != ref['plan_id'] else None)
            if reason:
                errors.append(dict(reason=reason, artifact_id=ref['entry_id'],
                    path=[identity,ref['entry_id']], relation_ids=[ref['relation_id']],
                    plan_id=ref['plan_id']))
    edges = []
    for identity in sorted(index):
        edges.extend((identity, child, index[child]['parent_relation_id'], [identity,child],
            [index[child]['parent_relation_id']]) for child in _children(index,identity))
        for owner, ref in _references(index, identity):
            path, relations = _owner_path(index,identity,owner)
            edges.append((identity, ref['entry_id'], ref['relation_id'], path+[ref['entry_id']],
                relations+[ref['relation_id']]))
    from ._graph_traversal import _cycle_witness
    while True:
        cycle = _cycle_witness(edges, source_id=lambda e:e[0], target_id=lambda e:e[1], edge_id=lambda e:e[2])
        if cycle is None:
            break
        errors.append(dict(reason='plan_prerequisite_cycle', artifact_id=cycle[0][0],
            path=[cycle[0][0]]+[node for e in cycle for node in e[3][1:]],
            relation_ids=[identity for e in cycle for identity in e[4]]))
        # A witness is sufficient to block this cycle. Retain other components.
        edges = [edge for edge in edges if edge not in cycle]
    return errors
