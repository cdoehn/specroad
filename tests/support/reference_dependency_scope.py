"""Original dense gate discovery and breadth-first traversal, used only as a test oracle."""
from collections import deque
from contextlib import contextmanager
from unittest.mock import patch

from specroad.model.errors import ModelError
from specroad.validation import GateContext, GateDependencies
from specroad.validation import core, dependency_scope


def dense_dependencies(context):
    return context.dependency_result({source: list(context.all_ids) for source in context.subjects})


def dense_targets(context, observed):
    if (type(observed) is not GateDependencies or observed.input_sha256 != context.input_sha256
            or set(observed.by_artifact) != set(context.subjects)):
        raise ModelError("validation_gate_dependencies_unbound_or_incomplete")
    return observed.by_artifact


class ReferenceDependencyScope:
    def __init__(self, ids, seeds):
        self.adjacency = {identity: set() for identity in ids}
        self.seeds = tuple(seeds)

    def add_edge(self, source, target):
        if target not in self.adjacency or source not in self.adjacency:
            raise ModelError("validation_gate_dependency_missing")
        self.adjacency[source].add(target)
        self.adjacency[target].add(source)

    def add_dependencies(self, subjects, targets):
        for source, neighbors in targets.items():
            for target in neighbors:
                self.add_edge(source, target)

    def reached(self):
        pending, visited = deque(self.seeds), set(self.seeds)
        while pending:
            for target in sorted(self.adjacency[pending.popleft()]):
                if target not in visited:
                    visited.add(target)
                    pending.append(target)
        return visited


@contextmanager
def reference_discovery():
    """Swap only scope computation, leaving all CLI and domain checks in place."""
    with (patch.object(core, "DependencyScope", ReferenceDependencyScope),
          patch.object(dependency_scope, "DependencyScope", ReferenceDependencyScope),
          patch.object(GateContext, "all_model_dependencies", dense_dependencies),
          patch.object(GateContext, "dependency_targets", dense_targets)):
        yield
