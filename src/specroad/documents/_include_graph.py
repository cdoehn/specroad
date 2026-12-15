"""Native contains/include admission shared by composition and cycle evidence."""
from hashlib import sha256

from ..graph._graph_traversal import _cycle_witness
from ..graph.hierarchies import contains_position_key
from ..graph.references import RelationReferences
from ..graph.relations import SourceRelations
from ..model.canonical import canonical_json_sha256
from .blocks import ContentBlock


def _edge_data(edge, index, pointers):
    source = index[edge.source.id]
    include = edge.relation.type == 'references'
    return {'kind': 'include' if include else 'contains',
        'source_id': edge.source.id, 'target_id': edge.target.id,
        'relation_id': edge.relation.identity.id, 'path': source.path,
        'pointer': pointers[edge.relation.identity.id],
        'source_sha256': sha256(source.source_bytes).hexdigest(),
        'relation_sha256': canonical_json_sha256(edge.relation.data),
        'relation': edge.relation.data,
        'include_mode': source.data['payload']['mode'] if include else None}


def _include_graph(documents, cycle_error_type, *, model=None, reads=None):
    from ._read_model import read_records, local_references
    if reads is None:
        records = (read_records(model) if model is not None else
                   tuple(SourceRelations(d.content, path=d.path) for d in documents))
        index = {record.identity.id: record for record in records}
        references = RelationReferences(records) if model is None else local_references(model, records)
    else:
        records, index, references = reads.records, reads.index, reads.check_references()
    include_ids = set()
    for record in records:
        if record.identity.artifact_type != 'content_block':
            continue
        value = record.data
        if value['block_kind'] == 'include_document':
            block = ContentBlock(record.source_bytes, path=record.path)
            include_ids.add(block.data['id'])
    pointers = {relation.identity.id: '/relations/' + str(i)
                for record in records for i, relation in enumerate(record.relations)}
    edges = tuple(edge for edge in references.relations if (edge.relation.type == 'contains' and edge.source.artifact_type in ('document', 'section'))
                  or (edge.source.id in include_ids and edge.relation.type == 'references'))
    cycle = _cycle_witness(edges)
    if cycle is not None:
        raise cycle_error_type(cycle, index, pointers)
    outgoing = {}
    for edge in edges: outgoing.setdefault(edge.source.id, []).append(edge)
    for identifier, children in outgoing.items():
        if identifier not in include_ids: children.sort(key=contains_position_key)
    return index, pointers, edges, outgoing
