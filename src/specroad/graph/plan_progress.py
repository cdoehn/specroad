"""Checkbox progress over owned plan projections, with no Git or mutation."""
from ..model.errors import ModelError
from .plan_sources import projection_records
from .plan_readiness import readiness_for_index
from .plan_bindings import requirement_contexts, binding_reason
from ._plan_progress_counts import summary


def plan_progress(values, target, *, summary_only=False):
    """Observe supplied values only; readiness/review never set stored checkboxes."""
    if (type(values) not in (list, tuple) or any(type(v) is not dict for v in values)
            or type(target) is not str):
        raise ModelError('plan_progress_inputs_required')
    records = projection_records([v for v in values if v.get('artifact_type') in
                                  ('implementation_plan', 'plan_entry')])
    index = {record.identity.id: record.data for record in records}
    return progress_for_index(index, target, values, summary_only=summary_only)


def progress_for_index(index, target, values, *, summary_only=False, contexts=None):
    """Reuse an admitted plan inventory without reading or projecting its carriers again."""
    if target not in index:
        raise ModelError('plan_progress_target_missing')
    result, visited = summary(index, target)
    readiness = readiness_for_index(index, target, distinct_blockers=summary_only)
    if summary_only:
        return dict(format_version='plan-progress-summary-v1', target_id=target,
                    completed_required=result['completed_required'], total_required=result['total_required'],
                    blockers=readiness['blockers'])
    summaries = [summary(index, node)[0] for node in visited]
    result['entries'] = summaries
    result['diagnostics'] = [row for item in summaries for row in item['diagnostics']]
    if contexts is None:
        contexts = requirement_contexts(values)
    reviews = []
    for node in visited:
        for binding in index[node].get('requirement_bindings', []):
            reason = binding_reason(binding, contexts)
            if reason:
                reviews.append(dict(entry_id=node, relation_id=binding['relation_id'],
                    requirement_id=binding['requirement_id'], reason=reason))
    for node, value in index.items():
        for claim in value.get('coverage_claims', []):
            if node != target and not any(ref['entry_id'] in visited for ref in claim['contributors']):
                continue
            reason = binding_reason(claim, contexts)
            if reason:
                reviews.append(dict(plan_id=node, claim_id=claim['claim_id'],
                    requirement_id=claim['requirement_id'], reason=reason))
    return {**result, 'format_version':'plan-progress-v1',
        'readiness':readiness,
        'review_needed':bool(reviews), 'review_reasons':reviews,
        'validation_scope':'supplied_plan_checkbox_progress', 'approval_granted':False,
        'write_authorized':False, 'git_status_evaluated':False}
