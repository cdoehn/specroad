"""Pure Proposal quorum policy, shared by history and new decisions; no UI."""
from .values import require


def approvals(findings, actor_type='human'):
    selected = {}
    for row in findings:
        kind = row.get('actor_type', 'human' if row['human'] else None)
        if not row['binding_current'] or kind != actor_type or not row.get('eligible', True):
            continue
        key = row['actor_id']
        if row['decision'] in ('rejected', 'withdrawn'):
            selected.pop(key, None)
        elif row['decision'] == 'approved':
            selected[key] = row['decision_current']
    return selected


def effective_actors(findings, actor_type='human'):
    return sorted(actor for actor, current in approvals(findings, actor_type).items() if current)


def decision_state(status, decision):
    allowed = ('in_review',) if decision == 'approved' else (
        ('in_review', 'approved') if decision == 'withdrawn' else ('draft', 'in_review', 'approved'))
    require(status in allowed, 'proposal_review_state_invalid')


def review_outcome(history, actor, decision):
    """Count a verified identity once per actor type and retain the human floor."""
    from .review_policy import quorum_met
    findings = history['reviews']
    kind, identity = actor['actor_type'], actor['actor_id']
    humans = set(effective_actors(findings))
    agents = set(effective_actors(findings, 'ai'))
    selected = humans if kind == 'human' else agents
    if decision == 'approved':
        selected.add(identity)
        status = 'approved' if quorum_met(len(humans), len(agents), history['minimum_human_approvals']) else 'in_review'
    else:
        if decision == 'withdrawn':
            require(identity in approvals(findings, kind), 'proposal_own_approval_required', exit_code=7)
        selected.discard(identity)
        status = 'in_review' if decision == 'withdrawn' and history['observed_status'] == 'in_review' else 'rejected'
    return status, len(humans), len(agents)
