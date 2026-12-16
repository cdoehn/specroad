"""Bind a dev push to the previous successful selection and the native test gate."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess

from ._apply_registry import REGISTRY
from .ci_packages import require
from .ci_reference import _unique_object
from .commit_tests import validate_plan

# The release branch incorporates the last Apply commit via a merge. Counting
# first parents of the release instead would repeat its last group.
START = '345bd19abf819e8a83b5aa1c11eda6b947c5cccd'
LAST_APPLY = 'd71ccd3af57af877ac57d696c7f905307a4e2487'
WORKFLOW = '.github/workflows/development.yml'


def git(root, *args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=root,
                                   stdin=subprocess.DEVNULL).decode('utf-8')


def required_plan(sha, subject, trailers, changed_files, pending=None):
    """Treat trailers as data. A file selector always includes every variant."""
    files = {path for path in changed_files if path.startswith('tests/')
             and Path(path).name.startswith('test_') and path.endswith('.py')}
    ids = set()
    if pending:
        files.update(pending['test_files'])
        ids.update(pending['test_ids'])
    reasons = []
    for line in trailers.splitlines():
        key, _, value = line.partition(':')
        key, value = key.lower(), value.strip()
        if key == 'specroad-test-file':
            files.add(value)
        elif key == 'specroad-test-id':
            ids.add(value)
        elif key == 'specroad-test-reason':
            require(value, 'Empty test reason')
            reasons.append(value)
        elif key.startswith('specroad-test-'):
            raise ValueError('Unknown SpecRoad test trailer')
    require(files or ids, 'Select affected regressions with SpecRoad-Test-File or SpecRoad-Test-ID')
    return validate_plan(dict(format_version=1, commit_id=sha, test_files=sorted(files),
                              test_ids=sorted(ids), reason=' '.join(reasons) or subject), sha)


def plan_for_push(root, state):
    sha = state['sha']
    paths = git(root, 'diff', '--name-only', '-z', '--no-renames', '--diff-filter=AMT',
                state['base'], sha, '--', 'tests/').split('\0')
    subject = git(root, 'show', '-s', '--format=%s', sha).strip()
    trailers = git(root, 'show', '-s', '--format=%(trailers:only,unfold)', sha)
    return required_plan(sha, subject, trailers, paths, state['pending'])


def next_inputs(prior, run):
    """Only a successful workflow with a matching verified gate advances N=3."""
    require(run['path'] == WORKFLOW and run['head_branch'] == 'dev' and run['event'] == 'push'
            and run['status'] == 'completed' and run['head_sha'] == prior['sha']
            and run['id'] == prior['run_id'] and run['run_attempt'] == prior['attempt']
            and prior['format_version'] == 1 and type(prior['sequence']) is int
            and prior['sequence'] >= 0, 'Unbound predecessor of this development push')
    if run['conclusion'] == 'success':
        require(prior['verified'] is True, 'Green workflow lacks verified selection')
        return prior['sha'], prior['sequence'] + 1, None
    return prior['base'], prior['sequence'], prior['pending']


def snapshot(times, identities):
    return {'format_version': 1, 'kind': 'specroad-latest-runtime-snapshot-v1',
            'tests': [{'test_id': key, 'duration_ns': times.get(key)}
                      for key in sorted(identities)]}


def update_times(times, rows):
    """A failed or unfinished attempt overrides its old time with unknown."""
    for row in rows:
        if 'attempt' in row:
            times[row['test_id']] = row['duration_ns']


@dataclass(frozen=True)
class Push:
    sha: str
    parent: str
    sequence: int
    times: dict
    matrix: dict | None = None

    def snapshot(self, identities):
        return snapshot(self.times, identities)

    def commit_context(self, root, registry):
        require(re.fullmatch('[a-f0-9]{40}', self.sha)
                and git(root, 'rev-parse', 'HEAD', 'HEAD^1').splitlines() == [self.sha, self.parent],
                'Checkout changed or does not match the direct push')
        previous = json.loads(git(root, 'show', self.parent + ':' + REGISTRY),
                              object_pairs_hook=_unique_object)
        require(registry['format_version'] == previous['format_version'] == 2,
                'Three-group registry required')
        return self.sha, self.sequence, previous


def initial_sequence(root):
    # The next index is exactly what a further Apply would have used.
    anchor = json.loads(git(root, 'show', LAST_APPLY + ':' + REGISTRY))['rotation_anchor_commit']
    return git(root, 'rev-list', '--first-parent', LAST_APPLY).splitlines().index(anchor)
