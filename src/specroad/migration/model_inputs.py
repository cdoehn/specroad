"""Native original-byte admission shared by complete in-memory readers."""
from ..graph.relations import SourceRelations
from ..model.manifest_resources import artifact_entry
from ..model.model_manifest import ManifestResource
from ..storage.json_syntax import parse_json_object
from .legacy_manifest import validate_legacy_manifest
from .plan_values import MANIFEST_PATH, require


def qualified(files, project_id):
    if MANIFEST_PATH not in files:
        return None
    return validate_legacy_manifest(dict(files), project_id=project_id)


def original(legacy, path, raw):
    if legacy is not None and path.startswith('spec/') and path in legacy.protected_paths:
        return legacy.artifact(path, raw)
    return None


def records(model):
    from ..validation._inventory import read_native
    legacy = getattr(model, 'legacy_manifest', None)
    result = []
    for document in model.documents:
        item = original(legacy, document.path, document.content)
        result.append(SourceRelations.from_legacy(item) if item is not None else read_native(document))
    from ..graph.plan_sources import records as plan_records
    return tuple(result) + plan_records(getattr(model, "plan_sources", ()))


def artifact_resource(model, value):
    legacy = getattr(model, 'legacy_manifest', None)
    if legacy is not None:
        for document in model.documents:
            item = original(legacy, document.path, document.content)
            if item is not None and item.id == value['id']:
                require(value == item.navigation or value == item.data,
                        'legacy_original_projection_changed', path=document.path)
                return item.manifest_resource(model.binding)
    return ManifestResource(model.binding, artifact_entry(value))


def record_resource(model, record):
    from ..validation._inventory import prepared_resource
    prepared = prepared_resource(model, record)
    if prepared is not None:
        return prepared
    return artifact_resource(model, record.data)


def is_original(model, document):
    legacy = getattr(model, 'legacy_manifest', None)
    return original(legacy, document.path, document.content) is not None
