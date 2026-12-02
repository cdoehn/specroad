"""Explicit native ReqIF occurrence, relation, registry and attachment targets."""
from base64 import b64encode, b64decode
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from ..model.errors import ModelError
from ..storage.json_syntax import parse_json_object
from .identities import ExternalIdentity, NativeIdentityIndex
from .comparison import ImportComparison


def attachment_bindings(model, request, *, document_path, members, references):
    from ..model.attachments import AttachmentDescriptor
    from ._reqif_attachments import ReqIFAttachment, _attachments
    supplied = request.get('attachments', [])
    if type(supplied) is not list:
        raise ModelError('raw_import_attachment_bindings_required')
    refs = {r['reference']: r['member_path'] for r in references if r['document_path'] == document_path}
    bound, operations, used = [], [], set()
    for value in supplied:
        if type(value) is not dict or set(value) != {'reference', 'source_path', 'descriptor', 'owner_id'}:
            raise ModelError('raw_import_attachment_binding_required')
        path = value['source_path']
        if members:
            if path not in members or refs.get(value['reference'], path) != path:
                raise ModelError('raw_import_attachment_source_changed')
            raw = members[path]
            used.add(path)
        else:
            # Plain XML may explicitly refer to already bound project bytes.
            # No directory search, adjacent-file guess or network resolution.
            if path not in model.source_files:
                raise ModelError('raw_import_attachment_source_missing')
            raw = model.source_files[path]
        descriptor = AttachmentDescriptor.from_data(value['descriptor'])
        binding = ReqIFAttachment(value['reference'], descriptor, raw)
        bound.append(binding)
        operations.append(dict(op='attachment_add', target=value['owner_id'],
            attachment=descriptor.data, content_base64=b64encode(raw).decode('ascii')))
    indexed = _attachments(bound)
    if set(refs) - indexed.keys():
        raise ModelError('raw_import_attachment_reference_missing')
    return tuple(bound), operations, used


class _Operations:
    def __init__(self, model, changes):
        from ..changes._fold_inputs import _inventory, _relation_inventory
        self.state, self.seen, self.prefixes = _inventory(model.artifacts, model.reserved_artifact_ids)
        self.used = _relation_inventory(self.state, model.reserved_relation_ids)
        self.base = dict(self.state)
        self.changes = changes
        for op in list(changes.operations):
            self._apply(op)

    def _apply(self, op):
        from ..changes.values import ChangeOperation
        from ..changes.lifecycle import _ordinary
        value = ChangeOperation(op).data
        if value['op'] != 'external_registry_update':
            _ordinary(self.state, self.base, self.seen, self.prefixes, self.used, value)

    def add(self, op):
        self._apply(op)
        self.changes.operations.append(op)

    def update(self, identity, field, value):
        old = self.state[identity]
        if old.get(field) != value:
            self.add(dict(op='update', target=identity, expected_sha256=digest(old),
                patch=[dict(op='replace' if field in old else 'add', path='/' + field, value=value)]))


def extend_structure(model, changes, structures, request, mapping, source_bytes):
    from ..migration.model_inputs import records
    from .reqif_preservation import merge_reqif_source
    from ..mappings import ExternalIdentityRegistry
    native = NativeIdentityIndex.from_model(model)
    program = _Operations(model, changes)
    entries = []
    observations = []
    registry_request = request.get('registry')
    if registry_request is not None:
        if type(registry_request) is not dict or set(registry_request) != {'path', 'expected_byte_sha256', 'record'}:
            raise ModelError('raw_import_registry_binding_required')
        registry = ExternalIdentityRegistry(jcs(registry_request['record']))
        old_raw = model.source_files.get(registry_request['path'])
        if (None if old_raw is None else sha256(old_raw).hexdigest()) != registry_request['expected_byte_sha256']:
            raise ModelError('raw_import_registry_source_changed')
        if old_raw is None and registry.data['entries'] or old_raw is not None and parse_json_object(old_raw) != registry.data:
            raise ModelError('raw_import_registry_original_required')
        if registry.data['mapping'] != mapping.resource.binding():
            raise ModelError('raw_import_registry_mapping_changed')
        entries = list(registry.data['entries'])

    def registry_row(kind, identifier, context, data):
        nonlocal entries
        if registry_request is None:
            raise ModelError('raw_import_registry_required')
        key = (kind, context['source_system'], context['source_document'], identifier)
        fields = ('object_class', 'source_system', 'source_document', 'external_id')
        old = next((r for r in entries if tuple(r[k] for k in fields) == key), None)
        identity = {**{k: v for k, v in context.items() if v is not None}, 'external_id': identifier}
        comparison = ImportComparison(None if old is None else old['extensions'].get('specroad.import', identity),
            mapping_id=mapping.resource.key, strategy=request['strategy'],
            local_projection={} if old is None else old['data'], source_projection=data).data
        changes.diagnostics.extend(comparison['diagnostics'])
        if comparison['comparison'] == 'diverged':
            changes.conflicts.append(dict(object_class=kind, external_id=identifier, resolved=False,
                reason='divergent_registry_changes'))
        if old is not None and comparison['action'] not in ('adopt', 'noop'):
            return
        history = ExternalIdentity(identity).with_import_history(mapping_id=mapping.resource.key,
            imported_projection=data, source_projection=data, source_payload=source_bytes,
            imported_at=request['planned_at']).data
        row = dict(zip(fields, key), external_revision=context['external_revision'], data=data,
            extensions={**({} if old is None else old['extensions']), 'specroad.import': history})
        entries = [r for r in entries if tuple(r[k] for k in fields) != key] + [row]

    for document, context, attachments, incoming, limits in structures:
        source_context = context['source_context']
        source_key = (source_context['source_system'], source_context['source_document'])
        source_objects = {row['identity']['external_id']: row for row in changes.objects
            if (row['identity']['source_system'], row['identity']['source_document']) == source_key}
        objects = {o.identifier: source_objects[o.identifier]['artifact_id'] for o in document.objects
                   if o.identifier in source_objects}
        occurrences = {o.identifier: source_objects[o.identifier]['artifact_id'] for o in document.specifications
                       if o.identifier in source_objects}
        declared = context.get('occurrences', {})
        if type(declared) is not dict or set(declared) != {h.identifier for h in document.hierarchies}:
            raise ModelError('raw_import_occurrence_bindings_required')
        for identifier, value in declared.items():
            if type(value) is not dict or set(value) != {'artifact_id', 'new_artifact'}:
                raise ModelError('raw_import_occurrence_binding_required')
            identity, created = value['artifact_id'], value['new_artifact']
            if created is not None:
                if created.get('id') != identity or created.get('artifact_type') not in ('section', 'content_block'):
                    raise ModelError('raw_import_occurrence_creation_required')
                program.add(dict(op='create', artifact=created, result_id=identity))
            if identity not in program.state:
                raise ModelError('raw_import_occurrence_target_missing')
            occurrences[identifier] = identity
        described = context.get('relations', {})
        expected = {r.identifier for r in (*document.relations, *document.hierarchies)}
        if type(described) is not dict or set(described) != expected:
            raise ModelError('raw_import_relation_bindings_required')
        by_object = {o.identifier: o for o in document.objects}
        parents = {o.identifier: o for o in (*document.hierarchies, *document.specifications)}
        bindings = {}
        for row in (*document.hierarchies, *document.relations):
            hierarchy = row.identifier in declared
            if hierarchy:
                if row.object_id not in objects:
                    raise ModelError('raw_import_hierarchy_object_unmapped')
                parent, child = occurrences[row.owner_id], occurrences[row.identifier]
                value = program.state[child]
                if (value['artifact_type'] not in ('section', 'content_block') or
                        program.state[parent]['artifact_type'] not in ('document', 'section') or
                        objects[row.object_id] != child and not any(r['type'] == 'references' and
                        r['target'] == objects[row.object_id] for r in value['relations'])):
                    raise ModelError('raw_import_occurrence_object_binding')
                edge = mapping.hierarchy(by_object[row.object_id].type_id, parent, child)
                position = parents[row.owner_id].children.index(row.identifier)
            else:
                if row.source not in objects or row.target not in objects:
                    raise ModelError('raw_import_relation_object_unmapped')
                edge = mapping.relation(row.type_id, objects[row.source], objects[row.target])
                position = None
            projection = dict(source=edge['source'], target=edge['target'], type=edge['relation_type'])
            if hierarchy and edge['relation_type'] == 'contains':
                projection['position'] = position
            identity = {**{k: v for k, v in source_context.items() if v is not None}, 'external_id': row.identifier}
            old = native.lookup('relation', source_context['source_system'], source_context['source_document'], row.identifier)
            old_edge = None if old is None else next(r for r in program.state[old['artifact_id']]['relations']
                if r['relation_id'] == old['relation_id'])
            local = {} if old is None else dict(source=old['artifact_id'], **{k: old_edge[k] for k in projection if k != 'source' and k in old_edge})
            comparison = ImportComparison(None if old is None else old['identity'], mapping_id=mapping.resource.key,
                strategy=request['strategy'], local_projection=local, source_projection=projection).data
            changes.diagnostics.extend(comparison['diagnostics'])
            if comparison['comparison'] == 'diverged':
                changes.conflicts.append(dict(external_id=row.identifier, resolved=False, reason='divergent_relation_changes'))
            if old is not None and comparison['action'] != 'adopt':
                bindings[row.identifier] = old_edge['relation_id']
                continue
            relation = described[row.identifier]
            if (type(relation) is not dict or relation.get('target') != edge['target'] or
                    relation.get('type') != edge['relation_type'] or
                    'position' in projection and relation.get('position') != position):
                raise ModelError('raw_import_relation_projection_changed')
            history = ExternalIdentity(identity).with_import_history(mapping_id=mapping.resource.key,
                imported_projection=projection, source_projection=projection,
                source_payload=source_bytes, imported_at=request['planned_at']).data
            if relation.get('external_identities'):
                raise ModelError('raw_import_new_relation_identity_supplied')
            relation = {**relation, 'external_identities': [history]}
            if old_edge is not None:
                program.add(dict(op='relation_remove', source=old['artifact_id'],
                    relation_id=old_edge['relation_id'], expected_sha256=digest(old_edge), reason='Explicit mapped import update'))
            program.add(dict(op='relation_add', source=edge['source'], relation=relation))
            bindings[row.identifier] = relation['relation_id']
            registry_row('hierarchy' if hierarchy else 'relation', row.identifier, source_context,
                dict(native_relation_id=relation['relation_id'], **projection))
        for op in incoming:
            program.add(op)
        owner = context.get('preservation_owner')
        if owner is not None:
            if owner not in program.state:
                raise ModelError('raw_import_preservation_owner_missing')
            extensions = program.state[owner].get('extensions', {})
            merged = merge_reqif_source(document.source_bytes, source_context=source_context,
                expected_source_sha256=document.source_sha256, extensions=extensions,
                expected_extensions_sha256=digest(extensions), limits=limits)
            program.update(owner, 'extensions', merged)
        for item in (*document.datatypes, *document.types):
            registry_row('type', item.identifier, source_context,
                dict(kind=item.element.tag, source_sha256=document.source_sha256,
                    source_pointer=item.element.pointer))
        # Original transport is checked independently of the native projections.
        from .reqif_loss import assess_reqif_transfer
        target = None if owner is None else jcs(program.state[owner])
        report = assess_reqif_transfer(document.source_bytes, source_kind='xml', direction='import',
            source_context=source_context, expected_source_sha256=document.source_sha256, limits=limits,
            target_bytes=target, expected_target_sha256=None if target is None else sha256(target).hexdigest(),
            target_kind=None if target is None else 'json', extensions_pointer=None if target is None else '/extensions',
            source_attachments=attachments, target_attachments=attachments)
        for item in report['items']:
            if item['disposition'] == 'lost':
                changes.losses.append(dict(item, accepted=False))
        if not report['assessment_complete']:
            changes.diagnostics.append(dict(code='SRV090', exit_code=3, severity='error', reason='raw_import_preservation_incomplete'))
        observations.append(report)
    if registry_request is not None:
        record = {**registry.data, 'entries': sorted(entries, key=lambda row: jcs([
            row[k] for k in ('object_class', 'source_system', 'source_document', 'external_id')]))}
        program.add(dict(op='external_registry_update', **{k: registry_request[k] for k in ('path', 'expected_byte_sha256')}, record=record))
    # These are observations, never a successful native projection or authority.
    return observations
