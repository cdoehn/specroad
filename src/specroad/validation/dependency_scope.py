"""Undirected reachability for the supplied model, without retaining its edges."""
from ..model.errors import ModelError


class DependencyScope:
    """Track components only while a nonempty proper subset can still expand."""

    def __init__(self, ids, seeds):
        self.ids = ids
        self.seeds = frozenset(seeds)
        # A known full or empty selection needs no component bookkeeping.
        self._parents = {} if 0 < len(self.seeds) < len(ids) else None
        self._sizes = {}

    def _root(self, node):
        parents = self._parents
        while node in parents:
            parent = parents[node]
            if parent in parents:
                parents[node] = parents[parent]
            node = parent
        return node

    def add_edge(self, source, target):
        if source not in self.ids or target not in self.ids:
            raise ModelError("validation_gate_dependency_missing")
        if self._parents is None:
            return
        left, right = self._root(source), self._root(target)
        if left == right:
            return
        if self._sizes.get(left, 1) < self._sizes.get(right, 1):
            left, right = right, left
        self._parents[right] = left
        self._sizes[left] = self._sizes.get(left, 1) + self._sizes.pop(right, 1)

    def add_dependencies(self, subjects, targets):
        if targets is None:
            # One subject adjacent to every ID joins all undirected components.
            if subjects:
                self._parents = None
                self._sizes.clear()
            return
        for source, neighbors in targets.items():
            for target in neighbors:
                self.add_edge(source, target)

    def reached(self):
        if not self.seeds:
            return set()
        if self._parents is None:
            return set(self.ids)
        roots = {self._root(seed) for seed in self.seeds}
        return {node for node in self.ids if self._root(node) in roots}
