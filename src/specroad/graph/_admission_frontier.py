"""Guarded closure worklist: no seed/dependency bypasses the same admission gate.

This composes the existing deterministic identity frontier. It is an in-memory
graph traversal boundary, not a checkpoint, transaction or test scheduler.
"""
from ..model.errors import ModelError
from ._closure_frontier import IdentityFrontier
from ._scope_applicability import ScopeApplicability
from .scope_admission import require_artifact_admissible, ScopeConfigurationDependencyError


class AdmissionFrontier:
    def __init__(self, descriptor, records, resources, *, origins=None):
        self._origins = origins
        self._current = None
        self._descriptor = descriptor
        self._records = records
        self._resources = resources
        configuration_id = descriptor.data['configuration_id']
        self._applicability = ScopeApplicability(configuration_id, tuple(records.values()))
        self._frontier = IdentityFrontier(())

    def admit(self, target, *, source_id=None, relation_id=None, pointer=''):
        """Validate before de-duplication or scheduling, including repeated edges."""
        if target.kind == 'artifact':
            record = self._records.get(target.identity)
            if record is None:
                raise ModelError('closure_bound_artifact_missing', pointer=pointer)
            require_artifact_admissible(self._descriptor, record.identity,
                                       source_id=source_id, relation_id=relation_id,
                                       pointer=pointer)
            if not self._applicability.includes(record):
                raise ScopeConfigurationDependencyError(source_id=source_id, target_id=target.identity,
                    relation_id=relation_id, pointer=pointer,
                    configuration_id=self._applicability.configuration_id)
        elif target.identity not in self._resources:
            raise ModelError('closure_bound_resource_missing', pointer=pointer)
        # Remember only the first admitted edge. Further admissions must
        # still pass the checks above, including back edges to a seed.
        self._frontier.extend((target,))
        if self._origins is not None and target not in self._origins:
            self._origins[target] = (self._current, relation_id, pointer)

    def __bool__(self):
        return bool(self._frontier)

    def take(self):
        self._current = self._frontier.take()
        return self._current

    @property
    def visited(self):
        return self._frontier.visited

    @property
    def processing_order(self):
        return self._frontier.processing_order
