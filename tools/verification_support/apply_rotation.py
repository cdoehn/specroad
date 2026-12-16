"""Commit-bound Apply groups with persistent, append-only test numbers."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from .execution_policy import DEFAULT_DISTRIBUTION
from .host_execution import DEFAULT_WORKER_LIMIT, select_workers, verify_resources
from .catalog_check import run_catalog_preflight
from .ci_reference import _load_report, _unique_object
from .identity import source_identity
from .process_environment import test_environment
from .selected_contract import new_report_directory, verify_observation
from .runtime_baseline import load_baseline, filter_partition
from .runtime_history import RuntimeHistory, policy as runtime_policy, filter_latest
from .worker_order import latest_runtime_order
from .common import json_bytes
from .commit_tests import plan_required, read_object, validate_plan, union_selection, SCOPE

from ._apply_registry import (REGISTRY, validate_registry, validate_registry_shape,
                              select_partition, partition_metadata, selection_receipt)


def commit_context(root, registry, *, runner=None):
    """Read first-parent history only; failed attempts do not advance HEAD."""
    runner = subprocess.run if runner is None else runner

    def git(*args):
        result = runner(["git", "--no-optional-locks", *args], cwd=root,
                        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, check=False)
        if result.returncode != 0:
            raise ValueError("Cannot bind Apply selection to committed history")
        return result.stdout.decode("utf-8")

    if Path(git("rev-parse", "--show-toplevel").strip()) != Path(root).resolve():
        raise ValueError("Apply root differs from repository root")
    history = git("rev-list", "--first-parent", "HEAD").splitlines()
    if (not history or any(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", h) is None for h in history)
            or registry["anchor_commit"] not in history):
        raise ValueError("Apply rotation anchor is not in first-parent history")
    sequence = history.index(registry["anchor_commit"])
    previous = None
    existing = git("ls-tree", "--name-only", "HEAD", "--", REGISTRY).strip()
    if existing:
        if existing != REGISTRY:
            raise ValueError("Unexpected committed numbering path")
        previous = json.loads(git("show", history[0] + ":" + REGISTRY),
                              object_pairs_hook=_unique_object)
    elif sequence:
        raise ValueError("Committed numbering registry is missing")
    if registry["format_version"] == 2:
        anchor = registry["rotation_anchor_commit"]
        if anchor not in history or history.index(anchor) > sequence:
            raise ValueError("Apply group anchor is not in the numbered first-parent history")
        if previous is not None:
            validate_registry_shape(previous)
            if previous["format_version"] == 1 and anchor != history[0]:
                raise ValueError("Three-group migration must start at the current committed HEAD")
            if previous["format_version"] == 2 and (
                    previous["rotation_anchor_commit"] != anchor
                    or previous["partition_count"] != registry["partition_count"]):
                raise ValueError("Committed Apply rotation must not change or restart")
        elif anchor != history[0]:
            raise ValueError("Initial Apply group anchor must be HEAD")
        sequence = history.index(anchor)
    return history[0], sequence, previous


def parallel_command(root, outdir, expected, workers, worker_limit=DEFAULT_WORKER_LIMIT):
    if type(workers) is not int or workers < 1:
        raise ValueError("Apply tests require worker processes")
    return [sys.executable, "-I", "-B", str(root / "tools/pytest_entry.py"),
            "-o", "addopts=", "--disable-plugin-autoload", "-p", "no:cacheprovider",
            "-p", "no:doctest", "-p", "xdist.plugin", "-n", str(workers),
            "--dist", DEFAULT_DISTRIBUTION, "--worker-limit", str(worker_limit), "--max-worker-restart=0", "--sr-observations",
            str(outdir / "observations.json"), "--sr-expected-tests", str(expected),
            "@" + str(outdir / "nodeids.txt")]


def run_apply_partition(root, outdir, *, workers=None, worker_limit=DEFAULT_WORKER_LIMIT, runner=None, test_plan=None, commit_id=None, hosts=None, live_hosts=False, host_workers=None, development=None):
    root = Path(root).resolve()
    required_policy = plan_required(root)
    if (test_plan is None) != (commit_id is None) or (required_policy and test_plan is None):
        raise ValueError('A required test plan and commit ID are mandatory for this Apply')
    plan_raw = plan = None
    if test_plan is not None:
        plan_raw, plan = read_object(test_plan)
        validate_plan(plan, commit_id)
    workers, resources = select_workers(root, workers, worker_limit=worker_limit)
    if resources is None and workers < 2:
        raise ValueError("Historical Apply requires parallel workers")
    outdir = new_report_directory(outdir, root)
    catalog_path = outdir / "catalog.json"
    if not run_catalog_preflight(root, catalog_path):
        raise ValueError("Full collection/catalog check failed; Apply tests not started")
    catalog = _load_report(catalog_path)
    binding = catalog["source_sha256"]
    registry_raw = (root / REGISTRY).read_bytes()
    registry = _load_report(root / REGISTRY)
    if (root / REGISTRY).read_bytes() != registry_raw:
        raise ValueError("Apply registry changed while it was being read")
    validate_registry_shape(registry)

    def read_context():
        if development is not None:
            return development.commit_context(root, registry)
        return commit_context(root, registry)

    head, sequence, previous = read_context()
    selected = select_partition(catalog["nodeid_to_test_id"], registry, sequence, previous)
    policy = runtime_policy(root)
    baseline = load_baseline(root)
    if baseline is not None and registry["format_version"] != 2:
        raise ValueError("Runtime filtering requires the existing N=3 contract")
    snapshot_raw = None
    if policy is not None:
        if registry['format_version'] != 2:
            raise ValueError('Current runtime filtering requires N=3')
        with RuntimeHistory(root) as history:
            history.seed(root)
            identities = catalog['nodeid_to_test_id'].values()
            snapshot = (history.snapshot(identities) if development is None
                        else development.snapshot(identities))
        selected, runtime_filter = filter_latest(selected, snapshot, allow_empty=plan is not None)
        snapshot_raw = json_bytes(snapshot)
        (outdir / 'runtime-snapshot.json').write_bytes(snapshot_raw)
    else:
        selected, runtime_filter = filter_partition(selected, baseline)
    required_tests = None
    if plan is not None:
        if policy is None or registry['format_version'] != 2:
            raise ValueError('Required tests require N=3 and durable runtime measurements')
        selected, required_tests = union_selection(selected, catalog['nodeid_to_test_id'], plan, runtime_filter)
    pool = pool_path = None
    if hosts is not None:
        if required_tests is None or resources is None or resources['nested']:
            raise ValueError('Host pools require an outer Apply gate with required tests')
        from dev.test_hosts.pool import prepare_pool, public_proof
        options = {'live': True, 'host_workers': host_workers} if live_hosts else {}
        profile, pool_path = prepare_pool(root, outdir, hosts, selected, snapshot, worker_limit, **options)
        pool = public_proof(profile)
        workers = len(pool['workers'])
    receipt = {}
    if registry["format_version"] == 2:
        receipt = selection_receipt(registry, registry_raw, selected, head, sequence, runtime_filter, required_tests, resources, pool)
        if (source_identity(root) != binding or (root / REGISTRY).read_bytes() != registry_raw
                or load_baseline(root) != baseline
                or runtime_policy(root) != policy
                or plan_required(root) != required_policy
                or (test_plan is not None and read_object(test_plan)[0] != plan_raw)
                or read_context() != (head, sequence, previous)):
            raise ValueError("Apply inputs changed before the selected tests could start")
    # Only the execution order changes. Rotation, filtering, required-test union
    # and their receipt remain bound to the exact same identity set.
    ordered = list(selected) if policy is None else latest_runtime_order(selected, snapshot, workers)
    (outdir / "nodeids.txt").write_text("\n".join(ordered) + "\n", encoding="utf-8")
    # pytest's native argument-file support avoids OS argument-length limits.
    command = parallel_command(root, outdir, len(selected), workers, worker_limit)
    if plan is not None:
        command[-1:-1] = ['--sr-apply-commit-id', plan['commit_id']]
    if pool_path is not None:
        command[-1:-1] = ['--sr-host-run', str(pool_path)]
    runner = subprocess.run if runner is None else runner
    try:
        code = runner(command, cwd=root, env=test_environment(os.environ),
                      stdin=subprocess.DEVNULL, check=False).returncode
    except OSError:
        code = 4
    errors = []
    try:
        observation = _load_report(outdir / "observations.json")
        files = {n.split("::", 1)[0] for n in selected}
        verify_observation(observation, files, len(selected))
        if pool is None:
            verify_resources(observation, resources)
        else:
            from dev.test_hosts.pool import verify_pool, public_proof
            from dev.test_hosts.profile_io import read_profile
            verify_pool(observation, pool)
            if public_proof(read_profile(pool_path)) != pool:
                raise ValueError('Host profile changed during tests')
        if (observation["nodeid_to_test_id"] != selected
                or any(not name.startswith("gw") for name in observation["worker_test_counts"])
                or code != 0 or source_identity(root) != binding
                or (root / REGISTRY).read_bytes() != registry_raw
                or load_baseline(root) != baseline
                or runtime_policy(root) != policy
                or plan_required(root) != required_policy
                or (test_plan is not None and read_object(test_plan)[0] != plan_raw)
                or (snapshot_raw is not None and (outdir / 'runtime-snapshot.json').read_bytes() != snapshot_raw)
                or read_context() != (head, sequence, previous)):
            raise ValueError("Nonpassing, changed or unbound Apply selection")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        errors.append("nonpassing_or_unbound_partition")
    result = {**partition_metadata(registry, sequence), **receipt, "full_suite_passed": None,
              "selected_passed": not errors, "source_sha256": binding,
              "base_commit": head, "anchor_commit": registry["anchor_commit"],
              "commit_sequence": sequence,
              "collected_tests": catalog["collected_tests"], "expected_tests": len(selected),
              "nodeid_to_test_id": selected, "workers": workers,
              "process_exit_code": code, "errors": errors, "exit_code": 0 if not errors else 1}
    if runtime_filter is not None:
        scope = ('stable_modulo_partition_with_latest_runtime_filter' if policy is not None
                 else 'stable_modulo_partition_with_frozen_runtime_filter')
        result.update(test_scope=scope,
                      runtime_filter=runtime_filter)
    if required_tests is not None:
        result.update(format_version=3, test_scope=SCOPE, commit_id=commit_id,
                      required_tests=required_tests)
    if resources is not None:
        result.update(format_version=4, host_resources=resources)
    if pool is not None:
        result.update(format_version=5, host_pool=pool)
    with (outdir / "selection.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, allow_nan=False, sort_keys=True)
        stream.write("\n")
    return result
