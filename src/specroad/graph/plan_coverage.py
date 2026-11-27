"""Explicit plan assignment and alternative full paths, separate from verification."""
from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..model.errors import ModelError
from ..configurations import resolve_configuration, evaluate_applicability
from .relations import SourceRelations
from .plan_sources import projection_records
from .plan_bindings import requirement_contexts
from ._plan_coverage_selection import _selection
from ._plan_coverage_paths import collect_paths
from ._plan_coverage_counts import coverage_counts


def plan_coverage(values, plan_ids, *, configuration_id=None):
    """Count distinct requirements from explicit stored scopes, never new arrivals."""
    if (type(values) not in (list, tuple) or any(type(v) is not dict for v in values)
            or type(plan_ids) not in (list, tuple) or any(type(v) is not str for v in plan_ids)
            or configuration_id is not None and type(configuration_id) is not str):
        raise ModelError('plan_coverage_inputs_required')
    plan_ids = sorted(set(plan_ids))
    plans = projection_records([v for v in values if v.get('artifact_type') in
                                ('implementation_plan','plan_entry')])
    index = {r.identity.id:r.data for r in plans}
    scopes, requested, configuration_id = _selection(index, plan_ids, configuration_id)
    other = [SourceRelations(canonical_json_bytes(v)) for v in values if v.get('artifact_type') not in
             ('implementation_plan','plan_entry')]
    effective = None if configuration_id is None else resolve_configuration(other, configuration_id)
    contexts = requirement_contexts(values)
    req_records = {}
    for record in other:
        if record.identity.artifact_type == 'requirement' and len(contexts[record.identity.id]) == 1:
            req_records[record.identity.id] = record
    selected, invalid_scope, excluded, applicability = {}, [], [], []
    for identity in requested:
        if identity not in req_records:
            invalid_scope.append(dict(requirement_id=identity, reason='requirement_ambiguous'
                if len(contexts.get(identity, [])) > 1 else 'requirement_missing_or_wrong_type'))
            continue
        decision = evaluate_applicability(req_records[identity], effective)
        applicability.append(decision.data)
        if decision.status == 'excluded':
            excluded.append(identity); continue
        context = contexts[identity][0]
        selected[identity] = dict(requirement_id=identity, revision=context.revision,
            context_sha256=context.context_sha256, artifact_sha256=context.artifact_sha256)
    assignments, outside, invalid, paths = collect_paths(index, plan_ids, contexts, selected)
    sets, counts, total = coverage_counts(selected, assignments, paths)
    result = dict(format_version='plan-coverage-v1', plan_ids=plan_ids, scope_descriptors=scopes,
        configuration=None if effective is None else effective.binding,
        selected_requirements=list(selected.values()), selected_requirement_ids=sorted(selected),
        total_requirements=total, counts=counts, requirement_sets={n:sorted(ids) for n,ids in sets.items()},
        assignment_percent=100*counts['assigned']/total if total else None,
        full_planning_percent=100*counts['declared_full']/total if total else None,
        current_full_percent=100*counts['current_full']/total if total else None,
        reason=None if total else 'empty_scope', assignments=assignments, full_paths=paths,
        invalid_scope=invalid_scope, invalid_references=invalid, outside_scope=outside,
        excluded_requirements=excluded, applicability=applicability,
        validation_scope='supplied_explicit_plan_coverage', verification_evaluated=False,
        approval_granted=False, write_authorized=False)
    result['scope_sha256'] = canonical_json_sha256(dict(scopes=scopes, requirements=list(selected.values()),
        configuration=result['configuration']))
    return result
