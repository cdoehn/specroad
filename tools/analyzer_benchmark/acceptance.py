"""Keep intermediate resource observations distinct from final acceptance.

This module only reads existing evidence. It never starts a measurement,
transfers an old build's observations, or grants a product release.
"""
from pathlib import Path
import re

from plan_location import PLAN_PATH, progress_file
from .records import object_bytes, require
from .verify import check

POLICY_PATH = 'verification/resource_measurement_policy.json'
LEGACY_POLICY = {
    'format_version': 1,
    'policy_id': 'RESOURCE-FINAL-809',
    'scope': 'analyzer_total_process_cpu_rss',
    'intermediate_builds': 'deferred',
    'final_plan_group': '20.n',
    'final_obligation': 'required_for_exact_final_build',
    'obsolete_intermediate_builds': 'no_retrospective_measurement',
    'license_packaging_deferral': {
        'after_plan_commit': '20.n.R',
        'core_build_sha256': '112275dd2b4b7db0a726414721c3273d7c6e579c1057fadc108182cb7d5b7139',
        'commit_ids': ['OFFPLAN-LICENSE-GITHUB-W', 'OFFPLAN-LICENSE-GITHUB-R',
                       'OFFPLAN-LICENSE-GITHUB-C'],
    },
}

WAIVED = 'waived_by_owner'
POLICY = {
    **LEGACY_POLICY,
    'format_version': 2,
    'final_obligation': 'require_exact_build_for_measured_acceptance',
    'missing_measurement_decision': {
        'by': 'project_owner', 'date': '2026-12-08',
        'applies_to': 'current_and_future_development_runs', 'status': WAIVED,
    },
}


def read_plan_progress(root):
    """Read the progress block bound to this stage's source identity."""
    text = progress_file(root).read_text(encoding='utf-8')
    blocks = re.findall(r'^```yaml\n(.*?)^```$', text, re.M | re.S)
    require(len(blocks) == 1, 'ambiguous_plan_progress')
    keys = ('implementation_state', 'implementation_plan_commits_completed',
            'implementation_plan_commits_total', 'last_completed_plan_commit')
    progress = {}
    for key in keys:
        values = re.findall(r'^' + key + r': ([^\n]+)$', blocks[0], re.M)
        require(len(values) == 1, 'missing_or_duplicate_plan_progress')
        progress[key] = values[0]
    completed = progress['implementation_plan_commits_completed']
    total = progress['implementation_plan_commits_total']
    require(re.fullmatch(r'0|[1-9][0-9]*', completed) is not None
            and re.fullmatch(r'[1-9][0-9]*', total) is not None
            and int(completed) <= int(total), 'invalid_plan_counts')
    require(progress['implementation_state'] in ('in_progress', 'complete', 'completed'),
            'unknown_implementation_state')
    last = progress['last_completed_plan_commit']
    require(re.fullmatch(r'[0-9]+\.[a-z]+(?:[1-9][0-9]*)?\.[WRC]', last) is not None,
            'invalid_last_plan_commit')
    progress['implementation_plan_commits_completed'] = int(completed)
    progress['implementation_plan_commits_total'] = int(total)
    return progress


def _obligation(root, *, commit_id, final, unmeasured_build):
    """Resolve the committed policy before classifying a build's actual evidence."""
    policy = object_bytes((Path(root) / POLICY_PATH).read_bytes())
    require(type(policy.get('format_version')) is int and policy in (LEGACY_POLICY, POLICY),
            'invalid_resource_measurement_policy')
    require(type(final) is bool, 'invalid_final_request')
    require(commit_id is None or type(commit_id) is str and bool(commit_id),
            'invalid_resource_commit_id')
    progress = read_plan_progress(root)
    if unmeasured_build is not None and not final and policy == POLICY:
        return WAIVED
    if (final or (commit_id or '').startswith('20.n.')
            or progress['implementation_state'] != 'in_progress'
            or progress['implementation_plan_commits_completed'] == progress['implementation_plan_commits_total']):
        return 'required'
    last = progress['last_completed_plan_commit']
    if not last.startswith('20.n.'):
        return 'deferred'
    maintenance = policy['license_packaging_deferral']
    if (last == maintenance['after_plan_commit']
            and unmeasured_build == maintenance['core_build_sha256']
            and commit_id in maintenance['commit_ids']):
        return 'deferred'
    return 'required'


def final_required(root, *, commit_id=None, final=False, unmeasured_build=None):
    return _obligation(root, commit_id=commit_id, final=final,
                       unmeasured_build=unmeasured_build) == 'required'


def evaluate(root, *, expected_build, commit_id=None, final=False):
    """Return an honest obligation status, separately from measured status."""
    require(type(expected_build) is str
            and re.fullmatch(r'[0-9a-f]{64}', expected_build) is not None,
            'invalid_expected_build')
    directory = Path(root) / 'verification/fixtures/analyzer-resources-builds' / expected_build
    try:
        directory.lstat()  # A dangling link is supplied evidence and must be checked.
    except FileNotFoundError:
        exists = False
    else:
        exists = True
    obligation = _obligation(root, commit_id=commit_id, final=final,
                             unmeasured_build=None if exists else expected_build)
    required = obligation == 'required'
    measurement = check(directory, expected_build=expected_build) if exists else None
    measured = 'missing' if measurement is None else measurement['status']
    # An invalid supplied proof is never hidden by deferral. Valid measured
    # failures remain visible; optimization is due at final acceptance.
    if measured == 'blocked':
        status = 'blocked'
    elif not required:
        status = obligation
    else:
        status = 'blocked' if measured == 'missing' else measured
    final_obligation = 'pending'
    if status == WAIVED:
        final_obligation = WAIVED
    elif required and status == 'passed':
        final_obligation = 'satisfied'
    return {
        'format_version': 1, 'policy_id': POLICY['policy_id'],
        'status': status, 'expected_build_sha256': expected_build,
        'measurement_status': measured, 'measurement': measurement,
        'final_required': required,
        'final_obligation': final_obligation,
        'release_approved': False, 'human_corpus_review_completed': False,
    }
