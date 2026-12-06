"""Export a complete implementation plan from its admitted native carrier."""
from pathlib import PurePosixPath

from ..model.canonical import canonical_json_bytes
from .._metadata import __version__
from ..model.errors import ModelError
from ._read_model import require_read_model
from ._render_formats import Emitter
from ._render_text import _value


PLAN_FORMATS = ('html', 'markdown', 'json', 'csv', 'pdf', 'docx')
MEDIA_TYPES = {'html': 'text/html', 'markdown': 'text/markdown', 'json': 'application/json', 'csv': 'text/csv',
    'pdf': 'application/pdf', 'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}


def plan_format(explicit, output):
    if explicit is not None:
        return explicit
    suffix = PurePosixPath(output).suffix.lower()[1:] if output else ''
    return 'markdown' if suffix == 'md' else suffix if suffix in PLAN_FORMATS else 'html'


def _description(emitter, value, path):
    from .prose import ProseError, _parse_markdown
    try:
        _, document = _parse_markdown(value, path=path)
    except ProseError:
        return emitter.paragraph(value)
    # Plans have no attachment-resolution contract for free Markdown. Preserve
    # the complete original text when an element would require a resource.
    pending = [document]
    while pending:
        node = pending.pop()
        if node['type'] in ('image', 'link'):
            return emitter.paragraph(value)
        pending.extend(node.get('children', ()))
    return emitter.prose(document)


def _csv(data):
    from io import BytesIO
    from ..storage._csv_syntax import row_bytes
    table = BytesIO()
    table.write(row_bytes(['source_sha256', 'id', 'parent_id', 'display_id', 'title',
                           'implemented', 'description', 'record_json']))
    for record in data['records']:
        row = [data['source_sha256'], record['id'], record.get('parent_id', ''),
               record['display_id'], record['title'], _value(record.get('implemented', '')),
               record.get('description', ''), canonical_json_bytes(record).decode('utf-8')]
        # Spreadsheet-facing cells are literal text; the JSON column keeps every original value.
        table.write(row_bytes(["'" + v if v.lstrip().startswith(('=', '+', '-', '@')) else v for v in row]))
    return table.getvalue()


def render_plan(model, plan_id, output_format):
    require_read_model(model)
    source = next((s for s in model.plan_sources if s.sections[0].artifact.data['id'] == plan_id), None)
    if source is None:
        raise ModelError('implementation_plan_not_found')
    records = [section.artifact.data for section in source.sections]
    metadata = {'source': source.path, 'source_sha256': source.file_sha256,
                'project_id': model.configuration.project_id, 'tool_version': __version__}
    data = {'plan_id': plan_id, **metadata, 'records': records}
    if output_format == 'markdown':
        return data, source.source_bytes
    if output_format == 'csv':
        return data, _csv(data)
    if output_format == 'json':
        return data, canonical_json_bytes(data)
    if output_format in ('pdf', 'docx'):
        # The external adapter runs only after output admission on a full project.
        return data, None
    if output_format != 'html':
        raise ModelError('unsupported_plan_export_format')
    emitter = Emitter('html')
    body = [emitter.paragraph('GENERATED — DO NOT EDIT')]
    opened = []
    for record in records:
        while opened and opened[-1] != record.get('parent_id'):
            body.append('</section>\n')
            opened.pop()
        opened.append(record['id'])
        body.append('<section>\n')
        label = '[' + record['display_id'] + '] ' + record['title']
        if 'implemented' in record:
            label = ('☑ ' if record['implemented'] else '☐ ') + label
        body.append(emitter.heading(label, len(opened), record['id']))
        if record.get('description'):
            body.append(_description(emitter, record['description'], source.path))
        for field in ('notes', 'acceptance_criteria', 'expected_scope', 'prerequisites',
                      'requirement_bindings', 'coverage_claims', 'relations'):
            if record.get(field):
                body.append(emitter.heading(field.replace('_', ' ').capitalize(), len(opened) + 1))
                items = record[field] if isinstance(record[field], list) else [record[field]]
                body.extend(emitter.paragraph(_value(item)) for item in items)
        displayed = {'display_id', 'title', 'description', 'notes', 'acceptance_criteria',
                     'expected_scope', 'prerequisites', 'requirement_bindings', 'coverage_claims', 'relations'}
        body.append('<details><summary>Plan metadata</summary>\n')
        for key in sorted(record):
            if key in displayed and (key in {'display_id', 'title', 'description'} or record.get(key)):
                continue
            body.append(emitter.paragraph(key + ': ' + _value(record[key])))
        body.append('</details>\n')
    body.extend('</section>\n' for _ in opened)
    body.extend(emitter.paragraph(k + ': ' + _value(v)) for k, v in metadata.items())
    return data, emitter.finish(records[0]['title'], ''.join(body), plan=True)
