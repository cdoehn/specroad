"""Finite admitted graph witnesses shared by complete plan impact observations."""
from collections import deque
from copy import deepcopy
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from .projected_records import from_values
from .references import RelationReferences
from .plan_bindings import requirement_contexts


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
