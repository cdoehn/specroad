"""Large native gates retain all host forecasts without repeated-key expansion."""
from copy import deepcopy
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from dev.test_hosts import pool, profile_io
from dev.test_hosts.config import MAX_HOST_INPUT_BYTES, read_json
from dev.test_hosts.contract import validate_profile
from dev.test_hosts.profile_io import read_profile, write_profile
from test_remote_test_hosts_right import profile as small_profile
from verification_support import cpu_capacity


ENCODING = 'selected-key-alias-and-factored-forecasts-v1'


def wire(value):
    groups = {}
    for key, duration in value['estimates'].items():
        identity, _, host = key.rpartition('\n')
        groups.setdefault(identity, {})[host] = duration
    return dict(value, storage_encoding=ENCODING, estimates=groups,
                selected={n: None if n == i else i for n, i in value['selected'].items()})


def test_native_pool_above_flat_expansion_limit_preserves_all_five_host_forecasts(tmp_path, monkeypatch):
    root = tmp_path / 'source'
    for name in ('src/specroad', 'tests', 'tools', 'verification'):
        (root / name).mkdir(parents=True)
    capacity = root / 'tools/verification_support'
    capacity.mkdir()
    (capacity / '__init__.py').write_bytes(b'')
    shutil.copyfile(Path(cpu_capacity.__file__), capacity / 'cpu_capacity.py')
    (root / 'pyproject.toml').write_text('[project]\nname="factored-profile"\n')
    out = tmp_path / 'output'; out.mkdir()
    hosts = [f'synthetic-{i}' for i in range(5)]
    config = tmp_path / 'hosts.json'
    config.write_text(json.dumps({'format_version': 1, 'hosts': [dict(
        name=host, ssh=host, directory=str(tmp_path / host), workers=1) for host in hosts]}))
    for host in hosts:
        (tmp_path / host).mkdir(mode=0o700)
    env = {'packages': {'pytest-xdist': '3.8.0', 'execnet': '2.1.2'}}
    monkeypatch.setattr(pool, 'environment', lambda: env)
    monkeypatch.setattr(pool.shutil, 'which', lambda name: 'isolated-transport')
    class IsolatedTransport:
        # Run the original preparation/byte-verification programs on isolated
        # local directories. No SSH, credentials or installed test pool; the
        # independent real proxy regression covers actual worker execution.
        def __init__(self, host): pass
        def options(self): return []
        def copy(self, source, target): shutil.copytree(source, target, dirs_exist_ok=True)
        def python(self, script, *, executable=None):
            result = subprocess.run([sys.executable, '-I', '-B', '-'], input=script,
                capture_output=True, text=True, check=True, timeout=30)
            return json.loads(result.stdout)
    monkeypatch.setattr(pool, 'Transport', IsolatedTransport)
    monkeypatch.setattr(pool, 'check', lambda host, *a, **kw: dict(
        hostname=host.name, account=f'{hosts.index(host.name) + 1:064x}'))
    ids = [f'tests/test_subject.py::test_value[{i}-' + 'x' * 1700 + ']' for i in range(2500)]
    selected = {identity: identity for identity in ids}
    selected['tests/test_subject.py::test_mapped'] = 'separate-stable-id'
    measured = {identity + '\n' + host: float((i + h) % 17)
                for i, identity in enumerate(selected.values()) for h, host in enumerate(hosts)}
    snapshot = {'tests': [dict(test_id=identity, valid=True, duration_ns=i * 1_000_000)
                          for i, identity in enumerate(selected.values())]}
    original = deepcopy((selected, measured, snapshot))
    monkeypatch.setattr(pool, 'estimates', lambda *a: measured)
    profile, path = pool.prepare_pool(root, out, config, selected, snapshot, 1)
    assert len(json.dumps(profile, sort_keys=True).encode()) > 2 * MAX_HOST_INPUT_BYTES
    assert 0 < path.stat().st_size <= MAX_HOST_INPUT_BYTES
    assert path.stat().st_mode & 0o777 == 0o600
    assert read_json(path)['storage_encoding'] == ENCODING
    restored = read_profile(path)
    assert restored == profile
    assert pool.public_proof(restored) == pool.public_proof(profile)
    assert restored['selected'] == selected and len(restored['workers']) == 5
    assert len(restored['estimates']) == 12505
    assert restored['estimates'] == measured
    assert restored['baseline'] == {row['test_id']: row['duration_ns'] / 1e9 for row in snapshot['tests']}
    for identity in selected.values():
        for host in hosts:
            assert restored['estimates'].get(identity + '\n' + host) == measured[identity + '\n' + host]
    assert restored['estimates'].get('missing\nsynthetic-0') is None
    assert (selected, measured, snapshot) == original
    rewritten = tmp_path / 'rewritten.json'
    write_profile(rewritten, restored)
    assert read_profile(rewritten) == restored
    assert rewritten.stat().st_size <= MAX_HOST_INPUT_BYTES


@pytest.mark.parametrize('empty', [False, True])
def test_factored_lookup_preserves_escaped_and_distinct_ids_and_numeric_values(tmp_path, empty):
    value = small_profile()
    node = 'tests/test_subject.py::test_ä[quote"\\]'
    value['selected'][node] = node
    value['baseline'][node] = 1.125
    value['estimates'] = {} if empty else {'case\nsample': 259200, node + '\nsample': -0.0}
    original = deepcopy(value)
    path = tmp_path / 'profile.json'; path.write_text(json.dumps(wire(value)))
    restored = read_profile(path)
    assert restored == original
    assert sorted(restored['estimates'].items()) == sorted(original['estimates'].items())
    assert set(restored['estimates']) == set(original['estimates'])
    for key in (None, '', 'sample', 'case\nforeign', 'missing\nsample'):
        with pytest.raises(KeyError): restored['estimates'][key]
    if not empty:
        assert math.copysign(1.0, restored['estimates'][node + '\nsample']) == -1.0
        value['estimates'][node + '\nsample'] = 123
        assert restored == original
    write_profile(path, restored)
    assert read_profile(path) == original


@pytest.mark.parametrize('fault', ['groups-list', 'row-list', 'empty-row', 'unknown-id',
    'unknown-host', 'boolean', 'negative', 'too-large', 'text', 'nan', 'infinity',
    'extra-field', 'source', 'duplicate-host', 'duplicate-identity', 'duplicate-selected',
    'selection-list', 'null-without-encoding', 'unknown-encoding', 'utf16'])
def test_factored_profiles_reject_malformed_and_unbound_inputs(tmp_path, fault):
    value = small_profile(); value['estimates'] = {'case\nsample': 1.25}
    encoded = wire(value)
    if fault == 'groups-list': encoded['estimates'] = []
    elif fault == 'row-list': encoded['estimates']['case'] = []
    elif fault == 'empty-row': encoded['estimates']['case'] = {}
    elif fault == 'unknown-id': encoded['estimates'] = {'unselected': {'sample': 1.25}}
    elif fault == 'unknown-host': encoded['estimates']['case'] = {'foreign': 1.25}
    elif fault in ('boolean', 'negative', 'too-large', 'text', 'nan', 'infinity'):
        encoded['estimates']['case']['sample'] = {'boolean': True, 'negative': -1,
            'too-large': 259201, 'text': '1', 'nan': float('nan'), 'infinity': float('inf')}[fault]
    elif fault == 'extra-field': encoded['ignored'] = True
    elif fault == 'source': encoded['source_sha256'] = 'wrong'
    elif fault == 'duplicate-selected': encoded['selected']['tests/test_x.py::test_other'] = 'case'
    elif fault == 'selection-list': encoded['selected'] = []
    elif fault == 'null-without-encoding':
        encoded.pop('storage_encoding'); encoded['selected'] = {'tests/test_x.py::test_a': None}
    elif fault == 'unknown-encoding': encoded['storage_encoding'] = 'unknown'
    raw = json.dumps(encoded)
    if fault == 'duplicate-host': raw = raw.replace('"sample": 1.25', '"sample": 1.25, "sample": 2')
    elif fault == 'duplicate-identity':
        raw = raw.replace('"estimates": {', '"estimates": {"case": {"sample": 2}, ')
    path = tmp_path / 'profile.json'
    path.write_bytes(raw.encode('utf-16' if fault == 'utf16' else 'utf-8'))
    with pytest.raises(ValueError): read_profile(path)


@pytest.mark.parametrize('empty', [False, True])
def test_factored_retained_budget_is_exact_including_all_fields_and_escaping(tmp_path, monkeypatch, empty):
    value = small_profile()
    node = 'tests/test_subject.py::test_ä[quote"\\]'
    value['selected'][node] = node
    value['estimates'] = {} if empty else {node + '\nsample': 1.125}
    encoded = wire(value)
    retained = {k: v for k, v in encoded.items() if k != 'storage_encoding'}
    retained['selected'] = value['selected']
    expected = len(json.dumps(retained, sort_keys=True).encode('utf-8'))
    path = tmp_path / 'profile.json'; path.write_text(json.dumps(encoded))
    monkeypatch.setattr(profile_io, 'MAX_EXPANDED_PROFILE_BYTES', expected)
    restored = read_profile(path)
    assert restored == value
    write_profile(path, restored)
    original = path.read_bytes()
    monkeypatch.setattr(profile_io, 'MAX_EXPANDED_PROFILE_BYTES', expected - 1)
    with pytest.raises(ValueError): read_profile(path)
    with pytest.raises(ValueError): write_profile(path, restored)
    assert path.read_bytes() == original


@pytest.mark.parametrize('fault', ['linked', 'oversized', 'directory'])
def test_factored_reader_keeps_native_file_guards(tmp_path, fault):
    target = tmp_path / 'target.json'; target.write_text(json.dumps(wire(small_profile())))
    path = tmp_path / 'profile.json'
    if fault == 'linked': path.symlink_to(target)
    elif fault == 'directory': path.mkdir()
    else:
        with path.open('wb') as stream: stream.truncate(MAX_HOST_INPUT_BYTES + 1)
    with pytest.raises(ValueError): read_profile(path)


@pytest.mark.parametrize('fault', ['selection', 'host'])
def test_retained_forecasts_remain_bound_after_profile_mutation(tmp_path, fault):
    value = small_profile(); value['estimates'] = {'case\nsample': 1.25}
    path = tmp_path / 'profile.json'; path.write_text(json.dumps(wire(value)))
    restored = read_profile(path)
    if fault == 'selection': restored['selected'] = {'tests/test_x.py::test_other': 'different'}
    else: restored['workers']['gw0']['host'] = 'different'
    with pytest.raises(ValueError): validate_profile(restored)


def test_unrepresentable_forecasts_are_never_dropped_to_fit(tmp_path, monkeypatch):
    value = small_profile(); value['estimates'] = {'unselected\nsample': 1.25}
    monkeypatch.setattr(profile_io, 'MAX_HOST_INPUT_BYTES', 1)
    path = tmp_path / 'profile.json'; path.write_bytes(b'previous profile')
    with pytest.raises(ValueError): write_profile(path, value, factor_forecasts=True)
    assert path.read_bytes() == b'previous profile'


def test_runtime_rows_fit_and_rewrite_without_losing_any_durations(tmp_path, monkeypatch):
    value = small_profile()
    node = 'tests/test_subject.py::test_ä[quote"\\' + 'x' * 160 + ']'
    value['selected'].update({node: node, 'tests/test_s.py::test_b': 'base-only',
                              'tests/test_s.py::test_h': 'host-only'})
    value['baseline'].update({node: -0.0, 'base-only': 0})
    value['estimates'] = {'case\nsample': 0.25, node + '\nsample': 259200, 'host-only\nsample': 0}
    expected = wire(value)
    expected.update(storage_encoding='selected-key-alias-and-runtime-rows-v1',
                    baseline={'base-only': 0}, estimates={
                        'case': [1.0, {'sample': 0.25}],
                        node: [-0.0, {'sample': 259200}],
                        'host-only': [None, {'sample': 0}]})
    raw = json.dumps(expected, sort_keys=True, separators=(',', ':')).encode('utf-8')
    retained = dict(value, estimates=wire(value)['estimates'])
    retained_size = len(json.dumps(retained, sort_keys=True).encode('utf-8'))
    monkeypatch.setattr(profile_io, 'MAX_HOST_INPUT_BYTES', len(raw))
    monkeypatch.setattr(profile_io, 'MAX_EXPANDED_PROFILE_BYTES', retained_size)
    path = tmp_path / 'host-run.json'
    with pytest.raises(ValueError):
        write_profile(path, value)
    write_profile(path, value, factor_forecasts=True)
    assert path.read_bytes() == raw
    restored = read_profile(path)
    assert restored == value
    assert pool.public_proof(restored) == pool.public_proof(value)
    assert math.copysign(1, restored['baseline'][node]) == -1
    assert type(restored['estimates']['host-only\nsample']) is int
    write_profile(path, restored)
    assert path.read_bytes() == raw
    with monkeypatch.context() as bounds:
        bounds.setattr(profile_io, 'MAX_HOST_INPUT_BYTES', len(raw) - 1)
        with pytest.raises(ValueError):
            write_profile(path, restored)
    monkeypatch.setattr(profile_io, 'MAX_EXPANDED_PROFILE_BYTES', retained_size - 1)
    with pytest.raises(ValueError):
        read_profile(path)
    with pytest.raises(ValueError):
        write_profile(path, value, factor_forecasts=True)
    assert path.read_bytes() == raw


def test_runtime_rows_reject_ambiguous_or_malformed_measurements(tmp_path):
    encoded = wire(small_profile())
    encoded['storage_encoding'] = 'selected-key-alias-and-runtime-rows-v1'
    path = tmp_path / 'host-run.json'
    valid_group = {'sample': 1.25}
    for rows, baseline in (
            ([], {}), ({}, []),
            ({'case': valid_group}, {}), ({'case': [valid_group]}, {}),
            ({'case': [None, valid_group, 0]}, {}),
            ({'case': [None, valid_group]}, {'case': 0}),
            ({'case': [False, valid_group]}, {}), ({'case': [-1, valid_group]}, {}),
            ({'case': [1, {}]}, {}), ({'case': [1, {'foreign': 0}]}, {}),
            ({'unknown-id': [None, valid_group]}, {})):
        path.write_text(json.dumps(dict(encoded, estimates=rows, baseline=baseline)))
        with pytest.raises(ValueError):
            read_profile(path)
