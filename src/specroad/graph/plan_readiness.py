"""Explicit AND readiness from owned plan values, without scheduling or writes.

Checkboxes are observed facts. Required descendants determine parent completion;
optional nodes count when explicitly required. No label ordering adds work.
"""
from ..model.canonical import canonical_json_bytes
from ..model.errors import ModelError
from .plan_sources import projection_records
from ._plan_dependencies import _children, _references, _owner_path
from ._plan_readiness_checks import _work, _invalid_graph


def _result(target, blockers, *, invalid=False, stored=None, distinct_blockers=False):
    if distinct_blockers:
        keys = sorted({(row['artifact_id'], row['reason']) for row in blockers})
        rows = [dict(artifact_id=identity, reason=reason) for identity, reason in keys]
    else:
        unique = {canonical_json_bytes(row):row for row in blockers}
        rows = [unique[key] for key in sorted(unique)]
    return dict(target_id=target, ready=not rows, blockers=rows, invalid_graph=invalid,
        stored_completed=stored, contradiction=stored is True and bool(rows),
        approval_granted=False, worker_started=False, validation_scope='supplied_plan_prerequisites')


def plan_readiness(values, target, *, distinct_blockers=False):
    """Observe a complete supplied plan inventory; errors never yield ready."""
    if type(values) not in (tuple, list) or any(type(v) is not dict for v in values) or type(target) is not str:
        raise ModelError('plan_readiness_inputs_required')
    selected = [v for v in values if v.get('artifact_type') in ('implementation_plan', 'plan_entry')]
    try:
        records = projection_records(selected)
        index = {record.identity.id: record.data for record in records}
        return readiness_for_index(index, target, distinct_blockers=distinct_blockers)
    except ModelError as error:
        return _result(target, [dict(reason=error.reason, artifact_id=target,
            path=[target], relation_ids=[])], invalid=True, distinct_blockers=distinct_blockers)


def readiness_for_index(index, target, *, distinct_blockers=False):
    """Evaluate prerequisites on the same validated plan records used for progress."""
    invalid = _invalid_graph(index)
    if invalid:
        return _result(target, invalid, invalid=True, stored=index.get(target, {}).get('implemented'),
                       distinct_blockers=distinct_blockers)
    if target not in index:
        raise ModelError('plan_readiness_target_missing')
    work = _work(index)
    blockers = []
    visited = set()
    stack = [(target, False, [target], [])]
    while stack:
        node, completion, path, relations = stack.pop()
        if distinct_blockers:
            # Descendants may also be reached as explicit completion requirements.
            state = (node, completion)
            if state in visited:
                continue
            visited.add(state)
        value = index[node]
        children = _children(index, node)
        if completion:
            reason = ('no_required_work' if not work[node] else
                'not_completed' if not value['children'] and not value.get('implemented') else None)
            if reason:
                blockers.append(dict(reason=reason, artifact_id=node, path=path, relation_ids=relations))
        if distinct_blockers:
            # No path witnesses are part of the compact contract.
            stack.extend((child, completion, (), ()) for child in children)
            stack.extend((ref['entry_id'], True, (), ()) for _, ref in _references(index, node))
            continue
        for child in reversed(children):
            stack.append((child, completion, path+[child], relations+[index[child]['parent_relation_id']]))
        for owner, ref in reversed(_references(index, node)):
            prefix, inherited = _owner_path(index, node, owner)
            stack.append((ref['entry_id'], True, path+prefix[1:]+[ref['entry_id']],
                relations+inherited+[ref['relation_id']]))
    return _result(target, blockers, stored=index[target].get('implemented'),
                   distinct_blockers=distinct_blockers)
