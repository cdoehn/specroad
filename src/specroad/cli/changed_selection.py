"""Pinned Git comparison and current native dependency selections."""
from collections import deque
from ..model.errors import ModelError
from ..model.canonical import canonical_json_sha256
from ..query.comparison_sources import ComparisonSourceSnapshot


def changed_selection(invocation, model, selected):
    options = invocation.options
    requested = options.get('--changed-only', False)
    reference = options.get('--against')
    if requested != (reference is not None):
        from .contracts import CommandUsageError
        raise CommandUsageError('Changed-only requires an explicit Git reference')
    if not requested:
        return selected, None, ()
    before = ComparisonSourceSnapshot(invocation.resolved.project_root,
        kind='git', reference=reference, expected_project_id=model.configuration.project_id)
    after = ComparisonSourceSnapshot(invocation.resolved.project_root,
        expected_project_id=model.configuration.project_id)
    captured = dict(model.source_files)
    if any(captured.get(path) != raw for path, raw in after.resources):
        raise ModelError('changed_selection_source_changed')
    left = {r.identity.id: r.data for r in before.inputs.records}
    right = {r.identity.id: r.data for r in after.inputs.records}
    changed = {i for i, value in right.items() if left.get(i) != value}
    removed = set(left) - set(right)
    # A removed source can affect an incoming or outgoing rule of a surviving
    # artifact. Preserve those neighbors before expanding current dependencies.
    from ..graph.references import RelationReferences
    previous = RelationReferences(before.inputs.records)
    for edge in previous.relations:
        if edge.source.id in removed and edge.target.id in right:
            changed.add(edge.target.id)
        if edge.target.id in removed and edge.source.id in right:
            changed.add(edge.source.id)
    from ..validation._model_checks import _foreign_edges
    for a, b in _foreign_edges(before.inputs.records, previous):
        if a in removed and b in right:
            changed.add(b)
        if b in removed and a in right:
            changed.add(a)
    policy_changed = (before.configuration.data != after.configuration.data
        or before.uncompared_resources != after.uncompared_resources)
    if policy_changed:
        changed.update(right)
    if selected is not None:
        if set(selected) - set(right):
            raise ModelError('validation_selected_id_missing')
        changed.intersection_update(selected)
    observation = dict(format_version='changed-selection-v1',
        git_commit=before.commit_id, before_sha256=before.sha256, after_sha256=after.sha256,
        changed_ids=sorted(changed), removed_ids=sorted(removed),
        policy_changed=policy_changed, selection_complete=True)
    return tuple(sorted(changed)), observation, (before, after)


def lint_dependency_scope(model, selected):
    if selected is None:
        return None
    from ..migration.model_inputs import records
    from ..graph.references import RelationReferences
    from ..validation._model_checks import _foreign_edges
    from ..validation.values import GateContext, GateDependencies
    from ..validation.production import production_gates, profile_applies
    from ..changes._target_materialization import validation_resources
    sources = records(model)
    index = {r.identity.id: r for r in sources}
    if set(selected) - index.keys():
        raise ModelError('core_lint_selected_id_missing')
    references = RelationReferences(sources)
    adjacency = {i: set() for i in index}
    edges = [(e.source.id, e.target.id) for e in references.relations]
    edges.extend(_foreign_edges(sources, references))
    resources = validation_resources(model)
    for gate in production_gates(resources, model.profile):
        if gate.gate_id != 'profile_lint':
            continue
        subjects = tuple(sorted(i for i, r in index.items()
            if profile_applies(model.profile.data, r.data)))
        if not subjects:
            continue
        basis = canonical_json_sha256([r.data for r in sources])
        context = GateContext._create(sources, model.documents, model.profile,
            subjects, gate, 'dependencies', basis)
        observed = gate.dependencies(context)
        if (type(observed) is not GateDependencies or observed.input_sha256 != context.input_sha256
                or set(observed.by_artifact) != set(subjects)):
            raise ModelError('validation_gate_dependencies_unbound_or_incomplete')
        edges.extend((i, target) for i, targets in observed.by_artifact.items() for target in targets)
    for a, b in edges:
        if a not in index or b not in index:
            raise ModelError('validation_gate_dependency_missing')
        adjacency[a].add(b)
        adjacency[b].add(a)
    reached, pending = set(selected), deque(selected)
    while pending:
        for other in adjacency[pending.popleft()] - reached:
            reached.add(other)
            pending.append(other)
    return tuple(sorted(reached))
