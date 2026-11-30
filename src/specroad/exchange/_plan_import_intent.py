"""Recompile imported bytes with local metadata in the native Plan reducer."""
from ..model.audit import actor as parse_actor, new_artifact_audit
from ..model.audit_values import UtcTimestamp
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..changes.metadata_update import updated_audit_fields
from ..changes.plan_program import AUDIT, values
from ..storage.plan_authoring_edits import render_plan_sources
from .plan_carrier import own_records


def reduce_import(sources, intent, *, actor, planned_at, id_prefix):
    if set(intent) != {'command_id', 'records'} or type(intent['records']) is not list:
        raise ModelError('plan_import_intent_fields')
    actor = parse_actor(actor).as_fields()
    time = UtcTimestamp(planned_at)
    incoming = own_records(intent['records'])
    before = values(sources)
    adopted = {s.path:s for s in sources}
    for source in incoming:
        adopted[source.path] = source
    basis = tuple(adopted[p] for p in sorted(adopted))
    final = values(basis)
    owners = {p.data['id']:s.path for s in sources for p in s.projections}
    for s in incoming:
        for projection in s.projections:
            value = projection.data
            if value['id'] in owners and owners[value['id']] != s.path:
                raise ModelError('plan_import_identity_owner_conflict')
            if value['id'] not in before and value['id_scheme'] != 'random128-v1':
                raise ModelError('plan_import_new_identity_scheme')
    if sum(len(s.projections) for s in basis) != len(final):
        raise ModelError('duplicate_artifact_id')
    for identity, value in final.items():
        old = before.get(identity)
        if old is None:
            if value['maturity'] != 'draft':
                raise ModelError('plan_import_new_maturity')
            value.update(new_artifact_audit(actor=parse_actor(actor), planned_at=time).as_fields())
        else:
            value.update({k:old[k] for k in AUDIT})
            value['maturity'] = old['maturity']
            if jcs(value) != jcs(old):
                from ..changes._lifecycle_policy import _postconditions
                _postconditions(before, final, {identity:[0]}, [], 'plan_edit')
                final[identity].update(updated_audit_fields(old, actor=actor, planned_at=planned_at))
    from ..authoring.plan_operations import _groups
    target = render_plan_sources(basis, _groups(final, [s.projections[0].data['id'] for s in basis]),
                                 id_prefix=id_prefix)
    actual = values(target)
    if actual != final:
        raise ModelError('plan_unrequested_projection_change')
    return target, tuple(v for i,v in actual.items() if before.get(i) != v)
