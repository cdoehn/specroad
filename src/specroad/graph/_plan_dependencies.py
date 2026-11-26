"""Shared explicit prerequisite and required-child traversal, without effects."""

def _children(index, identity):
    return [child for child in index[identity]['children'] if index[child].get('required', True)]


def _references(index, identity):
    value = index[identity]
    owners = [identity]
    if value['artifact_type'] == 'plan_entry':
        owners.append(value['plan_id'])
    return [(owner, ref) for owner in owners for ref in index[owner]['prerequisites']]


def _owner_path(index, node, owner):
    path, relations = [node], []
    while node != owner:
        relations.append(index[node]['parent_relation_id'])
        node = index[node]['parent_id']
        path.append(node)
    return path, relations
