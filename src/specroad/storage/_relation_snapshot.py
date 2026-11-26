"""Current source observations and their local byte/membership bindings.

Private storage helpers. Every read fails on observed changes rather than
publishing a partial index. The second scan is not a transaction lock.
"""
from dataclasses import dataclass
from hashlib import sha256

from ..model.errors import ModelError
from ..model.hashes import canonical_json_sha256
from ..model.paths import PathClass
from .project import ProjectSource
from .relations import read_source_relations
from .resource_discovery import current_model_paths


@dataclass(frozen=True)
class RelationSourceBinding:
    project_id: str
    source_root: str
    root_identity: tuple
    configuration_sha256: str
    resources: tuple

    @property
    def sha256(self):
        """Local byte observation binding, deliberately NOT a model root."""
        return canonical_json_sha256({
            "binding_version": 1, "scope": "current_project_artifacts",
            "project_id": self.project_id, "source_root": self.source_root,
            "root_identity": [str(part) for part in self.root_identity],
            "configuration_sha256": self.configuration_sha256,
            "resources": [{"path": path, "sha256": digest} for path, digest in self.resources],
        })


@dataclass(frozen=True)
class _RelationSnapshot:
    binding: RelationSourceBinding
    records: tuple


def _artifact_paths(source):
    # The existing safe enumerator covers configured normative trees. Only
    # artifact records can store these graph edges; profiles/rules are separate.
    return tuple(path for path in current_model_paths(source)
                 if source.classify(path) in (PathClass.ARTIFACT, PathClass.PLAN))


def _require_source(source):
    if not isinstance(source, ProjectSource):
        raise TypeError("A bound ProjectSource is required")
    source.check_current()


def _check_snapshot_current(source, snapshot):
    _require_source(source)
    if (str(source.boundary.root) != snapshot.binding.source_root
            or source.boundary._root_identity != snapshot.binding.root_identity
            or source.configuration.project_id != snapshot.binding.project_id
            or sha256(source.configuration_bytes).hexdigest() != snapshot.binding.configuration_sha256):
        raise ModelError("relation_index_project_mismatch")
    paths = tuple(path for path, _ in snapshot.binding.resources)
    if _artifact_paths(source) != paths:
        raise ModelError("relation_index_membership_changed")
    for path, digest in snapshot.binding.resources:
        raw = (source.read_plan_bytes(path) if source.classify(path) is PathClass.PLAN
               else source.read_normative(path))
        if sha256(raw).hexdigest() != digest:
            raise ModelError("relation_index_source_changed", path=path)
    if _artifact_paths(source) != paths:
        raise ModelError("relation_index_membership_changed")
    source.check_current()


def _capture_sources(source):
    _require_source(source)
    names = _artifact_paths(source)
    from ..graph.plan_sources import records as plan_records, check_references
    records, plans, resources = [], [], []
    for path in names:
        if source.classify(path) is PathClass.PLAN:
            plan = source.read_plan(path)
            plans.append(plan)
            raw = plan.source_bytes
        else:
            record = read_source_relations(source, path)
            records.append(record)
            raw = record.source_bytes
        resources.append((path, sha256(raw).hexdigest()))
    records = tuple(records) + plan_records(tuple(plans))
    check_references(records)
    binding = RelationSourceBinding(
        source.configuration.project_id, str(source.boundary.root),
        source.boundary._root_identity, sha256(source.configuration_bytes).hexdigest(),
        tuple(resources))
    result = _RelationSnapshot(binding, records)
    _check_snapshot_current(source, result)
    return result


