"""Decode actual exchange bytes into the ordinary, fully bound import planner.

Request metadata supplies identities and native creation envelopes. Source field
values come exclusively from the selected native codec. No report or request
supplies publication authority or a successful validation result.
"""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..storage.json_syntax import parse_json_object
from .identities import ExternalIdentity, NativeIdentityIndex
from .exporting import _mappings, _reqif_bounds
from .planning import ImportPlan, _prepare_import_inputs, _finish_import_plan
from ._planning_candidates import _prepare_candidate_changes

_REQUIRED = {'format_version', 'source_context', 'mapping', 'strategy',
    'new_artifacts', 'csv_profile', 'reqifz_documents', 'change_plan_id',
    'request_id', 'actor', 'planned_at'}
_OPTIONAL = {'xml_limits', 'max_archive_bytes', 'documents', 'occurrences',
    'relations', 'attachments', 'registry', 'preservation_owner', 'expected_plan_sources'}
_DOCUMENT = {'source_context', 'new_artifacts', 'occurrences', 'relations',
    'attachments', 'preservation_owner'}


def request_value(raw):
    value = parse_json_object(raw)
    if (not _REQUIRED <= value.keys() or value.keys() - (_REQUIRED | _OPTIONAL)
            or value['format_version'] != 'raw-import-request-v1'):
        raise ModelError('raw_import_request_required')
    from .reqif_preservation import _context
    _context(value['source_context'])
    for key in ('mapping', 'csv_profile'):
        item = value[key]
        if key == 'csv_profile' and item is None:
            continue
        if (type(item) is not dict or set(item) != {'key', 'sha256'}
                or type(item['key']) is not str or not item['key']
                or type(item['sha256']) is not str or len(item['sha256']) != 64
                or any(c not in '0123456789abcdef' for c in item['sha256'])):
            raise ModelError('raw_import_mapping_binding_required')
    contexts = value.get('documents', {})
    if (type(contexts) is not dict or any(type(k) is not str or type(v) is not dict
            or set(v) != _DOCUMENT for k, v in contexts.items())):
        raise ModelError('raw_import_document_contexts_required')
    for context in [value, *contexts.values()]:
        if (type(context['new_artifacts']) is not dict
                or any(type(k) is not str or not k or type(v) is not dict
                       for k, v in context['new_artifacts'].items())):
            raise ModelError('raw_import_creation_envelopes_required')
        _context(context['source_context'])
    if (type(value['reqifz_documents']) is not list
            or any(type(p) is not str or not p for p in value['reqifz_documents'])):
        raise ModelError('raw_import_document_paths_required')
    return value


def bound_plan_id(raw, input_format, request_bytes):
    value = request_value(request_bytes)
    identity = value['change_plan_id']
    if type(identity) is not str or not identity.strip() or '\0' in identity:
        raise ModelError('raw_import_plan_identity_required')
    binding = jcs(dict(input_format=input_format, source_sha256=sha256(raw).hexdigest(),
        request_sha256=sha256(request_bytes).hexdigest()))
    return identity + '.import-' + sha256(binding).hexdigest()


def limits_for(model, input_format, request):
    if input_format not in ('reqif', 'reqifz'):
        if request.get('xml_limits') is not None or request.get('max_archive_bytes') is not None:
            raise ModelError('raw_import_unexpected_xml_limits')
        return None, None
    from .reqif import ReqIFLimits
    from dataclasses import fields
    value = request.get('xml_limits')
    if type(value) is not dict or set(value) != {f.name for f in fields(ReqIFLimits)}:
        raise ModelError('raw_import_xml_limits_required')
    return _reqif_bounds(model, input_format, ReqIFLimits(**value), request.get('max_archive_bytes'))


def decode_inputs(model, raw, input_format, request):
    from ..mappings import select_mapping
    mappings, profiles = _mappings(model)
    choice = request['mapping']
    selected = select_mapping(mappings, key=choice['key'], expected_sha256=choice['sha256'])
    rows, losses, observed, structures = [], [], {}, []
    limits, maximum = limits_for(model, input_format, request)
    if input_format == 'ndjson':
        from .ndjson import decode_ndjson
        decoded = decode_ndjson(raw)
        for i, record in enumerate(decoded.objects):
            if record['format_version'] != '1.0.0' or record['object_kind'] != 'artifact':
                raise ModelError('raw_import_native_object_profile_required', pointer='/records/' + str(i))
            value = record['object']
            rows.append((request, value['id'], value['artifact_type'], value))
        observed = decoded.observation()
    elif input_format == 'csv':
        from .csv import select_csv_profile
        profile = request['csv_profile']
        if profile is None:
            raise ModelError('raw_import_csv_profile_required')
        codec = select_csv_profile([*profiles, selected.resource],
            key=profile['key'], expected_sha256=profile['sha256'])
        decoded = codec.decode(raw)
        rows = [(request, v['identity']['value'], v['external_type'], v['fields']) for v in decoded.records]
        observed = decoded.observation()
    elif input_format in ('reqif', 'reqifz'):
        from .reqif import decode_reqif_structure
        documents, members, references = {'': raw}, {}, []
        if input_format == 'reqifz':
            from .reqifz import decode_reqifz
            container = decode_reqifz(raw, expected_sha256=sha256(raw).hexdigest(),
                document_paths=request['reqifz_documents'], limits=limits,
                max_uncompressed_bytes=maximum)
            documents = {p: container.files[p] for p in container.document_paths}
            members, references = container.files, container.manifest['references']
            observed['container'] = container.manifest
        contexts = request.get('documents')
        if contexts is None:
            if len(documents) != 1:
                raise ModelError('raw_import_document_contexts_required')
            contexts = {next(iter(documents)): request}
        if set(contexts) != set(documents):
            raise ModelError('raw_import_document_context_binding')
        from .raw_import_structure import attachment_bindings
        observed['documents'] = []
        used_members = set(documents)
        for path, content in documents.items():
            context = contexts[path]
            attachments, operations, used = attachment_bindings(model, context,
                document_path=path, members=members, references=references)
            used_members.update(used)
            document = decode_reqif_structure(content, limits=limits)
            observed['documents'].append({'path': path, **document.observation()})
            for record in (*document.objects, *document.specifications):
                projected = document.project_record(record.identifier, xhtml=True, attachments=attachments)
                if not projected['representable']:
                    losses.append({'pointer': record.element.pointer, 'reason': 'unrepresentable_reqif_object',
                        'details': projected['unrepresentable'], 'accepted': False})
                    continue
                rows.append((context, record.identifier, projected['external_type'], projected['fields']))
            structures.append((document, context, attachments, operations, limits))
        for path in sorted(members.keys() - used_members):
            losses.append({'pointer': '/entries/' + path, 'reason': 'untransported_container_member',
                'sha256': sha256(members[path]).hexdigest(), 'accepted': False})
    else:
        raise ModelError('import_format_required')
    if input_format != 'csv' and request['csv_profile'] is not None:
        raise ModelError('raw_import_unexpected_csv_profile')
    if input_format != 'reqifz' and request['reqifz_documents']:
        raise ModelError('raw_import_unexpected_reqifz_documents')
    from ..migration.model_inputs import records
    index = NativeIdentityIndex.from_model(model)
    candidates, used = [], set()
    for context, identity, external_type, fields in rows:
        source = ExternalIdentity({**{k: v for k, v in context['source_context'].items() if v is not None},
                                   'external_id': identity})
        old = index.lookup('artifact', *source.key)
        template = context['new_artifacts'].get(identity)
        if template is not None:
            used.add((*source.key, jcs(template)))
        if old is not None and template is not None:
            raise ModelError('import_known_creation_envelope')
        candidates.append(dict(identity=source.data, external_type=external_type,
            fields=fields, new_artifact=template))
    contexts = request.get('documents', {'': request})
    expected = {(c['source_context']['source_system'], c['source_context']['source_document'], i, jcs(v))
                for c in contexts.values() for i, v in c['new_artifacts'].items()}
    if used != expected:
        raise ModelError('raw_import_unmatched_creation_envelope')
    return candidates, mappings, losses, observed, structures


def prepare_raw_import(model, raw, input_format, request_bytes, *, policy, gates=(), strict=False):
    from ..changes.target_model import _default_scope
    from ..mappings import select_mapping
    request = request_value(request_bytes)
    request['change_plan_id'] = bound_plan_id(raw, input_format, request_bytes)
    mappings, _ = _mappings(model)
    selected = select_mapping(mappings, key=request['mapping']['key'], expected_sha256=request['mapping']['sha256'])
    if selected.resource.data['source_format'] != ('reqif' if input_format == 'reqifz' else input_format):
        raise ModelError('import_mapping_format_mismatch')
    if input_format not in ('reqif', 'reqifz') and any(request.get(k) for k in
            ('documents', 'occurrences', 'relations', 'attachments', 'registry', 'preservation_owner')):
        raise ModelError('raw_import_unexpected_structural_bindings')
    from .plan_mapping import is_plan_mapping
    limits_for(model, input_format, request)
    if input_format != 'csv' and request['csv_profile'] is not None:
        raise ModelError('raw_import_unexpected_csv_profile')
    if input_format != 'reqifz' and request['reqifz_documents']:
        raise ModelError('raw_import_unexpected_reqifz_documents')
    if is_plan_mapping(selected.resource):
        if request['new_artifacts'] or any(request.get(k) for k in
                ('documents', 'occurrences', 'relations', 'attachments', 'registry', 'preservation_owner')):
            raise ModelError('raw_import_unexpected_artifact_bindings')
        if request['csv_profile'] is not None:
            raise ModelError('raw_import_unexpected_csv_profile')
    elif 'expected_plan_sources' in request:
        raise ModelError('raw_import_unexpected_plan_source_bindings')
    native_plans = None
    if input_format == 'ndjson' and not is_plan_mapping(selected.resource):
        from .ndjson import decode_ndjson
        decoded = decode_ndjson(raw)
        if any(row['object_kind'] == 'change_plan' for row in decoded.objects):
            native_plans = decoded
    if native_plans is not None:
        from .raw_ndjson import plan_transport
        report = plan_transport(model, native_plans, raw, request, selected,
            policy=policy, gates=gates, strict=strict)
        observation = native_plans.observation()
    elif is_plan_mapping(selected.resource):
        from .plan_import import prepare_plan_import
        limits, _ = limits_for(model, input_format, request)
        report = prepare_plan_import(model, input_bytes=raw, input_format=input_format,
            expected_input_sha256=sha256(raw).hexdigest(), mapping_resources=mappings,
            mapping_key=selected.resource.key, mapping_sha256=selected.resource.sha256,
            expected_sources=request.get('expected_plan_sources'), strategy=request['strategy'],
            **{k: request[k] for k in ('change_plan_id', 'request_id', 'actor', 'planned_at')},
            scope_descriptor=_default_scope(), metadata_policy_version='change-metadata-v1',
            policy=policy, gates=gates, strict=strict, reqif_limits=limits)
        observation = {'source_bindings': report.data['source_bindings']}
    else:
        candidates, mappings, losses, observation, structures = decode_inputs(model, raw, input_format, request)
        owned, candidates, selected = _prepare_import_inputs(model, candidates, input_format=input_format,
            input_bytes=raw, mapping_resources=mappings, mapping_key=request['mapping']['key'],
            mapping_sha256=request['mapping']['sha256'], strategy=request['strategy'])
        changes = _prepare_candidate_changes(owned, candidates, selected,
            strategy=request['strategy'], input_bytes=raw, planned_at=request['planned_at'])
        if input_format == 'ndjson':
            from .ndjson import decode_ndjson
            from .raw_ndjson import preserve
            observation['preserved'] = preserve(owned, changes, decode_ndjson(raw))
        if structures:
            from .raw_import_structure import extend_structure
            observation['preservation'] = extend_structure(owned, changes, structures, request, selected, raw)
        changes.losses.extend(losses)
        changes.diagnostics.extend(dict(code='SRV090', exit_code=3, severity='error',
            reason=row['reason'], pointer=row['pointer']) for row in losses)
        report = _finish_import_plan(owned, candidates, selected, changes,
            input_format=input_format, input_bytes=raw, strategy=request['strategy'],
            **{k: request[k] for k in ('change_plan_id', 'request_id', 'actor', 'planned_at')},
            scope_descriptor=_default_scope(), metadata_policy_version='change-metadata-v1',
            policy=policy, gates=gates, strict=strict)
    data = report.data
    data.update(input_parsed=True, candidate_origin='native_raw_source_decoders',
        raw_request_sha256=sha256(request_bytes).hexdigest(), raw_request=request_value(request_bytes),
        source_observation=observation)
    return ImportPlan._create(data)


def assess_raw_import(saved_bytes, model, raw, input_format, request_bytes, **fields):
    observed = prepare_raw_import(model, raw, input_format, request_bytes, **fields)
    if jcs(parse_json_object(saved_bytes)) != observed.canonical_bytes:
        raise ModelError('raw_import_plan_observation_changed')
    return observed
