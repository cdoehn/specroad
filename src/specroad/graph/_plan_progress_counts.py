"""Pure finest-work and inherited-optionality rules for checkbox progress."""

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
