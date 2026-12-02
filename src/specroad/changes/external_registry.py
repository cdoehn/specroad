"""Bound native external-identity registry edits; no generic resource writer."""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..model.paths import project_path, classify_path, PathClass
from ..mappings import ExternalIdentityRegistry
from ..validation import ModelDocument
from ._schema_fields import obj, text, digest


def operation_schema():
    return obj({'op': {'const': 'external_registry_update'}, 'path': text(),
        'expected_byte_sha256': {'anyOf': [digest(), {'type': 'null'}]},
        'record': {'type': 'object'}})


def validate(value, pointer=''):
    project_path(value['path'])
    if not value['path'].startswith('mappings/') or not value['path'].endswith('.json'):
        raise ModelError('external_registry_path_required', pointer=pointer + '/path')
    ExternalIdentityRegistry(jcs(value['record']))


def documents(model, operations):
    from ..mappings import ExchangeMapping, select_registries
    result = {}
    for op in operations:
        if op['op'] != 'external_registry_update':
            continue
        validate(op)
        path = op['path']
        if path in result or classify_path(path, model.configuration) is not PathClass.MAPPING:
            raise ModelError('external_registry_target_conflict')
        previous = model.source_files.get(path)
        if (None if previous is None else sha256(previous).hexdigest()) != op['expected_byte_sha256']:
            raise ModelError('external_registry_source_changed')
        incoming = ExternalIdentityRegistry(jcs(op['record']))
        if previous is not None:
            old = ExternalIdentityRegistry(previous)
            if old.key != incoming.key or old.data['mapping'] != incoming.data['mapping']:
                raise ModelError('external_registry_identity_changed')
            key = lambda row: tuple(row[k] for k in ('object_class', 'source_system', 'source_document', 'external_id'))
            if not {key(row) for row in old.data['entries']} <= {key(row) for row in incoming.data['entries']}:
                raise ModelError('external_registry_identity_removed')
            if old.data['extensions'] != incoming.data['extensions']:
                raise ModelError('external_registry_extensions_changed')
        result[path] = ModelDocument(path, incoming.source_bytes)
    if result:
        from ..storage.json_syntax import parse_json_object
        files = {**model.source_files, **{p: d.content for p, d in result.items()}}
        mappings, registries = [], []
        for path, raw in files.items():
            if classify_path(path, model.configuration) is not PathClass.MAPPING:
                continue
            kind = parse_json_object(raw).get('mapping_format_version')
            if kind == 'external-identity-registry-v1':
                registries.append(ExternalIdentityRegistry(raw))
            elif kind == 'exchange-mapping-v1':
                mappings.append(ExchangeMapping(raw))
        select_registries(registries, mappings=mappings, bindings=[r.binding() for r in registries])
    return tuple(result[p] for p in sorted(result))
