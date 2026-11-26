"""Shared native authoring checks; original behavior preserved."""
from ..model.errors import ModelError
from ..model.canonical import canonical_json_bytes


def _check_command(before, after, operation):
    old = {v['id']: v for v in before.artifacts}
    new = {v['id']: v for v in after.artifacts}
    removed = old.keys() - new.keys()
    # The complete shared reference validator checks all target types. Preserve
    # a complete incoming inventory for callers of a destructive command too.
    impact = []
    from ..migration.model_inputs import records
    for record in records(after):
        if record.identity.id in removed:
            continue
        for edge in record.relations:
            if edge.target in removed:
                impact.append({'source_id': record.identity.id, 'target_id': edge.target,
                               'relation_id': edge.identity.id})
    if impact:
        error = ModelError('plan_remove_open_impact')
        error.impact = sorted(impact, key=canonical_json_bytes)
        raise error
    if operation['intent']['command_id'] != 'plan.entry.check':
        return
    from .plan_operations import _resolve
    selected = _resolve({i:v for i,v in old.items() if v['artifact_type'] in ('implementation_plan','plan_entry')},
        operation['intent']['target'], operation['intent'].get('plan_id'))
    from ..graph.plan_readiness import plan_readiness
    readiness = plan_readiness(list(old.values()), selected)
    if not readiness['ready']:
        error = ModelError('plan_prerequisite_unmet')
        error.readiness = readiness
        raise error
