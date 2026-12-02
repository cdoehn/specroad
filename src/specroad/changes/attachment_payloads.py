"""Explicit immutable incoming attachment bytes, bound by their operation."""
import base64
import binascii
from hashlib import sha256
from ..model.attachments import AttachmentDescriptor
from .errors import ChangePlanError


def content(operation):
    if 'content_base64' not in operation:
        return None
    try:
        encoded = operation['content_base64']
        raw = base64.b64decode(encoded, validate=True)
        if base64.b64encode(raw).decode('ascii') != encoded:
            raise ValueError('noncanonical')
    except (ValueError, TypeError, binascii.Error) as error:
        raise ChangePlanError('attachment_payload_base64_required') from error
    descriptor = AttachmentDescriptor.from_data(operation['attachment'])
    if len(raw) != descriptor.size or sha256(raw).hexdigest() != descriptor.sha256:
        raise ChangePlanError('attachment_payload_binding_mismatch')
    return raw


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
