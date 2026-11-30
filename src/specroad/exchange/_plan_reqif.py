"""Native ReqIF carrier serialization and complete interpreted-content identity."""
from ..model.canonical import canonical_json_bytes as jcs
from .plan_mapping import PROFILE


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
