"""E.3.2 endpoint observations, separate from the native member inventory."""
from ..graph.relations import SourceRelations
from ..model.canonical import canonical_json_sha256
from ..model.domain_schemas import DOMAIN_TYPES, validate_domain_fields
from ..model.record_schemas import validate_record_fields
from ..model.paths import artifact_path
from .manifest import require

PREFIX = 'bundle-context/'


def proof_path(identity):
    # Callers supply native-validated identities, never arbitrary path inputs.
    return PREFIX + 'boundary-targets/' + identity + '.json'


def required_targets(boundaries, artifacts):
    reviewed = {a['relation_id'] for a in artifacts if a['artifact_type'] == 'relation_review'}
    selected = {b['target_id'] for b in boundaries if b['relation_id'] in reviewed}
    result = {}
    for boundary in boundaries:
        key = boundary['target_id']
        if key not in selected:
            continue
        previous = result.get(key)
        require(previous is None or all(previous[k] == boundary[k]
                for k in ('target_type', 'origin_target_sha256')), 'bundle_boundary_target_conflict', code='SRV060')
        result[key] = boundary
    return result


def plan_proof_path(identity):
    return PREFIX + 'plan-sources/' + identity + '.md'


def read_boundary_context(container, model):
    from ..migration.model_inputs import records as model_records
    from ..model.versions import PLAN_TYPES
    from ..storage.plan_markdown import parse_plan
    from ..graph.plan_sources import records as plan_records
    files, manifest = container.files, container.manifest
    artifacts = [r.data for r in model_records(model)]
    targets = required_targets(manifest['boundary_references'], artifacts)
    excluded = {row['path'] for row in manifest['excluded_contents']}
    records, native_paths, used = {}, {}, set()
    # Derive the carrier mapping from owned original bytes, never target assertions.
    for path, raw in files.items():
        if not path.startswith(PREFIX + 'plan-sources/'):
            continue
        identity = path.rsplit('/', 1)[1][:-3]
        native_path = artifact_path('implementation_plan', identity, model.configuration.id_prefix)
        source = parse_plan(raw, path=native_path, id_prefix=model.configuration.id_prefix)
        require(path == plan_proof_path(source.projections[0].data['id']), 'bundle_boundary_context_identity')
        needed = [r for r in plan_records((source,)) if r.identity.id in targets
                  and targets[r.identity.id]['target_type'] in PLAN_TYPES]
        require(bool(needed), 'bundle_boundary_context_inventory')
        require(native_path not in excluded, 'bundle_boundary_context_excluded')
        require(native_path not in files or files[native_path] == raw, 'bundle_boundary_context_roles')
        used.add(path)
        for record in needed:
            require(record.identity.id not in records, 'bundle_boundary_context_identity')
            records[record.identity.id] = record
            native_paths[record.identity.id] = native_path
    for identity, boundary in targets.items():
        if boundary['target_type'] not in PLAN_TYPES:
            path = proof_path(identity)
            require(path in files, 'bundle_boundary_context_inventory')
            raw = files[path]
            record = SourceRelations(raw)
            value = record.data
            (validate_domain_fields if value['artifact_type'] in DOMAIN_TYPES else validate_record_fields)(value)
            native_path = artifact_path(record.identity.artifact_type, identity, model.configuration.id_prefix)
            require(native_path not in excluded, 'bundle_boundary_context_excluded')
            require(native_path not in files or files[native_path] == raw, 'bundle_boundary_context_roles')
            records[identity] = record
            used.add(path)
        require(identity in records, 'bundle_boundary_context_inventory')
        record = records[identity]
        require(record.identity.id == identity and record.identity.artifact_type == boundary['target_type'],
                'bundle_boundary_context_identity')
        require(canonical_json_sha256(record.data) == boundary['origin_target_sha256'],
                'bundle_boundary_context_hash', code='SRV060')
    require({p for p in files if p == PREFIX[:-1] or p.startswith(PREFIX)} == used,
            'bundle_boundary_context_inventory')
    return records
