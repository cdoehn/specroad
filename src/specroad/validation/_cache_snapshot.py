"""The validation snapshot contract. Inputs arrive authenticated by the private store."""
from hashlib import sha256
import json
import re

from ._cache_store import CacheMiss

_FORMAT = 'validation-units-v3'
_SHA = re.compile('[0-9a-f]{64}')


def digest(value):
    encoded = json.dumps(value, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()
    return sha256(encoded).hexdigest()


def _unique(items):
    values = dict(items)
    if len(values) != len(items):
        raise CacheMiss('incompatible')
    return values


def _invalid_constant(_):
    raise CacheMiss('incompatible')


def _snapshot(data, limit):
    encoder = json.JSONEncoder(separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    buffer = bytearray()
    for chunk in encoder.iterencode(data):
        encoded = chunk.encode()
        if len(encoded) > limit - len(buffer):
            raise CacheMiss('write_budget')
        buffer.extend(encoded)
    return buffer


def snapshot_bindings(model, inventory, policy, sources, tool):
    """Separate the authenticated file inputs from the plan-sensitive checks."""
    registry = model.language_registry
    # Bind profile composition, schema, language packs and
    # every configuration layer, including inherited selections.
    configurations = [(path, sha256(record.source_bytes).hexdigest())
                      for path, record in inventory.by_path.items()
                      if record.identity.artifact_type == 'configuration']
    local = digest([
        _FORMAT, tool, policy, sources, model.document_resources_sha256, configurations,
        sha256(model.profile.canonical_bytes).hexdigest(),
        None if registry is None else sha256(registry.source_bytes).hexdigest(),
    ])
    # All ordinary rows and completed evidence assessments also bind the plans.
    full = digest([local, model.resources_sha256]) if model.plan_sources else local
    return local, full


def decode_snapshot(raw, binding):
    data = json.loads(raw, object_pairs_hook=_unique,
                      parse_constant=_invalid_constant)
    if (type(data) is not dict or set(data) != {'format', 'binding', 'rows', 'evidence'}
            or data['format'] != _FORMAT or data['binding'] != binding
            or type(data['rows']) is not dict or type(data['evidence']) is not list
            or not all(type(key) is str and _SHA.fullmatch(key) for key in data['evidence'])
            or data['evidence'] != sorted(set(data['evidence']))):
        raise CacheMiss('incompatible')
    return data['rows'], set(data['evidence'])


def encode_snapshot(binding, dependencies, pending, completed, limit):
    data = {'format': _FORMAT, 'binding': binding,
            'rows': {p: [dependencies[p], row] for p, row in pending.items()},
            'evidence': sorted(completed)}
    return _snapshot(data, limit)
