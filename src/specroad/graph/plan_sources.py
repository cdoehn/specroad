"""Adapt owned Markdown projections to the existing source/edge model.

There is one graph. Derived ownership, binding and prerequisite edges keep
their stored relation identities; they are never copied into source metadata.
"""
from ..model.canonical import canonical_json_bytes
from ..model.errors import ModelError
from ..model.plan_inventory import PlanProjectionInventory
from ..storage.plan_markdown import PlanSource
from .relation_values import SourceRelations, Relation
from ._plan_dependencies import _children, _references


def own_sources(sources):
    if type(sources) not in (list, tuple) or any(type(s) is not PlanSource or type(s.path) is not str for s in sources):
        raise ModelError('plan_sources_required')
    if not sources:
        return ()
    from ..validation._inventory import read_plan
    owned = tuple(read_plan(s.source_bytes, path=s.path) for s in sources)
    paths = [s.path for s in owned]
    if len(set(p.casefold() for p in paths)) != len(paths):
        raise ModelError('duplicate_plan_source')
    return tuple(sorted(owned, key=lambda s: s.path))


def _edge(identity, kind, target, **extra):
    return {'relation_id': identity, 'id_scheme': 'random128-v1', 'type': kind,
            'target': target, 'external_identities': [], 'extensions': {}, **extra}


def projection_records(values, paths=None, hashes=None):
    """The same derived edges for owned projections and isolated target folds."""
    paths, hashes = paths or {}, hashes or {}
    if values:
        PlanProjectionInventory(values, id_prefix=values[0]['id'].split('-')[0])
    index = {v['id']: v for v in values}
    _ownership(index)
    result = []
    for position, value in enumerate(values):
        if position % 128 == 0:
            from ..runtime.plan_work import boundary
            boundary('plan_projection')
        record = SourceRelations(canonical_json_bytes(value), path=paths.get(value['id']))
        if any(edge.type in ('contains', 'plans', 'requires_entry') for edge in record.relations):
            raise ModelError('plan_derived_relation_stored_twice', path=record.path)
        derived = []
        for position, child_id in enumerate(value['children']):
            child = index[child_id]
            derived.append(_edge(child['parent_relation_id'], 'contains', child_id, position=position))
        for row in value['prerequisites']:
            derived.append(_edge(row['relation_id'], 'requires_entry', row['entry_id']))
        for row in value.get('requirement_bindings', []):
            derived.append(_edge(row['relation_id'], 'plans', row['requirement_id']))
        object.__setattr__(record, 'relations', record.relations + tuple(Relation(record.identity, row) for row in derived))
        keys = [(edge.type, edge.target) for edge in record.relations]
        if len(keys) != len(set(keys)):
            raise ModelError('duplicate_plan_relation_key', path=record.path)
        object.__setattr__(record, 'validation_scope', 'plan_markdown_projection_and_relations')
        object.__setattr__(record, 'carrier_sha256', hashes.get(value['id']))
        result.append(record)
    return tuple(result)


def records(sources):
    return _owned_records(own_sources(sources))


def _owned_records(sources):
    """Derive records immediately after owning original bytes in this call."""
    values, paths, hashes = [], {}, {}
    for source in sources:
        digest = source.file_sha256
        for projection in source.projections:
            value = projection.data
            values.append(value)
            paths[value['id']] = source.path
            hashes[value['id']] = digest
    return projection_records(values, paths, hashes)


def resource(source, binding):
    from ..model.model_manifest import ManifestResource
    return ManifestResource(binding, {'kind': 'plan_source',
        'id': source.projections[0].data['id'], 'version': 'plan-markdown-v1',
        'path': source.path, 'size': len(source.source_bytes), 'sha256': source.file_sha256,
        'projections': sorted(({'id': p.data['id'], 'sha256': p.sha256}
                              for p in source.projections), key=lambda p: p['id'])})


def check_references(records):
    """Qualified references retain their owner, even with a globally unique ID."""
    index = {r.identity.id: r.data for r in records}
    check_prerequisite_cycles(list(index.values()))
    for identity, value in index.items():
        if value['artifact_type'] not in ('implementation_plan', 'plan_entry'):
            continue
        for ref in [*value['prerequisites'], *(ref for claim in value.get('coverage_claims', [])
                                              for ref in claim['contributors'])]:
            entry = index.get(ref['entry_id'])
            if entry is None or entry.get('plan_id') != ref['plan_id']:
                raise ModelError('plan_qualified_reference_mismatch', pointer='/prerequisites')
        for claim in value.get('coverage_claims', []):
            target = index.get(claim['requirement_id'])
            if target is None or target['artifact_type'] != 'requirement':
                raise ModelError('plan_requirement_target_missing')



def prerequisite_graph(values):
    index = {v['id']: v for v in values if v['artifact_type'] in ('implementation_plan','plan_entry')}
    return {identity: {ref['entry_id'] for _, ref in _references(index, identity)} |
            set(_children(index, identity)) for identity in index}


def check_prerequisite_cycles(values):
    graph = prerequisite_graph(values)
    complete = set()
    for start in sorted(graph):
        stack = [(start, False)]; active = set()
        while stack:
            node, leaving = stack.pop()
            if leaving:
                active.remove(node); complete.add(node); continue
            if node in active:
                raise ModelError('plan_prerequisite_cycle')
            if node in complete:
                continue
            if node not in graph:
                raise ModelError('plan_prerequisite_missing')
            active.add(node); stack.append((node, True))
            stack.extend((child, False) for child in sorted(graph[node], reverse=True))


def _ownership(index):
    """Validate derived ownership also when callers supply isolated projections."""
    parents = {}
    for identity, value in index.items():
        owner = value.get('plan_id', identity)
        if owner not in index or index[owner]['artifact_type'] != 'implementation_plan':
            raise ModelError('plan_owner_missing')
        for child_id in value['children']:
            child = index.get(child_id)
            if (child is None or child['artifact_type'] != 'plan_entry'
                    or child['parent_id'] != identity or child['plan_id'] != owner
                    or child_id in parents):
                raise ModelError('plan_ownership_mismatch')
            parents[child_id] = identity
    roots = {identity:identity for identity,value in index.items() if value['artifact_type'] == 'implementation_plan'}
    for identity, value in index.items():
        if value['artifact_type'] != 'plan_entry':
            continue
        seen = set()
        node = identity
        while node not in roots:
            if node in seen:
                raise ModelError('plan_ownership_cycle')
            seen.add(node)
            if node not in parents:
                raise ModelError('plan_parent_missing')
            node = parents[node]
        owner = roots[node]
        if owner != value['plan_id']:
            raise ModelError('plan_ownership_mismatch')
        roots.update((child,owner) for child in seen)


def bind_carrier_uses(uses, sources):
    """Keep every native carrier and all its projections in one closure unit.

    Callers already own and validate their sources. This is only the shared
    dependency projection, not a new scope resolver or source admission path.
    """
    from .closure_inputs import artifact_node, resource_node
    for source in sources:
        carrier = resource_node(source.path)
        members = {artifact_node(p.data['id']) for p in source.projections}
        uses[carrier] = members
        for member in members:
            uses[member].add(carrier)
