"""Immutable, source-bound relation values. No writer or adjacency indices."""

from dataclasses import dataclass, field
import json
from ..model.errors import ModelError
from ..model.identity_values import ArtifactIdentity, artifact_identity
from ..model.relation_values import RelationIdentity
from ..storage.artifact_common import _check_common
from ..storage.json_reader import parse_json_object
from ._relation_validation import KEY_FIELDS, _validate_fields

@dataclass(frozen=True, init=False)
class Relation:
    source: ArtifactIdentity
    _encoded: bytes
    identity: RelationIdentity = field(repr=False, hash=False)
    type: str = field(repr=False, hash=False)
    target: str = field(repr=False, hash=False)
    key: tuple = field(repr=False, hash=False)

    def __init__(self, source, value):
        if type(source) is not ArtifactIdentity:
            raise ModelError("artifact_identity_required")
        identity = _validate_fields(value)
        # Validate before encoding: do not run conversion hooks of foreign objects.
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "_encoded", encoded)
        # Only immutable fields survive here. Nested JSON stays in the owned bytes.
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "type", value["type"])
        object.__setattr__(self, "target", value["target"])
        object.__setattr__(self, "key", (source.id,) + tuple(value[name] for name in KEY_FIELDS))

    @property
    def data(self):
        return json.loads(self._encoded)


@dataclass(frozen=True, init=False)
class SourceRelations:
    """Original artifact bytes and validated edges stored only at that source.

    The common envelope and relation fields are checked. Target existence,
    permitted type pairs, graph cycles and lifecycle authority are separate.
    """
    source_bytes: bytes
    identity: ArtifactIdentity
    relations: tuple
    path: str | None
    validation_scope: str

    def __init__(self, raw, *, expected_type=None, path=None):
        self._bind(raw, parse_json_object(raw, path=path), expected_type, path)

    @classmethod
    def _from_parsed_document(cls, document, value):
        """Only for the validation reader with its own strict parse of this document."""
        record = object.__new__(cls)
        record._bind(document.content, value, None, document.path)
        return record

    def _bind(self, raw, value, expected_type, path):
        _check_common(value, expected_type, path)
        identity = artifact_identity(value)
        relations = []
        seen = set()
        for index, data in enumerate(value["relations"]):
            try:
                relation = Relation(identity, data)
                if relation.identity.id in seen:
                    raise ModelError("duplicate_relation_id", pointer="/relation_id")
            except ModelError as error:
                error.path = path
                error.pointer = "/relations/" + str(index) + error.pointer
                raise
            seen.add(relation.identity.id)
            relations.append(relation)
        object.__setattr__(self, "source_bytes", raw)
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "relations", tuple(relations))
        object.__setattr__(self, "path", path)
        object.__setattr__(self, "validation_scope", "relation_fields_only")

    @classmethod
    def from_legacy(cls, original):
        from ..migration.legacy_manifest import LegacyArtifact
        if type(original) is not LegacyArtifact:
            raise ModelError('legacy_original_required')
        result = object.__new__(cls)
        values = dict(source_bytes=original.source_bytes, identity=original.identity,
            relations=tuple(Relation(original.identity, row) for row in original.navigation['relations']),
            path=original.path, validation_scope=original.validation_scope)
        for name, value in values.items():
            object.__setattr__(result, name, value)
        return result

    @property
    def storage_class(self):
        return ('legacy_immutable' if self.validation_scope == 'qualified_reference01_original_and_manifest'
                else 'current')

    @property
    def data(self):
        return parse_json_object(self.source_bytes, path=self.path)


