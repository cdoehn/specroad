"""A transfer record owns the complete Markdown; projections never replace it."""
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..storage.plan_markdown import parse_plan
from .plan_mapping import PROFILE

SPAN_FIELDS = ('header', 'metadata', 'body', 'title', 'display_id', 'checkbox')


def carrier_record(source):
    source = parse_plan(source.source_bytes, path=source.path)
    if source.path is None:
        raise ModelError('plan_exchange_path_required')
    spans = []
    for section in source.sections:
        row = {'id': section.artifact.data['id']}
        for name in SPAN_FIELDS:
            span = getattr(section, name)
            row[name] = None if span is None else [span.start, span.end]
        spans.append(row)
    return dict(profile=PROFILE, path=source.path, source_utf8=source.source_bytes.decode('utf-8'),
        source_sha256=source.file_sha256, projections=[p.data for p in source.projections], spans=spans)


def source_from_record(record):
    if (type(record) is not dict or set(record) != {
            'profile', 'path', 'source_utf8', 'source_sha256', 'projections', 'spans'}
            or record['profile'] != PROFILE or type(record['path']) is not str
            or type(record['source_utf8']) is not str):
        raise ModelError('plan_exchange_record_fields')
    try:
        raw = record['source_utf8'].encode('utf-8')
    except UnicodeError:
        raise ModelError('plan_exchange_invalid_utf8') from None
    source = parse_plan(raw, path=record['path'])
    if jcs(record) != jcs(carrier_record(source)):
        raise ModelError('plan_exchange_source_binding_mismatch')
    return source


def own_records(records):
    if type(records) not in (list, tuple):
        raise ModelError('plan_exchange_record_sequence_required')
    paths, identities, result = set(), set(), []
    for record in records:
        source = source_from_record(record)
        ids = {p.data['id'] for p in source.projections}
        if source.path in paths or identities & ids:
            raise ModelError('plan_exchange_duplicate_source')
        paths.add(source.path); identities.update(ids); result.append(source)
    return tuple(result)
