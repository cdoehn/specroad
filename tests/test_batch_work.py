"""Equivalent data preparation must not replace any publication checkpoint."""
from datetime import datetime, timezone
from unittest.mock import patch
from uuid import UUID

import pytest

from specroad.authoring import native_generic as writer, native_qualification as native
from specroad.changes import PublicationAuthority, TargetPolicy
from specroad.changes import _batch_work as work, target
from specroad.cli.results import serialize_result
from specroad.model.canonical import canonical_json_bytes
from specroad.bundles.errors import BundleError
from specroad.qualification import project as qualification
from support.folds import goal, edit
from support.native_plan_authoring import files
from support.scenario_authoring import run_as_author
from support.targets import model, plan
from test_proposal_basis import project
from test_source_batch import COMMAND, sample, update


def _repeat(root, *, enabled):
    observations = []
    def authorize(request):
        observations.append(canonical_json_bytes(request.data))
        return True

    authority = PublicationAuthority('synthetic-batch', '1', authorize)
    session = work.batch_work
    with patch.object(work, 'batch_work', lambda active: session(active and enabled)), \
         patch.object(writer, 'datetime') as clock, \
         patch.object(writer, 'uuid4', side_effect=[UUID(int=1), UUID(int=2)]), \
         patch.object(target, '_describe', wraps=target._describe) as descriptions, \
         patch.object(native, 'validate_batch', wraps=native.validate_batch) as validations, \
         patch.object(qualification, 'project_bytes', wraps=qualification.project_bytes) as builds:
        clock.now.return_value = datetime(2031, 12, 16, tzinfo=timezone.utc)
        result = run_as_author(root, COMMAND, authority=authority)
    assert result.exit_code == 0 and result.result['outcome']['no_change'], result.as_dict()
    assert observations
    return ((serialize_result(result), result.exit_code, observations, validations.call_count),
            descriptions.call_count, builds.call_count)


def test_source_map_repeat_keeps_every_check_and_authorization(tmp_path):
    root = tmp_path / 'p'
    _, identity = sample(root)
    with patch.object(native, 'validate_batch', wraps=native.validate_batch) as passes, \
         patch.object(target, '_describe', wraps=target._describe) as descriptions:
        write = run_as_author(root, [*COMMAND, '--request-id', 'first'])
    assert write.exit_code == 0 and write.result['outcome']['write_state'] == 'committed', write.as_dict()
    assert passes.call_count == 8 and descriptions.call_count == 1
    update(root, identity, 2)
    stable = files(root)
    expected, old_comparisons, old_builds = _repeat(root, enabled=False)
    observed, comparisons, builds = _repeat(root, enabled=True)
    assert observed == expected and observed[-1] == 4
    assert (old_comparisons, comparisons) == (3, 1)
    assert builds == old_builds - 2
    assert files(root) == stable


def test_comparison_rechecks_exact_images_and_never_exposes_prior_result():
    base = model([goal()])
    policy = TargetPolicy('change.batch', '1', ())
    change = plan(base, [edit(goal(), 'Changed')])
    after = model([goal(2)])
    original = target._describe
    with work.batch_work(True), patch.object(target, '_describe', wraps=original) as compare:
        work.bind_target(base.source_files)
        def describe(right, strict=False):
            return work.describe_target(base, right, change, policy, strict,
                lambda: target._describe(base, right.artifacts, target_model=right))

        first = describe(base)
        expected = canonical_json_bytes(list(first))
        first[1]['before'].clear()
        assert canonical_json_bytes(list(describe(base.snapshot()))) == expected
        assert compare.call_count == 1
        assert describe(after) == original(base, after.artifacts, target_model=after)
        describe(after, True)
        assert compare.call_count == 3


def test_only_bound_target_bytes_reuse_detached_models_and_failures_stay_live(tmp_path):
    payload = project(tmp_path).source_files
    actual = qualification.project_bytes
    with work.batch_work(True), patch.object(qualification, 'project_bytes', wraps=actual) as build:
        work.bind_target(payload)
        first, root = work.prepare_project(payload, build)
        object.__setattr__(first.configuration, '_encoded', b'{}')
        second, other = work.prepare_project(payload, build)
        assert second is not first and second.configuration.data and root == other
        assert build.call_count == 1
        # The input side of a no-op can have the same bytes as the target.
        work.prepare_project(dict(payload), build)
        assert build.call_count == 2
        path = next(p for p in payload if p.startswith('spec/goals/'))
        payload[path] += b'\n'
        work.prepare_project(payload, build)
        assert build.call_count == 3
        payload[path] = b'{}'
        for _ in range(2):
            with pytest.raises(BundleError):
                work.prepare_project(payload, build)
        assert build.call_count == 5
    with work.batch_work(True), patch.object(qualification, 'project_bytes', wraps=actual) as build:
        with pytest.raises(BundleError):
            work.prepare_project(payload, build)
        assert build.call_count == 1


def test_copied_context_cannot_reactivate_an_aborted_writer(tmp_path):
    from contextvars import copy_context
    payload = project(tmp_path).source_files
    with pytest.raises(InterruptedError):
        with work.batch_work(True):
            work.bind_target(payload)
            work.prepare_project(payload, qualification.project_bytes)
            callback = copy_context()
            raise InterruptedError

    with patch.object(qualification, 'project_bytes', wraps=qualification.project_bytes) as build:
        callback.run(work.bind_target, payload)
        for _ in range(2):
            callback.run(work.prepare_project, payload, build)
        assert build.call_count == 2


def test_nested_writes_and_oversized_images_use_separate_builds(tmp_path, monkeypatch):
    payload = project(tmp_path).source_files
    with patch.object(qualification, 'project_bytes', wraps=qualification.project_bytes) as build:
        with work.batch_work(True):
            work.bind_target(payload)
            outer = work.prepare_project(payload, build)
            with work.batch_work(True):
                work.bind_target(payload)
                other = work.prepare_project(payload, build)
                assert other[0] is not outer[0] and other[1] == outer[1]
            assert work.prepare_project(payload, build)[1] == outer[1]
            assert build.call_count == 2
        for limit in ('_MAX_FILES', '_MAX_BYTES'):
            with monkeypatch.context() as bounds, work.batch_work(True):
                bounds.setattr(work, limit, 1)
                work.bind_target(payload)
                for _ in range(2):
                    assert work.prepare_project(payload, build)[1] == outer[1]
        assert build.call_count == 6


def test_denial_after_reused_preparation_keeps_all_input_files(tmp_path):
    root = tmp_path / 'p'
    sample(root)
    before = files(root)
    requests = []

    def refuse(request):
        requests.append(request)
        return False

    authority = PublicationAuthority('deny-after-validation', '1', refuse)
    with patch.object(target, '_describe', wraps=target._describe) as comparisons:
        result = run_as_author(root, COMMAND, authority=authority)
    assert result.exit_code == 7, result.as_dict()
    assert comparisons.call_count == len(requests) == 1
    assert files(root) == before
