"""Apply explicit values to an owned passive projection; no source or writes."""
from ..changes.metadata_values import MetadataError
from .field_values import _MISSING
from .plan_fields import fields


def _target(candidate, pointer, choice):
    if choice['state'] == 'present' and choice.get('domain') != 'json-v1':
        raise MetadataError('merge_metadata_json_target_required')
    replacement = _MISSING if choice['state'] == 'absent' else choice['value']
    if not pointer:
        return fields(replacement)
    if type(candidate) is not dict:
        raise MetadataError('merge_metadata_resolution_path')
    parts = [p.replace('~1','/').replace('~0','~') for p in pointer[1:].split('/')]
    current = candidate
    for part in parts[:-1]:
        if type(current) is not dict or part not in current:
            raise MetadataError('merge_metadata_resolution_path')
        current = current[part]
    if type(current) is not dict:
        raise MetadataError('merge_metadata_resolution_path')
    if replacement is _MISSING:
        current.pop(parts[-1], None)
    else:
        current[parts[-1]] = replacement
    return candidate
