"""Distinct requirement sets shared by all plan-coverage rates."""

def coverage_counts(selected, assignments, paths):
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
    return sets, counts, total
