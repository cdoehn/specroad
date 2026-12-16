"""One selected plan entry and the native records explaining its work."""
from collections import deque
from hashlib import sha256

from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from ._plan_dependencies import _references
from ._plan_impact_inventory import _inventory
from ._plan_step_selection import select_step
from .plan_progress import progress_for_index
from .review_status import RelationReviewStatuses

_PLAN = ('implementation_plan', 'plan_entry')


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
            if kind == 'contains' and index[here]['artifact_type'] in _PLAN:
                if forward and here not in work:
                    continue  # Owners explain the entry, not all its siblings.
            elif kind == 'coverage_claim':
                continue  # Follow only explicit contributors, never the entire plan scope.
            elif not forward and (index[there]['artifact_type'] in _PLAN or kind == 'scheduled_for'):
                continue
            elif forward and index[here]['artifact_type'] in _PLAN and here not in work:
                if kind != 'requires_entry' or index[here]['artifact_type'] != 'implementation_plan':
                    continue
            if there not in incoming:
                incoming[there] = []
                pending.append(there)
            incoming[there].append(edge)
    return incoming


def step_context(records, step, plan_id, sources, carriers, observe):
    """Return all selected facts on the admitted snapshot with no write authority."""
    values = [r.data for r in records]
    index, adjacent, contexts = _inventory(values, records)
    plans = {i: v for i, v in index.items() if v['artifact_type'] in _PLAN}
    target = select_step(index, step, plan_id)
    entry = index[target]
    owner = plans[entry['plan_id']]
    progress = progress_for_index(plans, target, values, contexts=contexts)
    _links(index, adjacent)
    work = _work(plans, target)
    incoming = _reachable(index, adjacent, target, work)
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

    by_id = {r.identity.id: r for r in records}
    nodes, code, criteria, requirements = [], [], [], []
    # A claim is local to its declaring plan, which need not own any
    # selected entry. Include that original without traversing its other work.
    included_plans = {edge['plan_id'] for edges in incoming.values() for edge in edges
                      if edge['type'] == 'contribution'}
    for identity in sorted(incoming):
        value, record = index[identity], by_id[identity]
        kind = value['artifact_type']
        if kind == 'code_ref':
            code.append(observe(record))
        if kind == 'requirement':
            binding, = contexts[identity]
            requirements.append(dict(id=identity, revision=binding.revision,
                context_sha256=binding.context_sha256, artifact_sha256=binding.artifact_sha256))
        if kind in _PLAN:
            included_plans.add(value.get('plan_id', identity))
        for field in ('acceptance_criteria', 'done_criteria'):
            if value.get(field):
                criteria.append(dict(id=identity, field=field))
        nodes.append(dict(id=identity, artifact_type=kind, artifact=value,
            source_path=record.path, projection_sha256=sha256(record.source_bytes).hexdigest(),
            carrier_sha256=getattr(record, 'carrier_sha256', None),
            paths=sorted(incoming[identity], key=lambda edge: (
                edge['source_id'], edge['type'], edge.get('relation_id') or '',
                edge.get('plan_id', ''), edge.get('claim_id', ''),
                edge.get('pointer', ''), edge['direction']))))

    def ids(kind):
        return [row['id'] for row in nodes if row['artifact_type'] == kind]

    groups = {kind: ids(kind) for kind in ('requirement', 'task', 'decision', 'risk',
              'code_ref', 'verification', 'test', 'evidence')}
    links = [dict(owner_id=i, **ref) for i in sorted(incoming.keys() & plans.keys())
             if i in work or plans[i]['artifact_type'] == 'implementation_plan'
             for ref in plans[i]['prerequisites']]
    context = dict(plan_id=owner['id'], plan_display_id=owner['display_id'],
        entry_id=target, display_id=entry['display_id'], progress=progress,
        prerequisites=links, requirements=requirements, groups=groups,
        missing_links=sorted(k for k, members in groups.items() if not members),
        criteria=criteria, code_references=code, open_reviews=reviews,
        nodes=nodes, sources=sources, model_sha256=canonical_json_sha256(sources),
        plan_carriers=[c for c in carriers if c['plan_id'] in included_plans],
        complete=True, validation_scope='current_plan_entry_context',
        atomic_snapshot=False, approval_granted=False, write_authorized=False)
    return dict(format_version='plan-step-context-v1', context=context,
                context_sha256=canonical_json_sha256(context))
