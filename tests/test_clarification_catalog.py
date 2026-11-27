"""Hash rebinding is admitted only against the actual unchanged catalog bytes."""
import ast
import base64
from copy import deepcopy
from hashlib import sha256

import pytest
from verification_support.bundle_apply import NativeApply, run_bundle, validate_bundle
from verification_support.bundle_contract import public_plan, validate_continuation
from verification_support.bundle_prepare import prepare_stage, render_entrypoint
from specroad_control.apply_snapshot import apply_stage
from specroad_control.mixed_contract import validate_roles
from test_apply_commit_plan import Backend
from support.clarification_catalog import (
    SPEC, REG, bound_bundle, changed_catalog, payload, write_tree,
)


def native_before(root, value, files, monkeypatch):
    write_tree(root, files)
    backend = NativeApply(value)
    backend.root = root
    # Git location/HEAD guards have independent native integration tests. Keep
    # the real filesystem preimage/type checks and new guard in this unit seam.
    monkeypatch.setattr(backend, 'location', lambda: None)
    monkeypatch.setattr(backend, 'head', lambda: value['binding']['base_commit'])
    monkeypatch.setattr(backend, 'changed', lambda: set())
    backend.before(value['stages'][0], value['binding']['base_commit'])


@pytest.mark.parametrize('boundary', ['prepare', 'native', 'control'])
@pytest.mark.parametrize('fault', [None, 'id', 'test-id', 'contract', 'order', 'remove', 'format'])
def test_actual_preimage_allows_only_the_top_hash(tmp_path, monkeypatch, boundary, fault):
    value, before, after = bound_bundle()
    if fault:
        after[REG] = changed_catalog(after[REG], fault)
        payload(value['stages'][0], REG, after[REG])
    snapshot = {name: ('100644', raw) for name, raw in before.items()}
    original = deepcopy(snapshot)

    def admit():
        if boundary == 'prepare':
            left, right = tmp_path / 'before', tmp_path / 'after'
            write_tree(left, before); write_tree(right, after)
            first = value['stages'][0]
            stage = prepare_stage(left, right, after, commit_id=first['commit_id'],
                message=first['message'], test_plan=first['test_plan'], role='clarification')
            assert stage['after'] == first['after']
        elif boundary == 'native':
            native_before(tmp_path / 'apply', value, before, monkeypatch)
        else:
            result = apply_stage(snapshot, value['stages'][0])
            assert result == {name: ('100644', raw) for name, raw in after.items()}

    if fault:
        with pytest.raises(ValueError, match='only replace'):
            admit()
    else:
        admit()
        assert before[REG].count(sha256(before[SPEC]).hexdigest().encode()) == 48
        assert after[REG].count(sha256(before[SPEC]).hexdigest().encode()) == 47
    assert snapshot == original
    if boundary == 'native':
        assert all((tmp_path / 'apply' / name).read_bytes() == raw for name, raw in before.items())


def test_rebound_catalog_keeps_each_gate_and_public_plan(tmp_path, monkeypatch):
    value, before, after = bound_bundle()
    validate_bundle(value)
    validate_roles(value)
    validate_roles(public_plan(value), public=True)
    backend = Backend()
    final = run_bundle(value, backend)
    ids = ['DECISION', 'step.W', 'step.R', 'step.C']
    assert [item['commit_id'] for item in final['committed']] == ids
    assert backend.calls == [(action, identifier) for identifier in ids
                             for action in ('install', 'test', 'commit')]
    native_before(tmp_path, value, before, monkeypatch)
    raw = render_entrypoint(value, core_python='/fixture/python')
    code = raw.split(b"<<'SPECROAD_APPLY_COMMIT_PLAN'\n", 1)[1].rsplit(b'\nSPECROAD_APPLY_COMMIT_PLAN', 1)[0]
    ast.parse(code)
    assert apply_stage({n: ('100644', b) for n, b in before.items()}, value['stages'][0])[REG][1] == after[REG]


@pytest.mark.parametrize('installed', ['none', 'specification', 'all'])
def test_open_prefix_keeps_targets_but_rebinds_actual_partial_preimage(tmp_path, monkeypatch, installed):
    value, before, after = bound_bundle()
    backend = Backend('DECISION')
    with pytest.raises(ValueError, match='test failed'):
        run_bundle(value, backend)
    progress = backend.events[-1]
    current = dict(before)
    if installed == 'specification':
        current[SPEC] = after[SPEC]
    elif installed == 'all':
        current.update(after)
    continuation = deepcopy(value)
    continuation.update(initial_dirty=installed != 'none', source_result_sha256='e' * 64,
        correction_of={'plan_sha256': progress['plan_sha256'],
                       'remaining_commit_ids': progress['remaining_commit_ids']})
    continuation['stages'][0]['before'] = {n: sha256(b).hexdigest() for n, b in current.items()}
    validate_continuation(public_plan(value), progress, continuation)
    native_before(tmp_path, continuation, current, monkeypatch)
    assert apply_stage({n: ('100644', b) for n, b in current.items()}, continuation['stages'][0]) == {
        n: ('100644', b) for n, b in after.items()}
    assert continuation['stages'][0]['payloads'] == value['stages'][0]['payloads']
