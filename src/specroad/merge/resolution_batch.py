"""Explicit finite batch of passive audited resolution values."""
from .resolution_values import _bound_plan, _prepare_resolution


def prepare_batch(raw, *, expected_plan_sha256, decisions, actor, resolved_at):
    from ..model.errors import ModelError
    require_batch(decisions)
    plan = _bound_plan(raw, expected_plan_sha256)
    seen = set()
    for decision in decisions:
        if (type(decision) is not dict or set(decision) not in
                ({'conflict_id','take'}, {'conflict_id','value'})
                or type(decision['conflict_id']) is not str or decision['conflict_id'] in seen):
            raise ModelError('merge_resolution_decisions_invalid')
        seen.add(decision['conflict_id'])
        plan = _prepare_resolution(plan.canonical_bytes, expected_plan_sha256=plan.sha256,
            actor=actor, resolved_at=resolved_at, **decision)
    return plan


def require_batch(decisions):
    from ..model.errors import ModelError
    if type(decisions) not in (list, tuple) or not decisions:
        raise ModelError('merge_resolution_decisions_required')
