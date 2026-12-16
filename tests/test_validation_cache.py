"""Small independent comparisons on the same live model and native CLI."""
from hashlib import sha256
from unittest.mock import patch

import pytest

from specroad.bundles import partial_validation
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.contracts import CommandUsageError
from specroad.cli.requests import CommandRequest
from specroad.cli.self_description import describe_command
from specroad.model._schema import validate_builtin
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.errors import ModelError
from specroad.model.paths import artifact_path
from specroad.model.schema_catalog import SchemaCatalog
from support import validation_reference_command as original
from support.read_only import inventory
from support.reference_project import records, write
from test_evidence_jobs import _sample


@pytest.fixture(autouse=True)
def isolated_state(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))


def _validate(root, *flags):
    response = execute(['validate', '--strict', '--format', 'json', *flags], cwd=root).result
    body = response.as_dict()
    counters = body['summary'].pop('validation_cache', None)
    return (response.exit_code, response.complete, jcs(body)), counters


def _baseline(root, *flags):
    with patch.object(partial_validation, 'validate_command', original.validate_command):
        report, counters = _validate(root, *flags)
        assert counters is None
        return report


def _cached(project, mode, cache, expected, *args):
    report, counters = _validate(project, '--cache', mode, '--cache-dir', str(cache), *args)
    assert report == expected
    assert counters['mode'] == mode
    return counters


def _phase(counters, name):
    start, end = [event for event in counters['phases'] if event['phase'] == name]
    assert (start['event'], end['event']) == ('start', 'end')
    assert start['total'] == end['total'] == end['done'] == end['hits'] + end['recomputed']
    return end


def test_persistent_reuse_preserves_full_report_and_rereads_same_size_edits(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'external'
    values = records(1)
    write(project, values)
    before = inventory(project)
    expected = _baseline(project)
    assert expected[:2] == (0, True)
    assert _validate(project)[0] == expected
    _cached(project, 'off', cache, expected)
    _cached(project, 'read', cache, expected)
    assert not cache.exists() and not (tmp_path / 'state').exists()
    cold = _cached(project, 'read-write', cache, expected)
    assert cold['published'] and _phase(cold, 'artifacts')['recomputed'] == len(values)
    saved = inventory(cache), inventory(tmp_path / 'state')
    warm = _cached(project, 'read', cache, expected)
    assert _phase(warm, 'artifacts')['hits'] == len(values)
    assert _phase(warm, 'contexts')['hits'] == len(values)
    assert inventory(project) == before

    block = values[2]
    path = project / artifact_path(block['artifact_type'], block['id'], 'SR')
    old = block['relations'][0]['target'].encode()
    original_bytes = path.read_bytes()
    assert original_bytes.count(old) == 1
    path.write_bytes(original_bytes.replace(old, b'SR-REQ-' + b'9' * 26))
    changed = _baseline(project)
    assert changed[0] == 3 and b'invalid_artifact_reference' in changed[2]
    _cached(project, 'read', cache, changed)
    assert (inventory(cache), inventory(tmp_path / 'state')) == saved


def test_reuse_evidence_only_for_the_exact_record_and_subject_inputs(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'external'
    requirement, contract, first, second = _sample()
    write(project, [*records(0)[:2], requirement, contract, first, second])
    args = ('--jobs', '2')
    expected = _baseline(project, *args)
    assert expected[:2] == (0, True)
    cold = _cached(project, 'read-write', cache, expected, *args)
    assert _phase(cold, 'evidence')['recomputed'] == 2 and cold['published']
    warm = _cached(project, 'read', cache, expected, *args)
    assert _phase(warm, 'evidence')['hits'] == 2

    def change(record, field, value):
        path = project / artifact_path(record['artifact_type'], record['id'], 'SR')
        path.write_bytes(jcs({**record, field: value}))
        now = _baseline(project, *args)
        assert now[:2] == (0, True) and now != expected
        return _phase(_cached(project, 'read', cache, now, *args), 'evidence')

    assert change(second, 'producer', {**second['producer'], 'producer_id': 'other-ci'})['hits'] == 1
    assert change(contract, 'procedure', ['Inspect the revised inputs'])['hits'] == 0


def test_untrusted_or_overlapping_storage_never_changes_the_decision(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'external'
    write(project, records(0))
    before = inventory(project)
    expected = _baseline(project)
    denied = _cached(project, 'read-write', project / 'cache', expected)
    assert denied['status'] == 'overlap' and inventory(project) == before
    assert _cached(project, 'read-write', cache, expected)['published']
    snapshot, = cache.iterdir()
    snapshot.write_bytes(b'{}')
    (cache / 'supplied.sha256').write_bytes(sha256(b'{}').digest())
    saved = inventory(cache)
    ignored = _cached(project, 'read', cache, expected)
    assert ignored['status'] == 'untrusted' and not ignored['published']
    assert inventory(cache) == saved and inventory(project) == before


def test_cache_effects_require_explicit_selection_in_both_entry_points(tmp_path):
    registry = builtin_registry()
    for argv, scope in (([], 'none'), (['--cache', 'read'], 'none'),
                        (['--cache', 'read-write', '--cache-dir', 'outside'], 'external_output')):
        command = registry.parse(['validate', *argv]).command
        assert command.effect_scope.value == scope
    for option in ({'--cache': 'read-write'}, {'--cache-dir': 'outside'}, {'--cache': 'on'}):
        flag, value = next(iter(option.items()))
        assert execute(['validate', flag, value], cwd=tmp_path).result.exit_code == 2
        request = {'command_id': 'validate', 'options': option}
        assert execute_request(request, cwd=tmp_path).result.exit_code == 2
    assert not list(tmp_path.iterdir())


def test_cache_request_schema_matches_binding_for_each_mode():
    registry = builtin_registry()
    description = describe_command(registry, 'validate')
    resource = SchemaCatalog(registry).get(description['request_schema']['$id'])
    assert resource.schema == description['request_schema']
    writer, = description['variants']
    for options, scope in (
        ({}, 'none'),
        ({'--cache': 'off'}, 'none'),
        ({'--cache': 'off', '--cache-dir': 'outside'}, 'none'),
        ({'--cache': 'read'}, 'none'),
        ({'--cache': 'read', '--cache-dir': 'outside'}, 'none'),
        ({'--cache': 'read-write', '--cache-dir': 'outside'}, 'external_output'),
        ({'--cache-dir': 'outside'}, None),
        ({'--cache': 'read-write'}, None),
        ({'--cache': 'on', '--cache-dir': 'outside'}, None),
        ({'--cache': 'read', '--partial': True, '--changed-only': True}, None),
    ):
        request = CommandRequest('validate', options)
        document = request.as_dict()
        if scope is None:
            with pytest.raises(ModelError):
                resource.validate(document)
            with pytest.raises(CommandUsageError):
                registry.bind_request(request)
        else:
            resource.validate(document)
            assert registry.bind_request(request).command.effect_scope.value == scope
        if scope == 'external_output':
            validate_builtin(document, writer['request_schema'])
        else:
            with pytest.raises(ModelError):
                validate_builtin(document, writer['request_schema'])
