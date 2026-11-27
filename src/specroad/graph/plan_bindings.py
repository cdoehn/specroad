"""Requirement revision/context comparisons shared by passive plan observations."""
from ..model.canonical import canonical_json_bytes
from .relations import SourceRelations
from .review_context_values import EndpointReviewContext


def requirement_contexts(values):
    """Retain ambiguity instead of silently choosing a duplicate target."""
    grouped = {}
    for value in values:
        if value.get('artifact_type') == 'requirement':
            record = SourceRelations(canonical_json_bytes(value))
            grouped.setdefault(record.identity.id, []).append(EndpointReviewContext(record))
    return grouped


def binding_reason(binding, contexts):
    found = contexts.get(binding['requirement_id'], [])
    if len(found) != 1:
        return 'requirement_missing' if not found else 'requirement_ambiguous'
    current = found[0]
    if (binding['requirement_revision'] != current.revision
            or binding['requirement_context_sha256'] != current.context_sha256):
        return 'requirement_binding_stale'
    return None
