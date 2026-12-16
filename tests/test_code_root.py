"""One invocation, two source files with the same logical name."""
from hashlib import sha256

from specroad.cli.application import execute, execute_request
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.model.canonical import canonical_json_bytes as jcs
from support.git_objects import GitFixture
from support.linked_authoring import linked_project
from support.model import put
from support.native_plan_authoring import ALLOW, files, proposal_input
from support.records import record_value
from support.scenario_authoring import run_as_author
from test_linked_authoring import read_artifact


def test_capture_and_check_keep_project_and_explicit_checkout_separate(tmp_path):
    project = linked_project(tmp_path / 'model')
    checkout = tmp_path / 'source'
    checkout.mkdir()
    put(project, 'example.py', b'different\n')
    raw = b'first\nsecond\n'
    put(checkout, 'example.py', raw)
    before = files(checkout)
    args = ['--project', 'model', '--code-root', 'source']
    created = run_as_author(tmp_path, ['code-ref', 'capture', 'example.py', '--summary', *args])
    assert created.exit_code == 0, created.as_dict()
    target, = created.result['outcome']['created_artifacts']
    record = read_artifact(project, 'code_ref', target)
    assert record['path'] == 'example.py' and record['file_sha256'] == sha256(raw).hexdigest()
    snapshot = files(project)
    inspected = execute(['code-ref', 'check', target, *args, '--format', 'json'], cwd=tmp_path).result
    assert inspected.exit_code == 0 and inspected.result['state'] == 'current'
    assert files(checkout) == before and files(project) == snapshot


def test_validate_and_inspect_share_the_callers_checkout_only_for_one_call(tmp_path):
    raw = b'pass\n'
    record = record_value('code_ref', path='reader.py', file_sha256=sha256(raw).hexdigest())
    project = linked_project(tmp_path / 'model', [record])
    source = tmp_path / 'checkout'
    put(project, 'reader.py', b'other\n')
    put(source, 'reader.py', raw)
    before = files(tmp_path)
    options = {'--project': '../model', '--code-root': '.', '--format': 'json'}
    request = {'command_id': 'validate', 'options': options}
    serial = execute_request(request, cwd=source).result
    assert serial.exit_code == 0 and serial.complete, serial.as_dict()
    assert record['id'] in serial.result['checked_ids']
    jobs = execute(['validate', '--jobs', '2', '--project', 'model',
                    '--code-root', str(source), '--format', 'json'], cwd=tmp_path).result
    assert jobs.exit_code == 0 and jobs.result == serial.result
    inspected = execute_request({'command_id': 'project.inspect', 'options': options}, cwd=source).result
    assert inspected.exit_code == 0 and inspected.complete, inspected.as_dict()
    assert inspected.result['semantic']['artifact_counts']['code_ref'] == 1
    unbound = execute(['validate', '--format', 'json'], cwd=project).result
    assert unbound.exit_code == 5 and not unbound.complete
    assert files(tmp_path) == before


def test_git_reference_uses_selected_repository_even_with_other_working_bytes(tmp_path):
    git = GitFixture(tmp_path / 'checkout')
    raw = b'stored\n'
    oid = git.commit({'example.py': raw})
    blob = git.object('blob', raw)
    put(git.root, 'example.py', b'edited\n')
    record = record_value('code_ref', path='example.py', file_sha256=sha256(raw).hexdigest(),
                          git_commit=oid, git_blob=blob)
    project = linked_project(tmp_path / 'model', [record])
    before = files(tmp_path)
    result = execute(['code-ref', 'check', record['id'], '--code-root', '../checkout',
                      '--format', 'json'], cwd=project).result
    assert result.exit_code == 0 and result.result['state'] == 'current', result.as_dict()
    assert result.result['git_commit'] == oid and result.result['file_sha256'] == sha256(raw).hexdigest()
    assert files(tmp_path) == before


def test_saved_refresh_requires_the_exact_external_preimage_and_target(tmp_path):
    original = b'old\n'
    record = record_value('code_ref', path='example.py', file_sha256=sha256(original).hexdigest())
    project = linked_project(tmp_path / 'model', [record])
    source = tmp_path / 'checkout'
    changed = b'new\n'
    put(source, 'example.py', changed)
    put(project, 'example.py', original)
    before = files(project)
    flags = ['--project', 'model', '--code-root', 'checkout', '--request-id', 'save-refresh']
    preview = run_as_author(tmp_path, ['code-ref', 'refresh', record['id'], '--expected-revision', '1',
                                     '--accept-file-sha256', sha256(changed).hexdigest(), '--dry-run', *flags])
    assert preview.exit_code == 0, preview.as_dict()
    plan = jcs(preview.as_dict()['result']['outcome']['plan'])
    assert str(source).encode() not in plan and b'--code-root' not in plan
    put(tmp_path, 'saved.json', plan)
    apply = ['change', 'apply', 'saved.json', *flags]
    put(source, 'example.py', b'unreviewed\n')
    rejected = run_as_author(tmp_path, apply)
    assert rejected.exit_code == 6 and files(project) == before, rejected.as_dict()
    put(source, 'example.py', changed)
    result = run_as_author(tmp_path, apply)
    assert result.exit_code == 0, result.as_dict()
    updated = read_artifact(project, 'code_ref', record['id'])
    assert updated['file_sha256'] == sha256(changed).hexdigest() and updated['revision'] == 2
    assert (project / 'example.py').read_bytes() == original and (source / 'example.py').read_bytes() == changed


def test_proposal_check_reopens_the_relative_code_path_under_the_selected_root(tmp_path):
    project = linked_project(tmp_path / 'model')
    source = tmp_path / 'checkout'
    put(source, 'code.txt', b'present\n')
    put(tmp_path, 'draft.json', jcs(proposal_input()))
    host = InvocationContextBuilder(publication_authority=ALLOW)
    draft = execute(['code-ref', 'capture', 'code.txt', '--as-proposal', '--proposal-input', 'draft.json',
                     '--actor-type', 'ai', '--actor-id', 'writer', '--request-id', 'new-reference',
                     '--project', 'model', '--code-root', 'checkout', '--summary', '--format', 'json'],
                    cwd=tmp_path, context_builder=host).result
    assert draft.exit_code == 0, draft.as_dict()
    proposal = draft.result['outcome']['proposal_id']
    assert str(source).encode() not in jcs(read_artifact(project, 'proposal', proposal))
    args = ['proposal', 'check', proposal, '--code-root', str(source), '--format', 'json']
    checked = execute(args, cwd=project).result
    assert checked.exit_code == 0 and checked.result['passed'], checked.as_dict()
    put(source, 'code.txt', b'changed\n')
    stale = execute(args, cwd=project).result
    assert stale.exit_code != 0 and not stale.result['passed'], stale.as_dict()
