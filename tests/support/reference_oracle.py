"""Executable pre-optimization oracle for differential tests only (v0.2.0)."""
from hashlib import sha256

from specroad.documents._read_model import (
    local_references, plan_binding, read_records, read_root, read_scope,
    require_read_model, typed_value,
)
from specroad.documents.blocks import ContentBlock
from specroad.documents.prose import parse_prose
from specroad.documents.references import ArtifactReferenceError, ArtifactReferenceResolution
from specroad.documents.tables import resolve_table_block
from specroad.model.canonical import canonical_json_bytes, canonical_json_sha256
from specroad.storage.json_syntax import parse_json_object


def _resolve_reference_sources(model, block_id, error_type):
    require_read_model(model)
    if type(block_id) is not str:
        raise error_type('content_block_id_required', pointer='/block_id')
    model = model.snapshot()
    records = read_records(model)
    index = {record.identity.id: record for record in records}
    source = index.get(block_id)
    if source is None:
        raise error_type('content_block_not_found', pointer='/block_id')
    if source.identity.artifact_type != 'content_block':
        raise error_type('artifact_reference_block_required', path=source.path, pointer='/block_id')
    block = ContentBlock(source.source_bytes, path=source.path)
    if block.block_kind != 'artifact_ref':
        raise error_type('artifact_reference_block_required', path=source.path, pointer='/block_kind')
    local_references(model, records)
    position, relation = next((position, relation) for position, relation in enumerate(source.relations)
                              if relation.type == 'references')
    target = index.get(relation.target)
    if target is None:
        raise error_type('artifact_reference_target_not_loaded', path=source.path, pointer='/relations')
    value = typed_value(target)
    return model, source, block, position, relation, target, value


def resolve_artifact_reference(model, block_id):
    """Resolve exactly one stored references edge, with no label/ID fallback.

    TargetModel supplies the complete inventory. Its native snapshot, relation
    identity/matrix checks and source bytes remain authoritative; this function
    neither discovers files nor proves that the supplied inventory is complete
    on disk. Only the selected block and target receive type-specific field
    validation. Document composition and full model validation remain separate.
    """
    model, source, block, position, relation, target, value = _resolve_reference_sources(
        model, block_id, ArtifactReferenceError)
    descriptor = read_scope(model)
    data = {'format_version': 'artifact-reference-v1', 'project_id': model.binding.project_id,
        'scope_descriptor': descriptor,
        'model_root_sha256': read_root(model, descriptor),
        'input_sha256': model._sources_sha256,
        'validation_scope': 'supplied_model_artifact_reference', 'reference_resolved': True,
        'block': block.binding,
        'render_mode': block.payload['render_mode'],
        'relation': {'relation_id': relation.identity.id, 'source_id': source.identity.id,
            'target_id': target.identity.id, 'pointer': '/relations/' + str(position),
            'record': relation.data, 'record_sha256': canonical_json_sha256(relation.data)},
        'target': {'artifact_id': value['id'], 'artifact_type': value['artifact_type'],
            'revision': value['revision'], 'path': target.path,
            'source_sha256': sha256(target.source_bytes).hexdigest(),
            'record_sha256': canonical_json_sha256(value), 'record': value,
            **plan_binding(target)},
        'project_files_verified': False, 'full_validation_passed': False,
        'document_structure_checked': False, 'document_roles_checked': False,
        'include_graph_checked': False, 'payload_semantics_evaluated': False,
        'rendering_performed': False, 'write_authorized': False, 'approval_granted': False}
    result = object.__new__(ArtifactReferenceResolution)
    object.__setattr__(result, '_encoded', canonical_json_bytes(data))
    object.__setattr__(result, 'block_source_bytes', source.source_bytes)
    object.__setattr__(result, 'target_source_bytes', target.source_bytes)
    return result


def _block_semantics(model, *, reads=None):
    # Intentionally ignore shared preparation and reread the entire model.
    for document in model.documents:
        if parse_json_object(document.content)['artifact_type'] != 'content_block':
            continue
        block = ContentBlock(document.content, path=document.path)
        if block.block_kind in ('prose', 'admonition'):
            parse_prose(block)
        elif block.block_kind == 'artifact_ref':
            resolve_artifact_reference(model, block.data['id'])
        elif block.block_kind in ('table', 'query'):
            resolve_table_block(model, block.data['id'])
        # page_break is completely field-defined; include edges and cycles are
        # checked by the mandatory whole-target document/include graph gate.
