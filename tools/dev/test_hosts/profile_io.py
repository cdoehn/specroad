"""Lossless bounded storage for selections and host-specific runtime forecasts."""
import json
import math
from pathlib import Path

from .config import MAX_HOST_INPUT_BYTES, read_json
from .contract import validate_profile
from .forecast_mapping import Forecasts

ENCODING = 'selected-key-alias-v1'
FORECAST_ENCODING = 'selected-key-alias-and-forecasts-v1'
FACTORED_ENCODING = 'selected-key-alias-and-factored-forecasts-v1'
RUNTIME_ROWS_ENCODING = 'selected-key-alias-and-runtime-rows-v1'
# The existing selection-key aliases already allow at most twice the input
# size after expansion. The additional codec keeps that same upper bound.
MAX_EXPANDED_PROFILE_BYTES = 2 * MAX_HOST_INPUT_BYTES


def expand_forecasts(value):
    estimates = value.get('estimates')
    if type(estimates) is not dict:
        raise ValueError('Invalid grouped runtime forecasts')
    base = dict(value, estimates={})
    validate_profile(base)
    identities = set(base['selected'].values())
    hosts = {row['host'] for row in base['workers'].values()}
    size = len(json.dumps(base, sort_keys=True).encode('utf-8'))
    if size > MAX_EXPANDED_PROFILE_BYTES:
        raise ValueError('Oversized expanded host profile')
    restored = {}
    for identity, values in estimates.items():
        if identity not in identities or type(values) is not dict or not values:
            raise ValueError('Unbound grouped runtime forecast')
        for host, duration in values.items():
            if (host not in hosts or type(duration) not in (int, float)
                    or not 0 <= duration <= 259200 or not math.isfinite(duration)):
                raise ValueError('Invalid grouped runtime forecast')
            key = identity + '\n' + host
            # Account before allocating the expanded mapping. JSON escaping,
            # UTF-8 and separators count; no compressed or recursive payload.
            size += (len(json.dumps(key).encode('utf-8')) + len(json.dumps(duration))
                     + (4 if restored else 2))
            if size > MAX_EXPANDED_PROFILE_BYTES:
                raise ValueError('Oversized expanded host profile')
            restored[key] = duration
    return dict(base, estimates=restored)


def group_forecasts(profile):
    if type(profile['estimates']) is Forecasts:
        return profile['estimates'].grouped()
    identities = set(profile['selected'].values())
    hosts = {row['host'] for row in profile['workers'].values()}
    grouped = {}
    for key, duration in profile['estimates'].items():
        identity, separator, host = key.rpartition('\n')
        if not separator or identity not in identities or host not in hosts:
            # Historical free-form forecast keys retain their old encoding;
            # they are never silently discarded or reinterpreted.
            return None
        grouped.setdefault(identity, {})[host] = duration
    return grouped


def retain_forecasts(value):
    """Check the whole retained representation without expanding forecast keys."""
    groups = value.get('estimates')
    base = dict(value, estimates={})
    validate_profile(base)
    size = 0
    # Count before allocating the view, including JSON escapes and separators.
    for part in json.JSONEncoder(sort_keys=True).iterencode(value):
        size += len(part.encode('utf-8'))
        if size > MAX_EXPANDED_PROFILE_BYTES:
            raise ValueError('Oversized retained host profile')
    forecasts = Forecasts(groups, set(base['selected'].values()),
                          {row['host'] for row in base['workers'].values()})
    return dict(base, estimates=forecasts)


def factored_storage(profile):
    groups = group_forecasts(profile)
    if groups is None:
        raise ValueError('Unbound factored runtime forecasts')
    # Same 32 MB ceiling for the actual retained representation. There is no
    # expansion into the historical repeated identity/host dictionary.
    retain_forecasts(dict(profile, estimates=groups))
    return dict(profile, storage_encoding=FACTORED_ENCODING, estimates=groups,
                selected={node: None if node == identity else identity
                          for node, identity in profile['selected'].items()})


def compact_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')


def factored_bytes(profile):
    stored = factored_storage(profile)
    raw = compact_bytes(stored)
    if len(raw) <= MAX_HOST_INPUT_BYTES:
        return raw
    # Most measured tests have both a general duration and host forecasts.
    # Keep one keyed row per forecast group; standalone baselines keep their keys.
    groups, baseline = stored['estimates'], stored['baseline']
    stored['storage_encoding'] = RUNTIME_ROWS_ENCODING
    stored['estimates'] = {identity: [baseline.get(identity), forecasts]
                           for identity, forecasts in groups.items()}
    stored['baseline'] = {identity: duration for identity, duration in baseline.items()
                          if identity not in groups}
    return compact_bytes(stored)


def unpack_runtime_rows(value):
    rows, standalone = value.get('estimates'), value.get('baseline')
    if type(rows) is not dict or type(standalone) is not dict:
        raise ValueError('Invalid runtime rows or baseline map')
    groups, baseline = {}, dict(standalone)
    for identity, row in rows.items():
        if type(row) is not list or len(row) != 2 or identity in standalone:
            raise ValueError('Invalid or overlapping runtime row')
        duration, forecasts = row
        groups[identity] = forecasts
        if duration is not None:
            baseline[identity] = duration
    return dict(value, estimates=groups, baseline=baseline)


def read_profile(path):
    value = read_json(path, strict=True)
    if isinstance(value, dict) and 'storage_encoding' in value:
        encoding = value.pop('storage_encoding')
        encodings = (ENCODING, FORECAST_ENCODING, FACTORED_ENCODING, RUNTIME_ROWS_ENCODING)
        if encoding not in encodings or not isinstance(value.get('selected'), dict):
            raise ValueError('Invalid host profile storage encoding')
        # None refers only to this entry's key, never to another input/path.
        # Reusing the parsed string avoids recursive or unbounded expansion.
        value['selected'] = {node: node if identity is None else identity
                             for node, identity in value['selected'].items()}
        if encoding == FORECAST_ENCODING:
            value = expand_forecasts(value)
        elif encoding == FACTORED_ENCODING:
            value = retain_forecasts(value)
        elif encoding == RUNTIME_ROWS_ENCODING:
            value = retain_forecasts(unpack_runtime_rows(value))
    return validate_profile(value)


def write_profile(path, profile, *, factor_forecasts=False):
    validate_profile(profile)
    if type(profile['estimates']) is Forecasts:
        return _write_profile(path, factored_bytes(profile))
    raw = json.dumps(profile, sort_keys=True).encode('utf-8')
    expanded_size = len(raw)
    if len(raw) > MAX_HOST_INPUT_BYTES:
        stored = dict(profile, storage_encoding=ENCODING,
                      selected={node: None if node == identity else identity
                                for node, identity in profile['selected'].items()})
        raw = compact_bytes(stored)
    if len(raw) > MAX_HOST_INPUT_BYTES and expanded_size <= MAX_EXPANDED_PROFILE_BYTES:
        grouped = group_forecasts(profile)
        if grouped is not None:
            stored.update(storage_encoding=FORECAST_ENCODING, estimates=grouped)
            raw = compact_bytes(stored)
    if len(raw) > MAX_HOST_INPUT_BYTES and factor_forecasts:
        raw = factored_bytes(profile)
    return _write_profile(path, raw)


def _write_profile(path, raw):
    if len(raw) > MAX_HOST_INPUT_BYTES:
        raise ValueError('Unsafe or oversized host input')
    path = Path(path)
    path.write_bytes(raw)
    path.chmod(0o600)
