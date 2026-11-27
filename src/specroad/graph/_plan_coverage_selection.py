"""Explicit scope and required contributor work for plan coverage."""
from ..model.errors import ModelError
from .scope_descriptors import ScopeDescriptor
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
