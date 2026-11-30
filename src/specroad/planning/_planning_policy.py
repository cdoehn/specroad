"""Closed optional plan selection inside the versioned native Release policy."""
from ..model.errors import ModelError


def validate_planning_selection(selected):
    if (type(selected) is not dict or set(selected) != {'plan_ids', 'mode'}
            or selected['mode'] not in ('current_full', 'implemented_full')
            or type(selected['plan_ids']) is not list or not selected['plan_ids']
            or any(type(i) is not str for i in selected['plan_ids'])
            or len(set(selected['plan_ids'])) != len(selected['plan_ids'])):
        raise ModelError('release_planning_policy_invalid')
    from ..model.paths import validate_artifact_address
    for identity in selected['plan_ids']:
        validate_artifact_address('implementation_plan', identity, identity.split('-')[0])
    selected['plan_ids'].sort()
