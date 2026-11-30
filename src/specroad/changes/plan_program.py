"""Original-byte Plan programs inside the existing ordered Change Plan.

Intermediate native results are passive; only the final, once-stamped sources
belong to the common transaction. No identity allocation or live I/O occurs.
"""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs
from .errors import ChangePlanError

GENERIC = frozenset(('create', 'update', 'transition', 'retire',
    'relation_add', 'relation_remove', 'attachment_add', 'attachment_remove'))
AUDIT = ('revision', 'created_at', 'created_by', 'updated_at', 'updated_by')


def outer_apply(operations):
    return bool(operations) and operations[-1]['op'] == 'proposal_control' and 'apply_check' in operations[-1]


def selected(operations):
    if any(op['op'] not in GENERIC | {'plan_edit'} for op in operations):
        raise ChangePlanError('plan_source_specialist_sequence_required')
    return [op for op in operations if op['op'] == 'plan_edit']


def files(sources):
    return {s.path: s.source_bytes for s in sources}


def values(sources):
    return {p.data['id']: p.data for s in sources for p in s.projections}


def relation_ids(sources):
    from ..graph.plan_sources import records
    return {edge.identity.id for record in records(sources) for edge in record.relations}


def conditions(operations):
    """First observation of each carrier binds its ORIGINAL file or absence."""
    originals = {}
    for op in selected(operations):
        for row in op['sources']:
            originals.setdefault(row['path'], row['before'])
    return [({'kind': 'absent', 'path': path} if raw is None else
        {'kind': 'file', 'path': path, 'expected_byte_sha256':sha256(raw.encode('utf-8')).hexdigest()})
        for path,raw in sorted(originals.items())]


def compile_sources(operations, *, actor, planned_at, id_prefix):
    from .plan_source_operation import sources, recompile
    from ..storage.plan_authoring_edits import render_plan_sources
    from ..authoring.plan_operations import _groups
    from .metadata_update import updated_audit_fields
    plan_ops = selected(operations)
    if not plan_ops:
        raise ChangePlanError('plan_source_inventory_required')
    initial = current = sources(plan_ops[0], 'before')
    original = values(initial)
    seen = set(original)
    seen_relations = relation_ids(initial)
    touched, created = set(), {}
    for op in plan_ops:
        if files(sources(op, 'before')) != files(current):
            raise ChangePlanError('plan_source_inventory_changed')
        previous = values(current)
        prior_relations = relation_ids(current)
        current, _ = recompile(op, actor=actor, planned_at=planned_at, id_prefix=id_prefix)
        final = values(current)
        additions = final.keys() - previous.keys()
        if additions & seen:
            raise ChangePlanError('plan_identity_reserved')
        additions_relations = relation_ids(current) - prior_relations
        if additions_relations & seen_relations:
            raise ChangePlanError('plan_relation_identity_reserved')
        seen_relations.update(additions_relations)
        seen.update(additions)
        created.update({i:final[i] for i in additions})
        touched.update(op['result_ids'])
    final = values(current)
    for identity,value in final.items():
        prior = original.get(identity)
        if prior is None:
            value.update({k:created[identity][k] for k in AUDIT})
        else:
            value.update({k:prior[k] for k in AUDIT})
            value['maturity'] = prior['maturity']
            if jcs(value) != jcs(prior):
                from ._lifecycle_policy import _postconditions
                _postconditions(original, final, {identity:[0]}, [], 'plan_edit')
                final[identity].update(updated_audit_fields(prior,actor=actor,planned_at=planned_at))
    roots = [s.projections[0].data['id'] for s in current]
    basis = current if any(op['intent']['command_id'] == 'plan.import' for op in plan_ops) else initial
    target = render_plan_sources(basis, _groups(final,roots), id_prefix=id_prefix)
    if values(target) != final:
        raise ChangePlanError('plan_unrequested_projection_change')
    return initial,target,sorted(touched & final.keys())


def removed_ids(operations):
    from .plan_source_operation import sources
    rows = [op for op in operations if op['op'] == 'plan_edit']
    if not rows:
        return set()
    observed = set().union(*(values(sources(op,'before')).keys() | values(sources(op,'after')).keys() for op in rows))
    return observed - values(sources(rows[-1],'after')).keys()
