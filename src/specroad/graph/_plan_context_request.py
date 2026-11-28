"""Closed canonical planning selection shared by native read entry points."""
from ..model.errors import ModelError


def context_request(value):
    allowed = {'format_version','requirement_ids','release_id','configuration_id','context_ids'}
    if (type(value) is not dict or set(value)-allowed
            or value.get('format_version') != 'plan-context-request-v1'):
        raise ModelError('plan_context_request_required')
    owned = dict(format_version='plan-context-request-v1')
    for key in ('requirement_ids','context_ids'):
        items = value.get(key, [])
        if type(items) is not list or any(type(v) is not str for v in items):
            raise ModelError('plan_context_id_list_required', pointer='/'+key)
        owned[key] = sorted(set(items))
    for key in ('release_id','configuration_id'):
        owned[key] = value.get(key)
        if owned[key] is not None and type(owned[key]) is not str:
            raise ModelError('plan_context_identity_required', pointer='/'+key)
    if (not (owned['requirement_ids'] or owned['release_id'] or owned['configuration_id'])
            or owned['requirement_ids'] and owned['release_id'] is not None):
        raise ModelError('plan_context_primary_selection_required')
    return owned
