"""Resolve one entry in the existing, admitted plan-context inventory."""
from ..model.errors import ModelError


def select_step(index, step, plan_id=None):
    """Match identifiers exactly. The plan qualifier narrows a display lookup."""
    if type(step) is not str or not step:
        raise ModelError('plan_context_step_required', pointer='/step')
    if plan_id is not None and (type(plan_id) is not str or plan_id not in index
                                or index[plan_id]['artifact_type'] != 'implementation_plan'):
        raise ModelError('plan_context_plan_required', pointer='/plan_id')
    if step in index:
        entry = index[step]
        if entry['artifact_type'] != 'plan_entry':
            raise ModelError('plan_context_step_wrong_type', pointer='/step')
        if plan_id is not None and entry['plan_id'] != plan_id:
            raise ModelError('plan_context_step_owner_mismatch', pointer='/plan_id')
        return step
    selected = None
    for identity, entry in index.items():
        if entry['artifact_type'] != 'plan_entry' or entry['display_id'] != step:
            continue
        if plan_id is not None and entry['plan_id'] != plan_id:
            continue
        if selected is not None:
            raise ModelError('plan_context_step_ambiguous', pointer='/step')
        selected = identity
    if selected is None:
        raise ModelError('plan_context_step_missing', pointer='/step')
    return selected
