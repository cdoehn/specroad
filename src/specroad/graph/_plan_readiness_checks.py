"""Pure completion and invalid-graph witnesses used by readiness observation."""
from ._plan_dependencies import _children, _references, _owner_path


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
