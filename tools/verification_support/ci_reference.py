"""CI reference orchestration; no framework scheduler and no CLI parsing."""

import json
import os
from pathlib import Path
import stat
import subprocess
import sys

from compare_test_runs import _signature
from .process_environment import test_environment
from .host_execution import DEFAULT_WORKER_LIMIT, select_workers, verify_resources

ROOT = Path(__file__).resolve().parents[2]


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate report key")
        result[key] = value
    return result


def _load_report(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("CI report must be a regular file")
    return _decode_report(path.read_text(encoding="utf-8"))


def _decode_report(text):
    """Use the same strict JSON rules for text files and decoded snapshots."""
    def invalid_number(value):
        raise ValueError("Non-finite report value")
    return json.loads(text, object_pairs_hook=_unique_object,
                      parse_constant=invalid_number)


def run_reference(outdir, *, workers=None, worker_limit=DEFAULT_WORKER_LIMIT, environment=None, runner=None):
    """Run one complete parallel gate, never retry or hide failures.

    The environment flag prevents an accidental local reference run. It is not
    authentication. Evidence is always created in a new caller-owned directory.
    Tests inject a runner; production defaults to the real subprocess boundary.
    """
    environment = dict(os.environ if environment is None else environment)
    if environment.get("GITHUB_ACTIONS") != "true":
        raise ValueError("CI full runs require GitHub Actions")
    workers, resources = select_workers(ROOT, workers, worker_limit=worker_limit, environment=environment)
    if type(workers) is not int or workers <= 0:
        raise ValueError("The parallel reference needs a positive worker count")
    outdir = Path(outdir).absolute()
    outdir.mkdir(parents=True, exist_ok=False)
    runner = subprocess.run if runner is None else runner
    checks = []
    paths = []
    for name, count, seed in (("parallel", workers, "117"),):
        path = outdir / (name + "-evidence.json")
        paths.append(path)
        env = test_environment(environment)
        env["PYTHONHASHSEED"] = seed
        command = [sys.executable, "-I", "-B", str(ROOT / "tools/run_tests.py"),
                   "--workers", str(count), "--worker-limit", str(worker_limit), "--evidence", str(path)]
        try:
            code = runner(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                          check=False).returncode
        except OSError:
            code = 4
        checks.append({"mode": name, "workers": count, "exit_code": code})
    comparison = None
    passed = False
    errors = []
    if all(check["exit_code"] == 0 for check in checks):
        try:
            reports = [_load_report(path) for path in paths]
            _signature(reports[0])
            verify_resources(reports[0]["observation"], resources)
            passed = True
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            errors.append("invalid_or_non_equivalent_evidence")
    else:
        errors.append("gate_failed")
    result = {"format_version": 1, "checks": checks, "comparison": comparison,
              "errors": errors, "suite_passed": passed,
              "exit_code": 0 if passed else 1}
    # Only this controller publishes the summary, without replacing any artifact.
    with (outdir / "summary.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")
    return result

