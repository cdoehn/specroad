"""One shared incoming-resource path for native target and writer consumers."""
from .attachment_payloads import content
from .errors import ChangePlanError


def documents(model, operations):
    from ..validation import ModelDocument
    result = {}
    for op in operations:
        if op['op'] != 'attachment_add':
            continue
        raw = content(op)
        if raw is None:
            continue
        path = op['attachment']['path']
        previous = result.get(path, model.source_files.get(path))
        if previous is not None and previous != raw:
            raise ChangePlanError('attachment_payload_existing_conflict')
        result[path] = raw
    from .external_registry import documents as registry_documents
    return (*tuple(ModelDocument(path, raw) for path, raw in sorted(result.items())),
        *registry_documents(model, operations))
