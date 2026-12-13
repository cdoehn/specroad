"""Versioned common-field JSON Schema resources for the registered Core artifact types.

These are explicitly COMMON-FIELD schemas, not complete artifact validation.
Type-specific fields, profile/graph rules and lifecycle authorization are later
layers. No caller may use this layer alone to approve or publish an artifact.
The resources are generated from trusted Python data so all Core distributions
ship the exact same schemas without optional data-file installation steps.
"""

from ._schema import _validate_native
from .configuration import _json_values
from .versions import SCHEMA_VERSION, PLAN_TYPES
from .errors import ModelError
from .relation_fields import relation_identity_fields
from .audit_fields import audit_definitions
from .metadata_fields import metadata_schemas, extensions_schema
from .artifact_types import ArtifactType, artifact_type, artifact_types
from .attachments import mutable_attachment_owner, descriptor_schema, declarations

DIALECT = "https://json-schema.org/draft/2020-12/schema"
VALIDATION_SCOPE = "common_fields_only"
COMMON_REQUIRED = (
    "schema_version", "id", "id_scheme", "artifact_type", "title", "maturity",
    "revision", "created_at", "updated_at", "created_by", "updated_by", "relations", "extensions",
)
MATURITIES = ("draft", "proposed", "in_review", "approved", "rejected", "superseded", "retired")
# Read selectors include specialized states; generic transition schemas
# deliberately retain MATURITIES and cannot write a Proposal Apply state.
ALL_MATURITIES = (*MATURITIES, "applied")
LANGUAGE_REQUIRED = frozenset({"requirement", "document", "term"}) | PLAN_TYPES


def artifact_maturities(kind):
    """Common stored vocabulary; record coupling and authorization stay separate."""
    return ALL_MATURITIES if kind == "proposal" else MATURITIES


def _version(version, supported=SCHEMA_VERSION):
    if type(version) is not str or version != supported:
        raise ModelError("unsupported_schema_version", pointer="/schema_version",
                         highest_supported=supported)


def _definitions():
    return audit_definitions()

def _properties(kind):
    text = {"$ref": "#/$defs/text"}
    actor = {"$ref": "#/$defs/actor"}
    return {
        **({'attachments': {'type': 'array', 'items': descriptor_schema()}} if mutable_attachment_owner(kind) else {}),
        "schema_version": {"const": artifact_type(kind).schema_version}, "id": dict(text),
        "id_scheme": {"enum": ["random128-v1", "legacy-sequential-v1"]},
        "artifact_type": {"const": kind}, "title": dict(text),
        # Only the Proposal Apply contract adds a type-specific terminal maturity.
        "maturity": {"enum": list(artifact_maturities(kind))}, "revision": {"type": "integer", "minimum": 1},
        "created_at": {"$ref": "#/$defs/utc"}, "updated_at": {"$ref": "#/$defs/utc"},
        "created_by": dict(actor), "updated_by": dict(actor),
        "language": {"type": "string", "format": "bcp47"}, "text_direction": {"enum": ["ltr", "rtl", "auto"]},
        "owner": {"anyOf": [dict(text), dict(actor)]},
        "tags": {"type": "array", "items": {"type": "string"},
                 "x-specroad-merge": {"kind": "set", "key": ""}},
        "applicability": {"type": "object"},
        "relations": {"type": "array", "items": {
            "allOf": [relation_identity_fields()],
            "properties": {"extensions": extensions_schema()}}},
        "provenance": {"type": "array", "items": {"type": "object"}},
        "external_identities": {"type": "array", "items": {"type": "object"}},
        **metadata_schemas(),
    }


def artifact_common_schema(kind, version=...):
    """Return an independent, JSON-serializable Draft 2020-12 schema resource."""
    item = artifact_type(kind)
    _version(item.schema_version if version is ... else version, item.schema_version)
    required = list(COMMON_REQUIRED)
    if kind in LANGUAGE_REQUIRED:
        required.append("language")
    # The schema binds the identity grammar to BOTH artifact kind and id_scheme.
    base = r"[A-Z][A-Z0-9]{1,7}-" + item.prefix + "-"
    branches = []
    for scheme, token in (("random128-v1", r"[0-7][0-9A-HJKMNP-TV-Z]{25}"),
                          ("legacy-sequential-v1", r"[0-9]{4}")):
        if kind in PLAN_TYPES and scheme == "legacy-sequential-v1":
            continue
        branches.append({"properties": {"id_scheme": {"const": scheme, "deprecated": scheme == "legacy-sequential-v1",
                               "description": "Legacy identities remain readable; new identities require random128-v1."},
                           "id": {"type": "string", "pattern": "^(?:" + base + token + r")(?![\s\S])"}}})
    return {"$schema": DIALECT, "$id": item.schema_id,
            "description": "Common stored fields for " + kind + "; type, graph and lifecycle checks are separate.",
            "$comment": "Common fields only. Never sufficient for approval, authoring or publication.",
            "x-specroad-validation-scope": VALIDATION_SCOPE,
            "type": "object", "required": required, "properties": _properties(kind),
            "$defs": _definitions(), "anyOf": branches, "additionalProperties": True}


def validate_common_fields(value, *, expected_type=None):
    """Check only the common layer, never infer a complete artifact or success."""
    if type(value) is not dict:
        raise ModelError("object_required")
    try:
        _json_values(value)
    except RecursionError as error:
        raise ModelError("unsupported_json_nesting") from error
    item = artifact_type(value.get("artifact_type"))
    _version(value.get("schema_version"), item.schema_version)
    if expected_type is not None and item != artifact_type(expected_type):
        raise ModelError("artifact_type_mismatch", pointer="/artifact_type")
    try:
        _validate_native(value, artifact_common_schema, item.artifact_type, item.schema_version)
        if mutable_attachment_owner(item.artifact_type) and 'attachments' in value:
            declarations(value)
    except RecursionError as error:
        raise ModelError("unsupported_json_nesting") from error
