"""Small external observations that cannot be certified by a warm model cache."""
from hashlib import sha256
import os

import pytest

from specroad.cli.application import execute
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support.model import put
from support.read_only import inventory
from support.records import record_value
from support.reference_project import records, write
from support.relations import aid
from test_evidence_jobs import _sample
from test_validation_cache import _baseline, _cached, _phase


@pytest.fixture(autouse=True)
def isolated_state(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))


def _result(project, mode, cache, *args):
    flags = ['--cache', mode]
    if mode != 'off':
        flags.extend(['--cache-dir', str(cache)])
    outcome = execute(['validate', '--strict', '--format', 'json', *args, *flags], cwd=project).result
    response = outcome.as_dict()
    if mode == 'read-write':
        assert response['summary']['validation_cache']['published']
    if mode == 'read' and outcome.exit_code == 0:
        data = response['summary']['validation_cache']
        assert data['status'] == 'loaded'
        assert any(p.get('hits', 0) for p in data['phases'] if p['phase'] == 'artifacts')
    response['summary'].pop('validation_cache', None)
    return outcome.exit_code, outcome.complete, jcs(response)


def _check_read(project, cache, *args):
    before = inventory(cache), inventory(project)
    uncached = _baseline(project, *args)
    assert _result(project, 'read', cache, *args) == uncached
    assert (inventory(cache), inventory(project)) == before
    return uncached


def test_recheck_external_file_after_checkout_switch_and_same_stat_edit(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'external'
    first, second = tmp_path / 'a', tmp_path / 'b'
    current, changed = b'pass\n', b'edit\n'
    value = record_value('code_ref', path='src/reader.py', file_sha256=sha256(current).hexdigest())
    write(project, [record_value('document'), value])
    path = put(first, value['path'], current)
    copy = put(second, value['path'], current)
    root = ('--code-root', str(first))
    ok = _result(project, 'read-write', cache, *root)
    assert ok[:2] == (0, True) and inventory(cache)
    assert _check_read(project, cache, *root) == ok
    alternate = ('--code-root', str(second))
    same = _baseline(project, *alternate)
    switched = _cached(project, 'read', cache, same, *alternate)
    assert same[:2] == (0, True) and switched['status'] == 'incompatible'
    assert _phase(switched, 'artifacts')['hits'] == 0
    copy.write_bytes(changed)
    rejected = _check_read(project, cache, *alternate)
    assert rejected[0] != 0 and b'restore_code_reference_not_current' in rejected[2]
    stat = path.stat()
    path.write_bytes(changed)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert (path.stat().st_size, path.stat().st_mtime_ns) == (stat.st_size, stat.st_mtime_ns)
    stale = _check_read(project, cache, *root)
    assert stale[0] == rejected[0] and b'restore_code_reference_not_current' in stale[2]
    path.write_bytes(current)
    assert _check_read(project, cache, *root) == ok


def test_recheck_missing_and_reintroduced_target_with_a_new_identity(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'external'
    model = records(1)
    write(project, model)
    valid = _result(project, 'read-write', cache)
    assert valid[:2] == (0, True)
    requirement = model[-1]
    path = project / artifact_path('requirement', requirement['id'], 'SR')
    raw = path.read_bytes()
    path.unlink()
    missing = _check_read(project, cache)
    assert missing[0] == 3
    # Change only the identity. The block still points to the removed requirement.
    other = dict(requirement, id=aid('requirement', number=1))
    assert other['id'] != requirement['id']
    alternate = put(project, artifact_path('requirement', other['id'], 'SR'), jcs(other))
    assert _check_read(project, cache)[0] == missing[0]
    alternate.unlink()
    path.write_bytes(raw)
    assert _check_read(project, cache) == valid


def test_reader_during_receipt_replacement_rejects_mixed_generations(tmp_path, monkeypatch):
    from specroad.validation import _cache_store as storage

    root = tmp_path / 'cache'
    writer = storage.Store(root, (), 64)
    reader = storage.Store(root, (), 64)
    writer.save(b'first')
    assert reader.load() == b'first'
    publish = storage._publish
    observed = []

    def interrupted(directory, name, data):
        if name == writer.stamp:
            # The payload is new, the previous receipt is still on disk.
            with pytest.raises(storage.CacheMiss, match='untrusted'):
                reader.load()
            observed.append(name)
            raise OSError('injected receipt publication failure')
        publish(directory, name, data)

    with monkeypatch.context() as changes:
        changes.setattr(storage, '_publish', interrupted)
        with pytest.raises(OSError, match='injected receipt'):
            writer.save(b'second')
    assert observed == [writer.stamp]
    with pytest.raises(storage.CacheMiss, match='untrusted'):
        reader.load()
    writer.save(b'second')
    assert reader.load() == b'second'


def test_cache_budget_includes_the_receipt_and_does_not_replace_a_good_entry(tmp_path):
    from specroad.validation._cache_store import CacheMiss, Store

    root = tmp_path / 'cache'
    exact = Store(root, (), 32 + 3)
    exact.save(b'abc')
    assert exact.load() == b'abc'
    before = inventory(root), inventory(tmp_path / 'state')
    with pytest.raises(CacheMiss, match='read_budget'):
        Store(root, (), 32 + 2).load()
    with pytest.raises(CacheMiss, match='write_budget'):
        exact.save(b'abcd')
    assert (inventory(root), inventory(tmp_path / 'state')) == before
    assert exact.load() == b'abc'


def _replace(project, record):
    path = artifact_path(record['artifact_type'], record['id'], 'SR')
    (project / path).write_bytes(jcs(record))


def test_retarget_between_existing_endpoints_rechecks_both_neighborhoods(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'external'
    # Both targets remain endpoints throughout. Membership alone cannot
    # distinguish the old and new incoming references.
    values = records(3, requirements=2)
    write(project, values)
    original = _baseline(project)
    assert original[:2] == (0, True)
    assert _cached(project, 'read-write', cache, original)['published']
    block = values[2]
    block['relations'][0]['target'] = values[-1]['id']
    _replace(project, block)
    changed = _baseline(project)
    assert changed[:2] == (0, True) and changed != original
    mixed = _cached(project, 'read-write', cache, changed)
    assert mixed['status'] == 'loaded' and mixed['published']
    # The edited block, its section and both requirements are affected.
    for phase in ('artifacts', 'contexts'):
        assert _phase(mixed, phase)['recomputed'] == 4
    warm = _cached(project, 'read', cache, changed)
    assert _phase(warm, 'artifacts')['hits'] == len(values)


def test_same_configuration_id_with_changed_selection_invalidates_all_units(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'cache'
    config = record_value('configuration')
    flags = ('--configuration', config['id'])
    values = [*records(0), config]
    write(project, values)
    original = _baseline(project, *flags)
    assert original[:2] == (0, True)
    assert _cached(project, 'read-write', cache, original, *flags)['published']
    config['selection'] = {'platform': 'windows'}
    _replace(project, config)
    changed = _baseline(project, *flags)
    assert changed[:2] == (0, True) and changed != original
    miss = _cached(project, 'read', cache, changed, *flags)
    assert miss['status'] == 'incompatible'
    assert _phase(miss, 'artifacts')['recomputed'] == len(values)


def test_new_conflict_in_previously_valid_evidence_pair_cannot_use_old_checks(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'cache'
    requirement, contract, first, second = _sample()
    write(project, [*records(0)[:2], requirement, contract, first, second])
    ok = _baseline(project)
    assert ok[:2] == (0, True)
    assert _cached(project, 'read-write', cache, ok)['published']
    before = inventory(cache), inventory(tmp_path / 'state')
    second['run_context']['subject_state_sha256'] = '0' * 64
    _replace(project, second)
    conflict = _baseline(project)
    assert conflict[0] != 0 and b'evidence_run_identity_conflict' in conflict[2]
    denied = _cached(project, 'read-write', cache, conflict)
    assert not denied['published'] and (inventory(cache), inventory(tmp_path / 'state')) == before


def test_new_build_and_unknown_host_provider_require_fresh_checks(tmp_path, monkeypatch):
    from specroad import _build
    from specroad.cli.invocation_context import InvocationContextBuilder
    from specroad.qualification.services import QualificationServices

    project, cache = tmp_path / 'project', tmp_path / 'cache'
    write(project, records(0))
    original = _baseline(project)
    assert _cached(project, 'read-write', cache, original)['published']
    with monkeypatch.context() as changes:
        changes.setattr(_build, 'BUILD_METADATA', {
            'format_version': 1, 'hash_algorithm': 'specroad-dev-payload-v1',
            'build_sha256': '4' * 64})
        miss = _cached(project, 'read', cache, _baseline(project))
        assert miss['status'] == 'incompatible' and _phase(miss, 'artifacts')['hits'] == 0

    host = InvocationContextBuilder(restore_services=QualificationServices(
        code_source=lambda model, record: pytest.fail('project has no code references')))
    flags = ['validate', '--strict', '--format', 'json']
    outcome = execute([*flags, '--cache', 'read-write', '--cache-dir', str(cache)],
                      context_builder=host, cwd=project).result
    response = outcome.as_dict()
    counters = response['summary'].pop('validation_cache')
    assert counters['status'] == 'host_provider' and not counters['published']
    assert (outcome.exit_code, outcome.complete, jcs(response)) == original


def test_preflight_observes_new_lock_and_preserves_existing_snapshot(tmp_path):
    project, cache = tmp_path / 'project', tmp_path / 'cache'
    write(project, records(0))
    assert _cached(project, 'read-write', cache, _baseline(project))['published']
    put(project, '.specroad/lock.json', b'{"pid":9999999,"host":"not-consulted"}')
    before = inventory(cache), inventory(project), inventory(tmp_path / 'state')
    locked = _baseline(project)
    assert locked[0] != 0
    assert _result(project, 'read', cache) == locked
    assert (inventory(cache), inventory(project), inventory(tmp_path / 'state')) == before


def test_protected_root_replacement_and_unsafe_receipt_block_publication(tmp_path):
    from specroad.validation._cache_store import CacheMiss, Store

    project, cache = tmp_path / 'project', tmp_path / 'cache'
    project.mkdir()
    writer = Store(cache, (project,), 64)
    writer.save(b'original')
    before = inventory(cache)
    project.rename(tmp_path / 'original')
    project.mkdir()
    with pytest.raises(CacheMiss, match='source_changed'):
        writer.save(b'replaced')
    writer = Store(cache, (project,), 64)
    stamp = writer.state / writer.stamp
    stamp.unlink()
    target = put(tmp_path, 'other', b'protected')
    stamp.symlink_to(target)
    with pytest.raises(CacheMiss, match='unsafe_file'):
        writer.save(b'unsafe')
    assert inventory(cache) == before and target.read_bytes() == b'protected'


def test_receipt_loss_or_incompatible_snapshot_never_enrolls_cache_bytes(tmp_path):
    import json
    from specroad.validation._cache_store import Store

    project, cache = tmp_path / 'project', tmp_path / 'cache'
    values = records(0)
    write(project, values)
    expected = _baseline(project)
    assert _cached(project, 'read-write', cache, expected)['published']
    store = Store(cache, (project,), 1 << 20)
    document = json.loads(store.load())
    stamp = store.state / store.stamp
    stamp.unlink()
    before = inventory(cache)
    missing = _cached(project, 'read', cache, expected)
    assert missing['status'] == 'missing' and _phase(missing, 'artifacts')['hits'] == 0
    assert inventory(cache) == before and not stamp.exists()

    # This trusted test writer simulates a different snapshot format, then a
    # duplicate JSON key. Neither payload may get past the envelope check.
    for payload in (jcs({**document, 'format': 'future'}),
                    b'{"rows":{},' + jcs(document)[1:]):
        store.save(payload)
        miss = _cached(project, 'read', cache, expected)
        assert miss['status'] == 'incompatible'
        assert _phase(miss, 'artifacts')['recomputed'] == len(values)
        assert store.load() == payload
