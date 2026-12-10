"""Compare two actual zipapps with fresh interpreters on the same frozen project."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter


def inventory(project):
    files = []
    artifacts = references = 0
    for path in sorted(project.rglob('*')):
        if not path.is_file() or '.git' in path.relative_to(project).parts:
            continue
        data = path.read_bytes()
        files.append([path.relative_to(project).as_posix(), sha256(data).hexdigest()])
        if path.suffix == '.json':
            try:
                value = json.loads(data)
            except (ValueError, UnicodeError):
                continue
            if isinstance(value, dict) and 'artifact_type' in value and 'id' in value:
                artifacts += 1
                references += value.get('block_kind') == 'artifact_ref'
    return {'files_sha256': sha256(json.dumps(files).encode()).hexdigest(),
            'artifacts': artifacts, 'references': references}


def compare(project, builds, trials):
    original = inventory(project)
    if trials < 2 or not original['references']:
        raise ValueError('Multiple trials and a reference-bearing project are required')
    results = {label: [] for label in builds}
    witness = None
    for trial in range(trials):
        order = list(builds) if trial % 2 == 0 else list(reversed(builds))
        for label in order:
            command = [sys.executable, '-I', '-B', str(builds[label]), 'validate',
                       '--project', str(project), '--strict', '--format', 'json']
            start = perf_counter()
            process = subprocess.run(command, capture_output=True)
            seconds = perf_counter() - start
            observed = (process.returncode, process.stdout, process.stderr)
            if process.returncode or (witness is not None and observed != witness):
                raise ValueError(f'{label} report differs or validation failed: {observed[0]} '
                                 f'{process.stderr[:400]!r} {process.stdout[-600:]!r}')
            if inventory(project) != original:
                raise ValueError('Input changed during measurement')
            witness = observed
            results[label].append(seconds)
            print(f'{label} trial {trial+1}: {seconds:.3f}s', file=sys.stderr, flush=True)
    code, stdout, stderr = witness
    return {**original, 'python': platform.python_version(), 'architecture': platform.machine(),
            'trials_seconds': results, 'medians_seconds': {k: median(v) for k, v in results.items()},
            'zipapp_sha256': {k: sha256(v.read_bytes()).hexdigest() for k, v in builds.items()},
            'exit_code': code, 'stdout_bytes': len(stdout), 'stdout_sha256': sha256(stdout).hexdigest(),
            'stderr_bytes': len(stderr), 'stderr_sha256': sha256(stderr).hexdigest()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ('project', 'before', 'after'):
        parser.add_argument(argument, type=Path)
    parser.add_argument('--trials', type=int, default=3)
    args = parser.parse_args()
    print(json.dumps(compare(args.project.resolve(), {'before': args.before.resolve(),
                     'after': args.after.resolve()}, args.trials), indent=2))
