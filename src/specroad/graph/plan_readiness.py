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
    if type(values) not in (tuple, list) or type(target) is not str:
        raise ModelError('plan_readiness_inputs_required')
    selected = [v for v in values if v.get('artifact_type') in ('implementation_plan', 'plan_entry')]
    try:
        records = projection_records(selected)
        # Only prerequisites, not requirement coverage, belong to this reader.
        index = {r.identity.id:r.data for r in records}
        from .plan_sources import check_prerequisite_cycles
        for identity, value in index.items():
            for ref in value['prerequisites']:
                found = index.get(ref['entry_id'])
                if found is None or found.get('plan_id') != ref['plan_id']:
                    raise ModelError('plan_qualified_reference_mismatch')
        check_prerequisite_cycles(list(index.values()))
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
            prefix = path if owner == node else path+[owner]
            stack.append((ref['entry_id'], True, prefix+[ref['entry_id']], relations+[ref['relation_id']]))
    return _result(target, blockers, stored=index[target].get('implemented'))
