"""Complete projects travel back into the original Git checkout as a reviewed diff."""
from hashlib import sha256
from pathlib import Path
import subprocess
from zipfile import ZipFile

from chatbot_project_diff import project as verified_project, write_patch
from specroad.bundles.extraction import extract_bundle
from specroad.cli.application import dispatch_result
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support.domain import domain_value
from support.model import put
from support.plan_bundles import project
from support.plan_coverage import binding
from support.plan_sources import block, small_source
from support.portable import build_distribution
from support.records import record_value, ref
from support.transport_opening import offline, opening_request
from support.transport_outbound import register, request, run_request


def test_return_to_unchanged_git_checkout_preserves_metadata_and_unrelated_paths(tmp_path):
    distribution = build_distribution(tmp_path / 'distribution')
    host, remote = tmp_path / 'host', tmp_path / 'chat'
    host.mkdir()
    remote.mkdir()
    checkout = host / 'repository'
    reqs = [domain_value('requirement', id=ref('REQ', n)) for n in ('0', '1')]
    obsolete = domain_value('goal')
    project(checkout, bundled=False, artifacts=[record_value('document'), obsolete, *reqs])
    unrelated = checkout / 'notes.txt'
    unrelated.write_bytes(b'local ordinary Git file\n')
    register(host, checkout)
    git = ['git', '-C', str(checkout)]
    head = subprocess.check_output([*git, 'rev-parse', 'HEAD'])
    outbound = request(host, checkout, distribution[1])
    assert run_request(host, outbound, source=distribution[0])['code'] == 0
    source = host / 'output/handoff.zip'
    handoff = {'source': source, 'runtime': Path(outbound['options']['--patchharbor-pyz'])}
    assert offline(remote, distribution[0], opening_request(remote, handoff, extract=True))['code'] == 0
    work = remote / 'sandbox/project'
    with ZipFile(source) as archive:
        before = archive.read('project/project.zip')
    (host / 'base.zip').write_bytes(before)

    for number, item in enumerate(reqs):
        item.update(revision=2, statement=f'Edited requirement {number}.')
        put(work, artifact_path('requirement', item['id'], 'SR'), jcs(item))
    _, plan, entry = small_source(entry_title='Deliver both edits')
    entry['requirement_bindings'] = [binding(row, n) for n, row in enumerate(reqs)]
    plan_path = artifact_path('implementation_plan', plan['id'], 'SR')
    put(work, plan_path, block('# [PLAN] Implementation', plan, plan['description']) +
        block('## [ ] [A] Deliver both edits', entry, entry['description']))
    removed = artifact_path('goal', obsolete['id'], 'SR')
    (work / removed).unlink()
    added = domain_value('goal', id=ref('GOAL', '2'))
    added_path = artifact_path('goal', added['id'], 'SR')
    put(work, added_path, jcs(added))
    assert dispatch_result(['validate', '--project', str(work), '--strict', '--format', 'json']).exit_code == 0
    output_dir = remote / 'return'
    output_dir.mkdir()
    result = dispatch_result(['bundle', 'create', '--project', str(work), '--scope', 'project',
                              '--output-root', str(output_dir), '--output', 'edited-project.zip'])
    assert result.exit_code == 0, result.as_dict()
    returned = output_dir / 'edited-project.zip'
    digest = result.as_dict()['result']['file']['sha256']
    extract_bundle(returned.read_bytes(), host / 'inspected', expected_sha256=digest)
    assert (host / 'inspected' / plan_path).read_bytes() == (work / plan_path).read_bytes()
    assert subprocess.check_output([*git, 'status', '--porcelain']) == b''
    original = verified_project(host / 'base.zip', sha256(before).hexdigest())
    changed = verified_project(returned, digest)
    patch_file = host / 'review.patch'
    with patch_file.open('xb') as output:
        write_patch(original, changed, output)
    subprocess.run([*git, 'apply', '--check', '-p1', patch_file], check=True)
    subprocess.run([*git, 'apply', '-p1', patch_file], check=True)
    assert not (checkout / removed).exists() and (checkout / added_path).read_bytes() == jcs(added)
    assert all((checkout / path).read_bytes() == raw for path, raw in changed.files.items())
    assert unrelated.read_bytes() == b'local ordinary Git file\n'
    assert subprocess.check_output([*git, 'rev-parse', 'HEAD']) == head
    assert not (checkout / 'bundle-manifest.json').exists()
    assert dispatch_result(['validate', '--project', str(checkout), '--strict', '--format', 'json']).exit_code == 0


def test_concurrent_title_conflict_resolves_with_backup_and_preserves_local_edit(tmp_path):
    import base64
    import json
    from specroad.bundles import prepare_project_bundle
    from specroad.merge import SourceRequest, load_merge_sources
    from support.merge_relations import history_for
    from support.migration_cli import invoke, success
    from support.reference_project import records, write

    ours = tmp_path / 'checkout'
    theirs = tmp_path / 'chat'
    values = records(0, 2)
    write(ours, values)
    base = tmp_path / 'base.zip'
    base.write_bytes(prepare_project_bundle(ours).source_bytes)
    write(theirs, values)
    first, second = values[-2:]
    paths = [artifact_path('requirement', item['id'], 'SR') for item in (first, second)]
    put(ours, paths[0], jcs({**first, 'revision': 2, 'title': 'Host title'}))
    put(ours, paths[1], jcs({**second, 'revision': 2, 'statement': 'Retain the local edit.'}))
    put(theirs, paths[0], jcs({**first, 'revision': 2, 'title': 'Chat title'}))
    incoming = tmp_path / 'edited-project.zip'
    incoming.write_bytes(prepare_project_bundle(theirs).source_bytes)
    roles = {'base': (base, 'bundle'), 'ours': (ours, 'local'), 'theirs': (incoming, 'bundle')}
    requests = {k: {'root': str(path), 'kind': kind, 'reference': None} for k, (path, kind) in roles.items()}
    sources = load_merge_sources(*(SourceRequest(**r) for r in requests.values()))
    history = history_for(sources)
    history_path = put(tmp_path, 'history.json', jcs(history))
    inputs = put(tmp_path, 'inputs.json', jcs({'format_version': 'merge-resolution-inputs-v1',
                                               'sources': requests, 'history': history}))
    sides = {f'--{r}': str(p) for r, (p, k) in roles.items()}
    sides.update({'--base-kind': 'bundle', '--theirs-kind': 'bundle'})
    options = {**sides, '--history': str(history_path), '--plan-id': 'MP-' + '0'*25 + '1'}
    prepared = success(invoke('merge.plan', options, authorize=False))
    raw = base64.b64decode(prepared['plan_bytes_base64'], validate=True)
    file = put(tmp_path, 'conflicts.json', raw)
    listed = success(invoke('merge.conflicts', {}, arguments={'merge_plan': str(file)}))
    conflict, = listed['plan']['conflicts']
    assert conflict['pointer'] == '/title'
    when = '2026-12-10T09:00:00Z'
    resolved = success(invoke('merge.resolve', {'--inputs': str(inputs), '--take': 'theirs',
        '--expected-plan-sha256': sha256(raw).hexdigest(), '--conflict': conflict['conflict_id'],
        '--actor-type': 'human', '--actor-id': 'editor', '--resolved-at': when},
        arguments={'merge_plan': str(file)}))
    decision = put(tmp_path, 'resolved.json', jcs(resolved['plan']))
    assert not resolved['plan']['unresolved_conflict_ids']
    publication = success(invoke('merge.plan', {**options, '--resolutions': str(decision),
        '--expected-plan-sha256': resolved['plan_sha256'], '--for-apply': True, '--project': str(ours),
        '--change-plan-id': 'CP-chatbot-merge', '--actor-type': 'human', '--actor-id': 'editor',
        '--planned-at': when}))
    plan_file = put(tmp_path, 'publish.json', jcs(publication['change_plan']))
    backup = tmp_path / 'backup'
    backup.mkdir()
    publish = {**sides, '--project': str(ours), '--backup-root': str(backup), '--backup': 'source.zip',
               '--expected-plan-sha256': publication['change_plan_sha256'], '--transaction-id': 'chatbot-merge'}
    args = {'merge_plan': str(plan_file)}
    preview = success(invoke('merge.apply', {**publish, '--dry-run': True}, arguments=args, authorize=False))
    assert not preview['project_writes_performed'] and not (backup / 'source.zip').exists()
    assert success(invoke('merge.apply', publish, arguments=args))['project_writes_performed']
    assert (backup / 'source.zip').is_file()
    assert json.loads((ours / paths[0]).read_bytes())['title'] == 'Chat title'
    assert json.loads((ours / paths[1]).read_bytes())['statement'] == 'Retain the local edit.'
    assert dispatch_result(['validate', '--project', str(ours), '--strict']).exit_code == 0
