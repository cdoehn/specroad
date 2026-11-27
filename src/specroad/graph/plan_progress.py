"""Checkbox progress over owned plan projections, with no Git or mutation."""
from ..model.canonical import canonical_json_bytes
from ..model.errors import ModelError
from .plan_sources import projection_records
from .plan_readiness import plan_readiness
from .relations import SourceRelations
from .review_context_values import EndpointReviewContext


def requirement_contexts(values):
    """Retain ambiguity instead of silently choosing a duplicate target."""
    grouped = {}
    for value in values:
        if value.get('artifact_type') == 'requirement':
            record = SourceRelations(canonical_json_bytes(value))
            grouped.setdefault(record.identity.id, []).append(EndpointReviewContext(record))
    return grouped


def binding_reason(binding, contexts):
    found = contexts.get(binding['requirement_id'], [])
    if len(found) != 1:
        return 'requirement_missing' if not found else 'requirement_ambiguous'
    current = found[0]
    if (binding['requirement_revision'] != current.revision
            or binding['requirement_context_sha256'] != current.context_sha256):
        return 'requirement_binding_stale'
    return None


def required_at(index, target):
    node = target
    while index[node]['artifact_type'] == 'plan_entry':
        if not index[node].get('required', True):
            return False
        node = index[node]['parent_id']
    return True


def work_points(index, target, *, inherited=True):
    """Count each finest checkbox once; headings and decomposed parents add none."""
    required, optional, visited = [], [], []
    stack = [(target, inherited)]
    while stack:
        node, needed = stack.pop()
        value = index[node]
        needed = needed and value.get('required', True)
        visited.append(node)
        if not value['children'] and value.get('entry_kind') in ('step', 'commit'):
            (required if needed else optional).append(node)
        stack.extend((child, needed) for child in reversed(value['children']))
    return required, optional, visited


def summary(index, target):
    required, optional, visited = work_points(index, target, inherited=required_at(index, target))
    completed = sum(index[node]['implemented'] for node in required)
    stored = index[target].get('implemented')
    derived = completed == len(required) if required else None
    return dict(target_id=target, total_required=len(required), completed_required=completed,
        total_optional=len(optional), completed_optional=sum(index[n]['implemented'] for n in optional),
        required_ids=sorted(required), optional_ids=sorted(optional),
        percent=100 * completed / len(required) if required else None,
        reason=None if required else 'no_required_work', stored_completed=stored,
        derived_completed=derived, diagnostics=([dict(code='SRV203', artifact_id=target,
            stored_completed=stored, derived_completed=derived)]
            if stored is not None and stored != derived else [])), visited


def plan_progress(values, target):
    """Observe supplied values only; readiness/review never set stored checkboxes."""
    if (type(values) not in (list, tuple) or any(type(v) is not dict for v in values)
            or type(target) is not str):
        raise ModelError('plan_progress_inputs_required')
    records = projection_records([v for v in values if v.get('artifact_type') in
                                  ('implementation_plan', 'plan_entry')])
    index = {record.identity.id: record.data for record in records}
    if target not in index:
        raise ModelError('plan_progress_target_missing')
    result, visited = summary(index, target)
    summaries = [summary(index, node)[0] for node in visited]
    result['entries'] = summaries
    result['diagnostics'] = [row for item in summaries for row in item['diagnostics']]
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
        'readiness':plan_readiness(list(index.values()), target),
        'review_needed':bool(reviews), 'review_reasons':reviews,
        'validation_scope':'supplied_plan_checkbox_progress', 'approval_granted':False,
        'write_authorized':False, 'git_status_evaluated':False}
