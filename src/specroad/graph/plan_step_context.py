"""One selected plan entry and the native records explaining its work."""
from hashlib import sha256

from ..model.canonical import canonical_json_sha256
from ._plan_impact_inventory import _inventory
from ._plan_step_graph import entry_routes
from ._plan_step_selection import select_step
from .plan_progress import progress_for_index
from .projected_records import PLAN_TYPES


def _edge_order(edge):
    return (edge['source_id'], edge['type'], edge.get('relation_id') or '',
            edge.get('plan_id', ''), edge.get('claim_id', ''),
            edge.get('pointer', ''), edge['direction'])


def _node(record, value, paths):
    return dict(id=value['id'], artifact_type=value['artifact_type'], artifact=value,
                source_path=record.path, projection_sha256=sha256(record.source_bytes).hexdigest(),
                carrier_sha256=getattr(record, 'carrier_sha256', None),
                paths=sorted(paths, key=_edge_order))


def step_context(records, step, plan_id, sources, carriers, observe):
    """Return all selected facts on the admitted snapshot with no write authority."""
    values = [r.data for r in records]
    index, adjacent, contexts = _inventory(values, records)
    plans = {i: v for i, v in index.items() if v['artifact_type'] in PLAN_TYPES}
    target = select_step(index, step, plan_id)
    entry = index[target]
    owner = plans[entry['plan_id']]
    progress = progress_for_index(plans, target, values, contexts=contexts)
    work, incoming, reviews = entry_routes(records, index, adjacent, plans, target)

    by_id = {r.identity.id: r for r in records}
    nodes, code, criteria, requirements = [], [], [], []
    groups = {kind: [] for kind in ('requirement', 'task', 'decision', 'risk',
                                    'code_ref', 'verification', 'test', 'evidence')}
    # A claim is local to its declaring plan, which need not own any
    # selected entry. Include that original without traversing its other work.
    included_plans = {edge['plan_id'] for edges in incoming.values() for edge in edges
                      if edge['type'] == 'contribution'}
    for identity in sorted(incoming):
        value, record = index[identity], by_id[identity]
        kind = value['artifact_type']
        if kind in groups:
            groups[kind].append(identity)
        if kind == 'code_ref':
            code.append(observe(record))
        if kind == 'requirement':
            binding, = contexts[identity]
            requirements.append(dict(id=identity, revision=binding.revision,
                context_sha256=binding.context_sha256, artifact_sha256=binding.artifact_sha256))
        if kind in PLAN_TYPES:
            included_plans.add(value.get('plan_id', identity))
        for field in ('acceptance_criteria', 'done_criteria'):
            if value.get(field):
                criteria.append(dict(id=identity, field=field))
        nodes.append(_node(record, value, incoming[identity]))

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
