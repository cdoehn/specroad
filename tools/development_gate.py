"""Run one partial development gate on a GitHub-hosted runner at the pushed SHA."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src'), str(ROOT)]

from verification_support.apply_acceptance import assemble_apply_acceptance
from verification_support.apply_rotation import run_apply_partition
from verification_support.ci_package_runtime import preserve_history
from verification_support.ci_packages import checked_estimates, require
from verification_support.common import json_bytes, read_object
from verification_support.development import (START, WORKFLOW, Push, git, initial_sequence,
                                              next_inputs, plan_for_push, update_times)
from verification_support.identity import source_identity
from verification_support.publication import publish_report
from verification_support.runtime_history import RuntimeHistory


def prior_state(repo, parent):
    """Fetch only the state artifact from this workflow on the exact parent."""
    endpoint = f'repos/{repo}/actions/runs?event=push&branch=dev&head_sha={parent}&per_page=100'
    response = json.loads(subprocess.check_output(['gh', 'api', endpoint]))
    runs = [r for r in response['workflow_runs'] if r['path'] == WORKFLOW
            and r['head_sha'] == parent and r['head_branch'] == 'dev' and r['event'] == 'push']
    require(len(runs) == 1 and runs[0]['status'] == 'completed',
            'Expected one completed development run on the parent. Check its status before retrying.')
    run = runs[0]
    name = f"dev-state-{run['id']}-{run['run_attempt']}"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['gh', 'run', 'download', str(run['id']), '--repo', repo,
                        '--name', name, '--dir', tmp], check=True)
        prior, _ = read_object(Path(tmp) / 'state.json')
    base, sequence, pending = next_inputs(prior, run)
    return base, sequence, pending, prior['times']


def save(out, state):
    temp = out / 'state.tmp'
    temp.write_bytes(json_bytes(state))
    temp.replace(out / 'state.json')


def prepare(out, env):
    sha, parent = env['GITHUB_SHA'], env['SR_BEFORE']
    require(env['GITHUB_EVENT_NAME'] == 'push' and env['GITHUB_REF'] == 'refs/heads/dev'
            and re.fullmatch('[a-f0-9]{40}', parent)
            and git(ROOT, 'rev-parse', 'HEAD').strip() == sha, 'Unexpected push context')
    if parent == START:
        estimates, _ = read_object(ROOT / 'verification/ci_runtime_estimates.json')
        base, sequence, pending, times = START, initial_sequence(ROOT), None, checked_estimates(estimates)
    else:
        base, sequence, pending, times = prior_state(env['GITHUB_REPOSITORY'], parent)
    require(re.fullmatch('[a-f0-9]{40}', base) and type(times) is dict, 'Invalid previous state')
    state = dict(format_version=1, sha=sha, parent=parent, run_id=int(env['GITHUB_RUN_ID']),
                 attempt=int(env['GITHUB_RUN_ATTEMPT']), base=base, sequence=sequence,
                 pending=pending, times=times, verified=False)
    out.mkdir()
    save(out, state)
    require(git(ROOT, 'rev-parse', 'HEAD^1').strip() == parent,
            'Push one development commit at a time. This push cannot certify intermediate commits.')
    plan = plan_for_push(ROOT, state)
    publish_report(out / 'plan.json', ROOT, plan)
    print(f'Dev {sha} · N=3 group {sequence % 3} · {len(plan["test_files"])} required files, '
          f'{len(plan["test_ids"])} individual tests, plus rotation', flush=True)


def execute(out, env):
    state, _ = read_object(out / 'state.json')
    plan, _ = read_object(out / 'plan.json')
    sha = env['GITHUB_SHA']
    require((state['sha'], state['parent'], state['run_id'], state['attempt']) ==
            (sha, env['SR_BEFORE'], int(env['GITHUB_RUN_ID']), int(env['GITHUB_RUN_ATTEMPT']))
            and plan == plan_for_push(ROOT, state), 'Push or test plan changed')
    push = Push(sha, state['parent'], state['sequence'], state['times'])
    source = source_identity(ROOT)
    gate = out / 'gate'
    report = run_apply_partition(ROOT, gate, test_plan=out / 'plan.json', commit_id=sha,
                                 development=push)
    state['pending'] = plan
    save(out, state)
    required = report['required_tests']
    summary = (f"### Development selection · {sha[:12]}\n\n"
               f"Group {state['sequence'] % 3} of 0–2 · {report['workers']} workers\n\n"
               f"**{report['expected_tests']} / {report['collected_tests']} tests** · "
               f"{required['rotation_tests']} in rotation · "
               f"{len(required['nodeid_to_test_id'])} required · "
               f"{len(required['extra_test_ids'])} added to rotation\n\n"
               "Partial check. Full regression is a separate manual workflow.\n")
    with Path(env['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as stream:
        stream.write(summary)
    require(report['selected_passed'] is True, 'Development tests failed. Inspect gate observations.')
    acceptance = assemble_apply_acceptance(ROOT, gate, source=source, head=sha,
                                           test_plan=plan, development=push)
    publish_report(out / 'acceptance.json', ROOT, acceptance)
    state['verified'] = True
    save(out, state)


def preserve(out):
    # This separate always() step can still run after interruption of pytest.
    preserve_history(ROOT, out / 'runtime-history.sqlite3')
    state, _ = read_object(out / 'state.json')
    with RuntimeHistory(ROOT) as history:
        attempts = history.db.execute('SELECT DISTINCT test FROM attempts')
        rows = history.snapshot(row[0] for row in attempts)
    if rows['tests']:
        # A started test means the native gate resolved all selectors.
        state['pending'], _ = read_object(out / 'plan.json')
    update_times(state['times'], rows['tests'])
    save(out, state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['prepare', 'run', 'preserve'])
    stage = parser.parse_args().stage
    out = Path(os.environ['SR_OUT'])
    if stage == 'prepare':
        prepare(out, os.environ)
    elif stage == 'run':
        execute(out, os.environ)
    else:
        preserve(out)


if __name__ == '__main__':
    main()
