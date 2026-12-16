"""Traversal over plan, artifact and field links of a selected entry."""
from collections import deque

from ..model.errors import ModelError
from ._plan_dependencies import _references
from .projected_records import PLAN_TYPES
from .review_status import RelationReviewStatuses


def _work(index, target):
    """Visit descendants and explicit prerequisites, including inherited ones."""
    pending = [target]
    seen = set()
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(index[node]['children'])
            pending.extend(ref['entry_id'] for _, ref in _references(index, node))
    return seen


def _links(index, adjacent):
    # Subject and slot links are fields, not relation IDs. Never invent IDs.
    from ..validation._model_checks import _declared_targets
    for identity, value in index.items():
        kind = value['artifact_type']
        if kind in ('verification', 'evidence'):
            for target, pointer, expected in _declared_targets(value):
                if not pointer.startswith(('/subjects/', '/evidence_slots/', '/run_context/')):
                    continue
                if target not in index or expected and index[target]['artifact_type'] != expected:
                    raise ModelError('plan_context_target_missing_or_wrong_type', pointer=pointer)
                for left, right, direction in ((identity, target, 'outgoing'), (target, identity, 'incoming')):
                    adjacent[left].append(dict(source_id=left, target_id=right, direction=direction,
                        type='field', pointer=pointer, relation_id=None))
        for claim in value.get('coverage_claims', ()):
            for ref in claim['contributors']:
                node = ref['entry_id']
                adjacent[node].append(dict(source_id=node, target_id=claim['requirement_id'],
                    direction='outgoing', type='contribution', relation_id=None,
                    plan_id=identity, claim_id=claim['claim_id']))


def _reachable(index, adjacent, target, work):
    """Keep the incoming arc of every route, even when its endpoint was seen.

    A route can share its entire prefix with other routes. Flattening paths
    would grow exponentially on diamonds and fail on cyclic reference graphs.
    """
    incoming = {target: []}
    pending = deque([target])
    while pending:
        here = pending.popleft()
        for edge in adjacent[here]:
            there = edge['target_id']
            forward = edge['direction'] == 'outgoing'
            kind = edge['type']
            if kind == 'contains' and index[here]['artifact_type'] in PLAN_TYPES:
                if forward and here not in work:
                    continue  # Owners explain the entry, not all its siblings.
            elif kind == 'coverage_claim':
                continue  # Follow only explicit contributors, never the entire plan scope.
            elif not forward and (index[there]['artifact_type'] in PLAN_TYPES or kind == 'scheduled_for'):
                continue
            elif forward and index[here]['artifact_type'] in PLAN_TYPES and here not in work:
                if kind != 'requires_entry' or index[here]['artifact_type'] != 'implementation_plan':
                    continue
            if there not in incoming:
                incoming[there] = []
                pending.append(there)
            incoming[there].append(edge)
    return incoming


def _attach_reviews(records, incoming):
    """Include review history as evidence without expanding the selected work."""
    used = {edge['relation_id'] for edges in incoming.values() for edge in edges
            if edge['relation_id'] is not None}
    reviews = []
    for review in RelationReviewStatuses(records).statuses:
        if review.relation_id not in used:
            continue
        if review.status != 'current':
            reviews.append(review.as_fields())
        for identity in review.historical_review_ids:
            incoming.setdefault(identity, []).append(dict(source_id=review.source_id,
                target_id=identity, type='review', direction='incoming',
                relation_id=review.relation_id, pointer='/relation_id'))
    return reviews


def entry_routes(records, index, adjacent, plans, target):
    """Enrich this query's private adjacency and retain every incoming route."""
    _links(index, adjacent)
    work = _work(plans, target)
    incoming = _reachable(index, adjacent, target, work)
    reviews = _attach_reviews(records, incoming)
    return work, incoming, reviews
