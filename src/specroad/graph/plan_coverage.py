"""Explicit plan assignment and alternative full paths, separate from verification."""
from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..model.errors import ModelError
from ..configurations import resolve_configuration, evaluate_applicability
from .scope_descriptors import ScopeDescriptor
from .relations import SourceRelations
from .plan_sources import projection_records
from .plan_bindings import requirement_contexts, binding_reason
from ._plan_dependencies import _children


def _completed(index, target):
    """An explicitly named contributor uses its required work, including itself."""
    stack, leaves = [target], []
    while stack:
        node = stack.pop(); value = index[node]
        if not value['children'] and value.get('entry_kind') in ('step','commit'):
            leaves.append(value['implemented'])
        stack.extend(_children(index, node))
    return bool(leaves) and all(leaves)


def _selection(index, plan_ids, configuration_id):
    scopes, requested, stored_configurations = [], set(), set()
    for identity in plan_ids:
        value = index.get(identity)
        if value is None or value['artifact_type'] != 'implementation_plan':
            raise ModelError('plan_coverage_plan_missing')
        descriptor = ScopeDescriptor(value['scope'])
        scope = descriptor.data
        if scope['configuration_id'] is not None:
            stored_configurations.add(scope['configuration_id'])
        selector = scope['selector']['base_scope_descriptor'] if scope['scope_kind']=='configuration' else scope
        if selector['scope_kind'] != 'explicit' or selector['selector']['resource_ids']:
            raise ModelError('plan_coverage_explicit_requirements_required')
        requested.update(selector['selector']['artifact_ids'])
        scopes.append(dict(plan_id=identity, descriptor=scope, sha256=descriptor.sha256))
    if configuration_id is not None:
        stored_configurations.add(configuration_id)
    if len(stored_configurations) > 1:
        raise ModelError('plan_coverage_configuration_mismatch')
    return scopes, sorted(requested), next(iter(stored_configurations), None)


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
    assignments, outside, invalid, paths = [], [], [], []
    bound = {(identity, b['requirement_id']):b for identity, value in index.items()
             for b in value.get('requirement_bindings', [])}
    for identity, value in sorted(index.items()):
        if value.get('plan_id') not in plan_ids:
            continue
        for binding in value.get('requirement_bindings', []):
            req = binding['requirement_id']; reason = binding_reason(binding, contexts)
            row = dict(plan_id=value['plan_id'], entry_id=identity, requirement_id=req,
                relation_id=binding['relation_id'], contribution=binding.get('contribution','partial'),
                planning_depth=value['entry_kind'], review_needed=reason is not None, reason=reason,
                stored_completed=value['implemented'], implemented=_completed(index, identity))
            if reason in ('requirement_missing','requirement_ambiguous'):
                invalid.append(row); continue
            if req not in selected:
                outside.append(row); continue
            assignments.append(row)
            if row['contribution'] == 'full':
                paths.append(dict(kind='entry', path_id=binding['relation_id'], plan_id=value['plan_id'],
                    requirement_id=req, contributors=[dict(plan_id=value['plan_id'],entry_id=identity)],
                    current=reason is None, implemented=row['implemented'], reasons=[] if reason is None else [reason]))
    for identity in plan_ids:
        for claim in index[identity]['coverage_claims']:
            req = claim['requirement_id']; reason = binding_reason(claim, contexts)
            contributors = sorted(claim['contributors'], key=lambda row:(row['plan_id'],row['entry_id']))
            row = dict(kind='claim', plan_id=identity, path_id=claim['claim_id'], requirement_id=req,
                       contributors=contributors)
            errors, stale, done = [], [], []
            if reason in ('requirement_missing','requirement_ambiguous'):
                errors.append(reason)
            elif reason:
                stale.append(reason)
            for ref in claim['contributors']:
                entry = index.get(ref['entry_id'])
                contribution = bound.get((ref['entry_id'],req))
                if entry is None or entry.get('plan_id') != ref['plan_id'] or contribution is None:
                    errors.append('claim_contributor_unassigned'); continue
                reason = binding_reason(contribution, contexts)
                if reason:
                    stale.append(reason)
                done.append(_completed(index, ref['entry_id']))
            if errors:
                invalid.append({**row,'reasons':sorted(set(errors))}); continue
            if req not in selected:
                outside.append(row); continue
            known = {(a['entry_id'],a['requirement_id']) for a in assignments}
            for ref in claim['contributors']:
                entry = index[ref['entry_id']]; contribution = bound[(ref['entry_id'],req)]
                if (ref['entry_id'],req) not in known:
                    issue = binding_reason(contribution, contexts)
                    assignments.append(dict(plan_id=ref['plan_id'],entry_id=ref['entry_id'],requirement_id=req,
                        relation_id=contribution['relation_id'],contribution=contribution.get('contribution','partial'),
                        planning_depth=entry['entry_kind'],review_needed=issue is not None,reason=issue,
                        stored_completed=entry['implemented'],implemented=_completed(index,ref['entry_id'])))
                    known.add((ref['entry_id'],req))
            paths.append({**row,'current':not stale,'implemented':all(done), 'reasons':sorted(set(stale))})
    # Stable source order and repeated selectors cannot change the report.
    for rows in (assignments, paths, invalid, outside):
        rows.sort(key=canonical_json_bytes)
    assigned = {row['requirement_id'] for row in assignments}
    declared = {row['requirement_id'] for row in paths}
    current = {row['requirement_id'] for row in paths if row['current']}
    implemented = {row['requirement_id'] for row in paths if row['current'] and row['implemented']}
    review = {row['requirement_id'] for row in assignments if row['review_needed']} | {
        row['requirement_id'] for row in paths if not row['current']}
    overlaps = {req for req in selected if len({(row['plan_id'],row['entry_id']) for row in assignments
                if row['requirement_id']==req}) > 1}
    sets = dict(unassigned=set(selected)-assigned, assigned=assigned, partial_only=assigned-declared,
                declared_full=declared, current_full=current, implemented_full=implemented,
                review_needed=review, overlaps=overlaps)
    counts = {name:len(ids) for name,ids in sets.items()}; total = len(selected)
    result = dict(format_version='plan-coverage-v1', plan_ids=plan_ids, scope_descriptors=scopes,
        configuration=None if effective is None else effective.binding,
        selected_requirements=list(selected.values()), selected_requirement_ids=sorted(selected),
        total_requirements=total, counts=counts, requirement_sets={n:sorted(ids) for n,ids in sets.items()},
        assignment_percent=100*len(assigned)/total if total else None,
        full_planning_percent=100*len(declared)/total if total else None,
        current_full_percent=100*len(current)/total if total else None,
        reason=None if total else 'empty_scope', assignments=assignments, full_paths=paths,
        invalid_scope=invalid_scope, invalid_references=invalid, outside_scope=outside,
        excluded_requirements=excluded, applicability=applicability,
        validation_scope='supplied_explicit_plan_coverage', verification_evaluated=False,
        approval_granted=False, write_authorized=False)
    result['scope_sha256'] = canonical_json_sha256(dict(scopes=scopes, requirements=list(selected.values()),
        configuration=result['configuration']))
    return result
