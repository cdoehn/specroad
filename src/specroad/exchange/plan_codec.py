"""Three explicitly selected profiles on the existing CSV/NDJSON/XML parsers."""
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..storage.json_syntax import parse_json_object
from .plan_carrier import carrier_record, own_records
from .plan_mapping import PROFILE


def encode_plan_exchange(sources, *, output_format, reqif_limits=None):
    records = [carrier_record(s) for s in sources]
    own_records(records)
    if output_format == 'ndjson':
        from .ndjson import encode_ndjson
        return encode_ndjson([dict(format_version='1.1.0', object_kind='plan_source', object=r) for r in records])
    if output_format == 'csv':
        from ._csv_syntax import write_row
        return write_row(['profile', 'path', 'record'], header=True) + b''.join(
            write_row([PROFILE, r['path'], jcs(r).decode()]) for r in records)
    if output_format == 'reqif':
        return _reqif(records, reqif_limits)
    raise ModelError('plan_exchange_format_unsupported')


def _reqif(records, limits):
    from ._export_reqif import node
    from ._reqif_xml import _serialize
    from .reqif import decode_reqif
    timestamp = '1970-01-01T00:00:00Z'
    def identified(tag, identity, children=(), **attrs):
        return node(tag, children, IDENTIFIER=identity, **{'LAST-CHANGE': timestamp}, **attrs)
    datatype = identified('DATATYPE-DEFINITION-STRING', 'plan-json', **{'MAX-LENGTH': str(max([1, *(len(jcs(r).decode()) for r in records)]))})
    definition = identified('ATTRIBUTE-DEFINITION-STRING', 'plan-record', (
        node('TYPE', (node('DATATYPE-DEFINITION-STRING-REF', ('plan-json',)),)),))
    typ = identified('SPEC-OBJECT-TYPE', 'plan-source', (node('SPEC-ATTRIBUTES', (definition,)),))
    objects = []
    for r in records:
        value = node('ATTRIBUTE-VALUE-STRING', (node('DEFINITION', (
            node('ATTRIBUTE-DEFINITION-STRING-REF', ('plan-record',)),)),), **{'THE-VALUE': jcs(r).decode()})
        objects.append(identified('SPEC-OBJECT', r['projections'][0]['id'], (
            node('VALUES', (value,)), node('TYPE', (node('SPEC-OBJECT-TYPE-REF', ('plan-source',)),)))))
    header = node('REQ-IF-HEADER', (node('CREATION-TIME', (timestamp,)),
        node('REQ-IF-TOOL-ID', ('SpecRoad',)), node('REQ-IF-VERSION', ('1.0',)),
        node('SOURCE-TOOL-ID', ('SpecRoad',)), node('TITLE', (PROFILE,))), IDENTIFIER='plan-exchange')
    root = node('REQ-IF', (node('THE-HEADER', (header,)), node('CORE-CONTENT', (
        node('REQ-IF-CONTENT', (node('DATATYPES', (datatype,)), node('SPEC-TYPES', (typ,)),
            node('SPEC-OBJECTS', objects), node('SPEC-RELATIONS'), node('SPECIFICATIONS'))),))))
    raw = _serialize(root)
    decode_reqif(raw, limits=limits)
    return raw


def decode_plan_exchange(raw, *, input_format, reqif_limits=None):
    records = []
    if input_format == 'ndjson':
        from .ndjson import decode_ndjson
        for item in decode_ndjson(raw).objects:
            if item['format_version'] != '1.1.0' or item['object_kind'] != 'plan_source':
                raise ModelError('plan_exchange_carrier_required')
            records.append(item['object'])
    elif input_format == 'csv':
        from ._csv_syntax import read_rows
        rows = iter(read_rows(raw))
        if next(rows, None) != ['profile', 'path', 'record']:
            raise ModelError('plan_exchange_csv_header')
        for row in rows:
            if len(row) != 3 or row[0] != PROFILE:
                raise ModelError('plan_exchange_csv_record')
            record = parse_json_object(row[2].encode())
            if record.get('path') != row[1]:
                raise ModelError('plan_exchange_source_binding_mismatch')
            records.append(record)
    elif input_format == 'reqif':
        from .reqif import decode_reqif
        doc = decode_reqif(raw, limits=reqif_limits)
        if doc.unsupported or len(doc.types) != 1 or len(doc.datatypes) != 1:
            raise ModelError('plan_exchange_reqif_profile')
        for obj in doc.objects:
            projected = doc.project_object(obj.identifier)
            if (obj.type_id != 'plan-source' or not projected['representable']
                    or set(projected['fields']) != {'plan-record'}):
                raise ModelError('plan_exchange_reqif_profile')
            record = parse_json_object(projected['fields']['plan-record'].encode())
            source = own_records([record])[0]
            if obj.identifier != source.projections[0].data['id']:
                raise ModelError('plan_exchange_source_binding_mismatch')
            records.append(record)
    else:
        raise ModelError('plan_exchange_format_unsupported')
    result = own_records(records)
    if input_format == 'reqif':
        # Compare interpreted content, not lexical XML spelling/indentation.
        expected = decode_reqif(_reqif(records, reqif_limits), limits=reqif_limits)
        if _xml_content(doc._root) != _xml_content(expected._root):
            raise ModelError('plan_exchange_reqif_unrepresented_content')
    return result


def _xml_content(node):
    from ._reqif_values import _Node
    content = []
    pending = ''
    has_children = any(type(c) is _Node for c in node.content)
    for item in node.content:
        if type(item) is str:
            pending += item
        else:
            if pending and (not has_children or pending.strip()):
                content.append(pending)
            pending = ''
            content.append(_xml_content(item))
    if pending and (not has_children or pending.strip()):
        content.append(pending)
    return node.name, tuple(sorted(node.attributes)), tuple(content)
