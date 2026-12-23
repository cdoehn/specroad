"""Run one partial development gate across GitHub-hosted runners at the pushed SHA."""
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
from verification_support.apply_rotation import (REGISTRY, parallel_command, select_partition,
                                                  selection_receipt)
from verification_support.catalog_check import run_catalog_preflight, validate_preflight_report
from verification_support.commit_tests import plan_required, union_selection
from verification_support.development_packages import checked_times, matrix_reports, package_plan
from verification_support.execution_policy import DEFAULT_DISTRIBUTION
from verification_support.host_execution import select_workers, verify_resources
from verification_support.process_environment import test_environment
from verification_support.selected_contract import verify_observation
from verification_support.ci_package_runtime import preserve_history, write_json
from verification_support.ci_packages import checked_estimates, estimate_on_host, require, selected_pairs
from verification_support.common import json_bytes, read_object
from verification_support.development import (START, WORKFLOW, Push, git, initial_sequence,
                                              next_inputs, plan_for_push, update_times)
from verification_support.identity import platform_identity, source_identity
from verification_support.publication import publish_report
from verification_support.runtime_history import RuntimeHistory, filter_latest, policy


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


def review(_out, env):
    from verification_support.review_changes import summary

    report = summary(ROOT, env['SR_BEFORE'], env['GITHUB_SHA'], env['GITHUB_REPOSITORY'])
    with Path(env['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as stream:
        print(report, file=stream)


def inputs(out, env, *, planning=False):
    """Derive the same union and assignment on every checkout, including the verifier."""
    state, state_hash = read_object(out / 'state.json')
    plan, plan_hash = read_object(out / 'plan.json')
    sha = env['GITHUB_SHA']
    require((state['sha'], state['parent'], state['run_id'], state['attempt']) ==
            (sha, env['SR_BEFORE'], int(env['GITHUB_RUN_ID']), int(env['GITHUB_RUN_ATTEMPT']))
            and plan == plan_for_push(ROOT, state) and plan_required(ROOT) and policy(ROOT),
            'Push, policy or test plan changed')
    gate = out / 'gate'
    catalog, _ = read_object(gate / 'catalog.json')
    require(validate_preflight_report(ROOT, catalog, source_identity(ROOT)), 'Unbound collection')
    context = {k: state[k] for k in ('sha', 'parent', 'run_id', 'attempt', 'sequence')}
    context.update(state_sha256=state_hash, test_plan_sha256=plan_hash, python='3.14')
    resources = (select_workers(ROOT)[1] if planning
                 else read_object(gate / 'packages.json')[0]['host_resources'])
    matrix = dict(context=context, host_resources=resources, runners=int(env['SR_RUNNERS']))
    push = Push(sha, state['parent'], state['sequence'], state['times'].copy(), matrix)
    registry, _ = read_object(ROOT / REGISTRY)
    head, sequence, previous = push.commit_context(ROOT, registry)
    pairs = catalog['nodeid_to_test_id']
    partition = select_partition(pairs, registry, sequence, previous)
    snapshot = push.snapshot(pairs.values())
    filtered, runtime = filter_latest(partition, snapshot, allow_empty=True)
    selected, required = union_selection(filtered, pairs, plan, runtime)
    receipt = selection_receipt(registry, (ROOT / REGISTRY).read_bytes(), selected, head,
                                sequence, runtime, required)
    packages = package_plan(matrix, catalog, snapshot, selected, receipt)
    if planning:
        write_json(gate / 'runtime-snapshot.json', snapshot)
        write_json(gate / 'packages.json', packages)
    else:
        require(packages['plan_sha256'] == env['SR_DIGEST']
                and (gate / 'packages.json').read_bytes() == json_bytes(packages)
                and (gate / 'runtime-snapshot.json').read_bytes() == json_bytes(snapshot),
                'Changed development package inputs')
    evidence = dict(matrix=matrix, catalog=catalog, snapshot=snapshot, selected=selected,
                    required=required, runtime=runtime, registry=registry, receipt=receipt)
    return state, plan, push, packages, evidence


def split(out, env):
    require(run_catalog_preflight(ROOT, out / 'gate/catalog.json'), 'Full collection failed')
    state, _, _, packages, evidence = inputs(out, env, planning=True)
    shards = packages['shards']
    include = [dict(shard=s['shard']) for s in shards]
    with Path(env['GITHUB_OUTPUT']).open('a') as stream:
        print('matrix=' + json.dumps(dict(include=include)), file=stream)
        print('digest=' + packages['plan_sha256'], file=stream)
    required = evidence['required']
    with Path(env['GITHUB_STEP_SUMMARY']).open('a') as stream:
        print(f"### Development selection · {state['sha'][:12]}\n\n"
              f"Group {state['sequence'] % 3} of 0–2 · {len(shards)} jobs · "
              f"{packages['rules']['workers']} planning workers per job\n\n"
              f"**{len(packages['tests'])} / {evidence['catalog']['collected_tests']} tests** · "
              f"{required['rotation_tests']} in rotation · "
              f"{len(required['nodeid_to_test_id'])} required · "
              f"{len(required['extra_test_ids'])} added to rotation\n\n"
              "Partial check. Full regression is a separate manual workflow.\n\n"
              "| Job | Tests | Estimated test seconds |\n|---:|---:|---:|", file=stream)
        for s in shards:
            print(f"| {s['shard']} | {len(s['tests'])} | {s['estimated_seconds']} |", file=stream)


def execute(out, env):
    _, _, push, packages, _ = inputs(out, env)
    job = int(env['SR_SHARD'])
    pairs = selected_pairs(packages, job)
    part = out / 'parts' / str(job)
    part.mkdir(parents=True)
    workers, resources = select_workers(ROOT)
    with RuntimeHistory(ROOT) as history:
        history.seed(ROOT)
    nodes = list(pairs)
    (part / 'nodeids.txt').write_text('\n'.join(nodes) + '\n', encoding='utf-8')
    command = parallel_command(ROOT, part, len(nodes), workers)
    command[-1:-1] = ['--sr-apply-commit-id', push.sha]
    code = subprocess.run(command, cwd=ROOT, env=test_environment(env), stdin=subprocess.DEVNULL).returncode
    observed, _ = read_object(part / 'observations.json')
    verify_observation(observed, {n.split('::', 1)[0] for n in pairs}, len(nodes))
    verify_resources(observed, resources)
    require(code == 0 and observed['nodeid_to_test_id'] == pairs
            and source_identity(ROOT) == packages['bindings']['source_sha256']
            and (out / 'gate/packages.json').read_bytes() == json_bytes(packages),
            'Failed tests or changed inputs')
    result = dict(format_version=2, kind='specroad-ci-package-result-v2', shard=job,
                  plan_sha256=packages['plan_sha256'], context=packages['context'],
                  bindings=packages['bindings'], distribution=DEFAULT_DISTRIBUTION,
                  runtime=platform_identity(), workers=workers, host_resources=resources,
                  estimated_seconds_actual_host=estimate_on_host(packages, job, workers),
                  selected_passed=True, full_suite_passed=None, errors=[], process_exit_code=code,
                  exit_code=0, observation=observed)
    write_json(part / 'package-result.json', result)


def preserve(out, env):
    # Runs separately even when pytest exits unsuccessfully or times out.
    job = int(env['SR_SHARD'])
    part = out / 'parts' / str(job)
    preserve_history(ROOT, part / 'runtime-history.sqlite3')
    with RuntimeHistory(ROOT) as history:
        attempts = history.db.execute('SELECT DISTINCT test FROM attempts')
        rows = history.snapshot(row[0] for row in attempts)['tests']
    write_json(part / 'timings.json', dict(plan_sha256=env['SR_DIGEST'], shard=job, tests=rows))


def aggregate(out, env):
    state, plan, push, packages, evidence = inputs(out, env)
    state['pending'] = plan
    gate = out / 'gate'
    complete = env['SR_PARTS_RESULT'] == 'success'
    bad = []
    try:
        for shard in packages['shards']:
            job = shard['shard']
            try:
                record, _ = read_object(gate / 'parts' / str(job) / 'timings.json')
                rows = checked_times(packages, job, record, complete=complete)
                update_times(state['times'], rows)
            except (OSError, KeyError, TypeError, ValueError):
                bad.append(job)
                # With no usable phase record, never prefer an older fast/slow result.
                for identity in selected_pairs(packages, job).values():
                    state['times'][identity] = None
        require(complete and not bad, f"Development jobs: {env['SR_PARTS_RESULT']}, bad timings: {bad}")
        report, observed = matrix_reports(gate, **evidence)
        write_json(gate / 'selection.json', report)
        write_json(gate / 'observations.json', observed)
        acceptance = assemble_apply_acceptance(ROOT, gate, source=report['source_sha256'], head=push.sha,
                                               test_plan=plan, development=push)
        publish_report(out / 'acceptance.json', ROOT, acceptance)
        with Path(env['GITHUB_STEP_SUMMARY']).open('a') as stream:
            print(f"Verified {report['expected_tests']} selected tests across "
                  f"{report['packages']} jobs and {report['workers']} workers.", file=stream)
        state['verified'] = True
    finally:
        save(out, state)


if __name__ == '__main__':
    stages = dict(prepare=prepare, review=review, split=split, run=execute,
                  preserve=preserve, aggregate=aggregate)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=stages)
    stages[parser.parse_args().stage](Path(os.environ['SR_OUT']), os.environ)
