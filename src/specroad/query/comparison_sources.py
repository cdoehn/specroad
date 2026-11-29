"""Owned local/Git/Baseline/bundle comparisons; no full model or approval claim."""
from dataclasses import dataclass
from hashlib import sha256
from types import MappingProxyType
from typing import Callable

from ..graph.comparison_values import ComparisonInputs
from ..graph.relations import SourceRelations
from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..model.configuration import ProjectConfiguration
from ..model.domain_schemas import validate_domain_fields
from ..model.errors import ModelError
from ..model.paths import CURRENT_JSON_CLASSES, PathClass, artifact_path, classify_path
from ..model.record_contracts import RECORD_TYPES
from ..model.record_schemas import validate_record_fields
from ..runtime.preflight import require_project_read_preflight
from ..security import SafetyViolation
from ..storage.json_reader import JsonResource, configuration_schema
from ..storage.json_syntax import parse_json_object
from ..storage.preflight_metadata import MetadataPhases
from ..storage.project import ProjectSource
from ..storage.resource_discovery import current_model_paths
from .git_source import GitObjectSource
from .semantic_diff import compare_semantic
from .baseline_source import baseline_source
from .bundle_source import bundle_source
from ._comparison_capture import SourceCapture


def _git_json_paths(source, configuration, *, include_plan_sources=False):
    """Discover configured carriers in the pinned tree; Plan consumers opt in."""
    classes = (*CURRENT_JSON_CLASSES, PathClass.PLAN) if include_plan_sources else CURRENT_JSON_CLASSES
    entries = source._entries
    children = {}
    for path in entries:
        parent, _, name = path.rpartition('/')
        children.setdefault(parent, []).append((name, path))

    def inspect(path):
        parts = path.split('/')
        for index in range(1, len(parts) + 1):
            current = '/'.join(parts[:index])
            entry = entries.get(current)
            if entry is None:
                return None
            mode, kind, _ = entry
            directory = (mode, kind) == (b'040000', b'tree')
            if (not directory and (mode, kind) not in
                    {(b'100644', b'blob'), (b'100755', b'blob')}) or (index < len(parts) and not directory):
                raise SafetyViolation('Comparison source path is not safely traversable')
            if directory and current + '/specroad.json' in entries:
                raise SafetyViolation('Nested project roots cannot be combined')
        return directory

    pending = [path for path in configuration.managed_paths
               if path.split('/')[0] in {'spec', 'profiles', 'rules', 'mappings'}]
    seen, paths = set(), {'specroad.json'}
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        directory = inspect(path)
        category = classify_path(path, configuration)
        if directory is None:
            if category in classes:
                raise ModelError('git_path_missing', path=path)
            continue
        if not directory:
            if category not in classes:
                raise ModelError('unclassified_normative_resource', path=path)
            paths.add(path)
            continue
        rows = children.get(path, ())
        if len({name.casefold() for name, _ in rows}) != len(rows):
            raise SafetyViolation('Portable directory names collide')
        for _, child in rows:
            if inspect(child):
                pending.append(child)
            elif include_plan_sources and child.startswith('spec/implementation-plans/'):
                if classify_path(child, configuration) is not PathClass.PLAN:
                    raise ModelError('unclassified_normative_resource', path=child)
                paths.add(child)
            elif child.endswith('.json'):
                if classify_path(child, configuration) not in CURRENT_JSON_CLASSES:
                    raise ModelError('unclassified_normative_json', path=child)
                paths.add(child)
    if len({path.casefold() for path in paths}) != len(paths):
        raise ModelError('resource_path_collision')
    return tuple(sorted(paths))


def _local_source(root, reference, expected_project_id):
    if reference is not None:
        raise ModelError('comparison_reference_not_allowed')
    source = ProjectSource(root, expected_project_id=expected_project_id)
    require_project_read_preflight(source.boundary, source.configuration_bytes, MetadataPhases())
    configuration = source.configuration
    names = current_model_paths(source)
    def read(path):
        return source.read_plan_bytes(path) if source.classify(path) is PathClass.PLAN else source.read_normative(path)
    resources = tuple((path, read(path)) for path in names)

    def finish():
        require_project_read_preflight(source.boundary, source.configuration_bytes, MetadataPhases())
        if current_model_paths(source) != names:
            raise ModelError('comparison_source_membership_changed')
        for path, raw in resources:
            if read(path) != raw:
                raise ModelError('comparison_source_changed', path=path)
        if current_model_paths(source) != names:
            raise ModelError('comparison_source_membership_changed')
        source.check_current()
        # A transaction can appear during the final byte/membership reads.
        # Observe operational state again before publishing owned inputs.
        # This remains an observation, never an atomic lock or write permit.
        require_project_read_preflight(source.boundary, source.configuration_bytes, MetadataPhases())

    return SourceCapture(configuration, resources, str(source.boundary.root), check=finish)


def _git_source(root, reference, expected_project_id):
    source = GitObjectSource(root, reference)
    raw = source.read_bytes('specroad.json')
    configuration = ProjectConfiguration(JsonResource(raw, configuration_schema(), path='specroad.json').data)
    if expected_project_id is not None and configuration.project_id != expected_project_id:
        raise ModelError('project_identity_mismatch')
    names = _git_json_paths(source, configuration, include_plan_sources=True)
    resources = tuple((path, raw if path == 'specroad.json' else source.read_bytes(path)) for path in names)
    return SourceCapture(configuration, resources, str(source.root), commit_id=source.commit_id)


_SOURCE_READERS = MappingProxyType({
    'local': _local_source, 'git': _git_source,
    'baseline': baseline_source, 'bundle': bundle_source,
})


@dataclass(frozen=True, init=False)
class ComparisonSourceSnapshot:
    """Owned bytes observed once; neither a live reader nor an atomic snapshot.

    Local projects must pass read preflight and observed-byte rechecks. Git
    sources use only the selected commit, never current working-tree resources.
    Other normative JSON is bound but its semantics belong to later adapters.
    """
    kind: str
    source_root: str
    commit_id: str | None
    configuration: ProjectConfiguration
    inputs: ComparisonInputs
    resources: tuple
    _source_evidence_key: str | None
    _source_evidence: bytes | None
    _source_recheck: Callable[[], bytes | None] | None

    def __init__(self, root, *, kind='local', reference=None, expected_project_id=None,
                 allow_partial=False):
        if type(kind) is not str or kind not in _SOURCE_READERS:
            raise ModelError('comparison_source_kind_invalid')
        if _SOURCE_READERS[kind] is None:
            raise ModelError('comparison_source_unavailable')
        if expected_project_id is not None and (type(expected_project_id) is not str
                or not expected_project_id.strip() or '\0' in expected_project_id):
            raise ModelError('comparison_project_required')
        if expected_project_id is not None:
            canonical_json_bytes(expected_project_id)
        partial = None
        if allow_partial and kind == 'local':
            from ..bundles._partial_read import partial_read_snapshot
            partial = partial_read_snapshot(root)
        if partial is None:
            capture = _SOURCE_READERS[kind](root, reference, expected_project_id)
        else:
            if reference is not None:
                raise ModelError('comparison_reference_not_allowed')
            configuration = partial.configuration
            if expected_project_id is not None and configuration.project_id != expected_project_id:
                raise ModelError('project_identity_mismatch')
            # Proof/configuration context is bound separately, never a compared artifact.
            resources = tuple(sorted((('specroad.json', partial.configuration_bytes),
                *((r.path, r.source_bytes) for r in partial.records),
                *((d.path, d.content) for d in partial.payload_model.resource_files))))
            capture = SourceCapture(configuration, resources, str(partial.boundary.root),
                                    check=partial.verify_current)
        configuration, resources = capture.configuration, capture.resources
        records = []
        for path, raw in resources:
            if classify_path(path, configuration) is not PathClass.ARTIFACT:
                continue
            record = SourceRelations(raw, path=path)
            value = record.data
            if artifact_path(value['artifact_type'], value['id'], configuration.id_prefix) != path:
                raise ModelError('artifact_path_identity_mismatch', path=path)
            validate = validate_record_fields if value['artifact_type'] in RECORD_TYPES else validate_domain_fields
            try:
                validate(value)
            except ModelError as error:
                error.path = path
                raise
            records.append(record)
        from ..storage.plan_markdown import parse_plan
        from ..graph.plan_sources import records as plan_records
        from ..model.versions import PLAN_SCHEMA_VERSION
        plans = [parse_plan(raw, path=path, id_prefix=configuration.id_prefix) for path, raw in resources
                 if classify_path(path, configuration) is PathClass.PLAN]
        if plans and configuration.data['schema_version'] != PLAN_SCHEMA_VERSION:
            raise ModelError('plan_project_migration_required')
        records.extend(plan_records(plans))
        inputs = ComparisonInputs(configuration.project_id, records)
        evidence = capture.finish()
        for key, value in (('kind', kind), ('source_root', capture.source_root), ('commit_id', capture.commit_id),
                           ('configuration', configuration), ('inputs', inputs), ('resources', resources),
                           ('_source_evidence_key', capture.evidence_key), ('_source_evidence', evidence),
                           ('_source_recheck', capture.check if capture.recheck_before_result else None),
                           ('partial', partial)):
            object.__setattr__(self, key, value)

    def verify_before_result(self):
        """Observe retained source bytes at the caller's existing final boundary."""
        if self._source_recheck is not None:
            self._source_recheck()

    @property
    def uncompared_resources(self):
        # A verified Baseline's content-addressed archives are already represented
        # by the stored Baseline artifact fields checked by the shared diff. New
        # historical Baselines may add these bytes without inventing resource
        # semantics or blocking the ordinary added-artifact comparison.
        represented = {PathClass.CONFIGURATION, PathClass.ARTIFACT, PathClass.PLAN}
        if self.kind == 'baseline':
            represented.add(PathClass.ARCHIVE_OBJECT)
        return tuple((path, raw) for path, raw in self.resources
                     if classify_path(path, self.configuration) not in represented)

    @property
    def binding(self):
        """Local provenance and raw bytes, explicitly not a SpecRoad model root."""
        return {'binding_version': 'comparison-source-v1', 'kind': self.kind,
                'source_root': self.source_root, 'commit_id': self.commit_id,
                'project_id': self.configuration.project_id,
                'resources': [{'path': path, 'sha256': sha256(raw).hexdigest()} for path, raw in self.resources],
                'comparison_scope': ('project_configuration_and_artifacts' if self.partial is None
                                     else 'partial_bundle_artifacts'),
                **({} if self.partial is None else {'partial': self.partial.details,
                    'partial_observation_sha256': self.partial.observation_sha256}),
                'uncompared_resources': [path for path, _ in self.uncompared_resources],
                'atomic_snapshot': False, 'full_semantic_validation': False,
                'approval_granted': False, 'write_authorized': False,
                **({self._source_evidence_key: parse_json_object(self._source_evidence)}
                   if self._source_evidence_key is not None and self._source_evidence is not None else {})}

    @property
    def sha256(self):
        return canonical_json_sha256(self.binding)


def compare_sources(before, after, *, timing_bounds=None,
                    before_configuration_id=None, after_configuration_id=None,
                    before_currentness=None, after_currentness=None):
    """Compare captured data with exactly the existing semantic-diff contract."""
    if type(before) is not ComparisonSourceSnapshot or type(after) is not ComparisonSourceSnapshot:
        raise ModelError('comparison_source_snapshot_required')
    if (before.configuration.project_id != after.configuration.project_id
            or before.configuration.id_prefix != after.configuration.id_prefix):
        raise ModelError('comparison_project_mismatch')
    # Opaque resources cannot silently turn a real profile/rule delta into an
    # unchanged project. Their interpretation remains outside this increment.
    if before.uncompared_resources != after.uncompared_resources:
        raise ModelError('comparison_resource_semantics_unavailable')
    compared = compare_semantic(before.inputs, after.inputs,
        before_configuration=before.configuration, after_configuration=after.configuration,
        timing_bounds=timing_bounds, before_configuration_id=before_configuration_id,
        after_configuration_id=after_configuration_id,
        before_currentness=before_currentness, after_currentness=after_currentness,
        before_partial=before.partial, after_partial=after.partial)

    def plan_sources(snapshot):
        from ..storage.plan_markdown import parse_plan
        result = {}
        for path, raw in snapshot.resources:
            if classify_path(path, snapshot.configuration) is PathClass.PLAN:
                identity = parse_plan(raw, path=path).projections[0].data['id']
                result[identity] = {'path': path, 'byte_sha256': sha256(raw).hexdigest(), 'size': len(raw)}
        return result
    left, right = plan_sources(before), plan_sources(after)
    if not left and not right:
        return compared
    rows = [{'plan_id': identifier, 'before': left.get(identifier), 'after': right.get(identifier),
             'changed': left.get(identifier) != right.get(identifier)} for identifier in sorted(left.keys() | right.keys())]
    data = compared.data
    data['input_sha256'] = canonical_json_sha256({'semantic_input_sha256': data['input_sha256'], 'plan_sources': rows})
    data['plan_sources'] = rows
    if any(row['changed'] for row in rows):
        data['changed'] = True
        data['categories'] = sorted(set(data['categories']) | {'plan_source_changed'})
    from ..graph.comparison_values import ComparisonResult
    return ComparisonResult(data)
