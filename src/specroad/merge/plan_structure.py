"""Pure removal boundaries over the three owned native Plan inventories."""
from ..model.canonical import canonical_json_bytes as jcs
from .plan_fields import fields


def removed_subtrees(values):
    from ..authoring.plan_operations import _subtree
    original, result = values['base'], set()
    for side, other in (('ours', 'theirs'), ('theirs', 'ours')):
        deleted = original.keys() - values[side].keys()
        for identifier in sorted(deleted):
            if original[identifier].get('parent_id') in deleted or identifier not in values[other]:
                continue
            before = _subtree(original, identifier)
            after = _subtree(values[other], identifier)
            old = {i: fields(original[i]) for i in before}
            new = {i: fields(values[other][i]) for i in after}
            if jcs(old) != jcs(new):
                result.update(i for i in before if i in values[other])
    return result
