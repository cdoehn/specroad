"""Resolve declared alternatives without changing any stored plan state."""
from ..model.canonical import canonical_json_bytes
from .plan_bindings import binding_reason
from ._plan_coverage_selection import _completed


def collect_paths(index, plan_ids, contexts, selected):
    assignments, outside, invalid, paths = [], [], [], []
    bound = {(identity, b['requirement_id']):b for identity, value in index.items()
             for b in value.get('requirement_bindings', [])}
    for position, (identity, value) in enumerate(sorted(index.items())):
        if position % 128 == 0:
            from ..runtime.plan_work import boundary
            boundary('plan_coverage')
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
    return assignments, outside, invalid, paths
