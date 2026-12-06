"""Shared plan formats, MIME types and filename defaults."""
from pathlib import PurePosixPath


DOCUMENT_FORMATS = ('markdown', 'html')
OFFICE_FILTERS = {'pdf': 'pdf:writer_pdf_Export', 'docx': 'docx:Office Open XML Text'}
PLAN_FORMATS = (*DOCUMENT_FORMATS, 'json', 'csv', *OFFICE_FILTERS)
MEDIA_TYPES = {'html': 'text/html', 'markdown': 'text/markdown', 'json': 'application/json', 'csv': 'text/csv',
    'pdf': 'application/pdf', 'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}


def plan_format(explicit, output):
    if explicit is not None:
        return explicit
    suffix = PurePosixPath(output).suffix.lower()[1:] if output else ''
    if suffix == 'md':
        return 'markdown'
    return suffix if suffix in PLAN_FORMATS else 'html'


def plan_heading(record, checked, unchecked):
    label = '[' + record['display_id'] + '] ' + record['title']
    if 'implemented' in record:
        return (checked if record['implemented'] else unchecked) + ' ' + label
    return label
