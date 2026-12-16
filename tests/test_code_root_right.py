"""Independent checkout selection at the CLI boundary, using tiny inputs."""
from dataclasses import replace
from hashlib import sha256
from shutil import copytree

import pytest

from specroad.changes import PublicationAuthority
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.cli.registry import CommandRegistry
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.qualification.services import QualificationServices
from support.git_objects import GitFixture
from support.linked_authoring import linked_project
from support.model import put
from support.native_plan_authoring import files
from support.plan_coverage import requirement
from support.records import record_value
from support.scenario_authoring import run_as_author
from test_linked_authoring import read_artifact


def test_no_fallback_to_model_for_missing_file_or_escaping_link(tmp_path):
    project = linked_project(tmp_path / 'model')
    checkout = tmp_path / 'source'
    checkout.mkdir()
    put(project, 'example.py', b'only in model\n')
    before = files(project)
    command = ['code-ref', 'capture', 'example.py', '--project', str(project),
               '--code-root', 'source', '--dry-run']
    missing = run_as_author(tmp_path, command)
    assert missing.exit_code == 5 and files(project) == before, missing.as_dict()
    link = checkout / 'example.py'
    link.symlink_to(project / 'example.py')
    refused = run_as_author(tmp_path, command)
    assert refused.exit_code == 7 and files(project) == before, refused.as_dict()
    assert link.is_symlink() and list(checkout.iterdir()) == [link]


def test_foreign_cwd_digest_and_relocation_follow_only_the_selected_root(tmp_path):
    owner = requirement(1)
    project = linked_project(tmp_path / 'model', [owner])
    left, right = tmp_path / 'left', tmp_path / 'right'
    original = b'first\nselected\n'
    changed = b'comment\n' + original
    put(left, 'example.py', original)
    put(right, 'example.py', changed)
    put(project, 'example.py', b'never read\n')
    left_before, right_before = files(left), files(right)
    opts = ['--project', 'model', '--code-root']
    result = run_as_author(tmp_path, ['code-ref', 'capture', 'example.py', '--start-line', '2',
                                     '--end-line', '2', '--link', owner['id'], '--summary', *opts, 'left'])
    assert result.exit_code == 0, result.as_dict()
    target, = result.result['outcome']['created_artifacts']
    linked = read_artifact(project, 'requirement', owner['id'])
    relation, = linked['relations']
    assert relation['type'] == 'implemented_by' and relation['target'] == target
    before = files(project)

    def check(root):
        args = ['code-ref', 'check', target, *opts, str(root), '--format', 'json']
        response = execute(args, cwd=tmp_path).result
        assert response.exit_code == 0, response.as_dict()
        return response.result

    current, moved = check('left'), check(right)
    assert current['state'] == 'current' and current['file_sha256'] == sha256(original).hexdigest()
    assert moved['state'] == 'relocated' and moved['new_position']['start_line'] == 3
    assert moved['file_sha256'] == sha256(changed).hexdigest()
    refresh = ['code-ref', 'refresh', target, '--expected-revision', '1', *opts, 'right']
    wrong_checkout = run_as_author(tmp_path, [
        *refresh, '--dry-run', '--accept-file-sha256', current['file_sha256'],
        '--start-line', '3', '--end-line', '3'])
    assert wrong_checkout.exit_code == 6, wrong_checkout.as_dict()
    assert wrong_checkout.details['diagnostic']['reason'] == 'code_reference_observed_hash_changed'
    assert files(project) == before
    result = run_as_author(tmp_path, refresh)
    assert result.exit_code == 0, result.as_dict()
    record = read_artifact(project, 'code_ref', target)
    assert record['path'] == 'example.py' and record['revision'] == 2
    assert record['file_sha256'] == moved['file_sha256'] and record['start_line'] == 3
    assert check(right)['state'] == 'current'
    assert read_artifact(project, 'requirement', owner['id']) == linked
    assert files(left) == left_before and files(right) == right_before
    assert (project / 'example.py').read_bytes() == b'never read\n'


def test_host_code_provider_cannot_be_overridden_by_an_explicit_option(tmp_path):
    project = linked_project(tmp_path / 'model')
    put(tmp_path / 'source', 'example.py', b'first\n')
    before = files(project)
    calls = []
    services = QualificationServices(code_source=lambda model, record: calls.append(record))
    response = execute(['validate', '--code-root', 'source', '--project', 'model', '--format', 'json'],
                       cwd=tmp_path, context_builder=InvocationContextBuilder(restore_services=services)).result
    assert response.exit_code == 7 and not calls
    assert files(project) == before


@pytest.mark.parametrize('replace_root', [False, True], ids=['same-length-edit', 'root-swap'])
def test_authority_change_cannot_publish_an_unobserved_checkout(tmp_path, replace_root):
    root = linked_project(tmp_path / 'model')
    checkout = tmp_path / 'source'
    put(checkout, 'example.py', b'one\n')
    before = files(root)
    requests = []

    def authorize(request):
        if not requests:
            if replace_root:
                checkout.rename(tmp_path / 'former')
                put(checkout, 'example.py', b'one\n')
            else:
                put(checkout, 'example.py', b'two\n')
        requests.append(request)
        return True

    authority = PublicationAuthority('checkout-test', '1', authorize)
    cmd = ['code-ref', 'capture', 'example.py', '--project', 'model',
           '--code-root', 'source', '--request-id', 'capture-verified']
    result = run_as_author(tmp_path, cmd, authority=authority)
    assert requests and result.exit_code == (7 if replace_root else 6), result.as_dict()
    diagnostic = result.details['diagnostic']
    assert diagnostic['write_state'] == 'not_committed'
    assert diagnostic['reason'] == ('unsafe_publication_path' if replace_root
                                    else 'code_reference_observed_hash_changed')
    assert files(root) == before
    assert (checkout / 'example.py').read_bytes() == (b'one\n' if replace_root else b'two\n')


def test_capture_cannot_walk_up_from_checkout_to_access_model(tmp_path):
    root = linked_project(tmp_path / 'model')
    put(root, 'example.py', b'not checkout code\n')
    (tmp_path / 'checkout').mkdir()
    before = files(tmp_path)
    for path in ('../model/example.py', str(root / 'example.py')):
        result = run_as_author(tmp_path, ['code-ref', 'capture', path, '--dry-run',
                              '--project', 'model', '--code-root', 'checkout'])
        assert result.exit_code == 3, result.as_dict()
        assert result.details['diagnostic']['reason'] == 'unsafe_path'
        assert files(tmp_path) == before


def test_mapped_original_and_code_reference_can_use_the_same_relative_name(tmp_path):
    from test_source_batch import PATH, RAW, sample, outcome
    model = tmp_path / 'model'
    sample(model)
    code = b'Only the checkout contains this text.'
    put(tmp_path / 'checkout', PATH, code)
    record = record_value('code_ref', path=PATH, file_sha256=sha256(code).hexdigest())
    put(model, artifact_path('code_ref', record['id'], 'SR'), jcs(record))
    before = files(tmp_path)
    preview = outcome(model, '--code-root', '../checkout', '--dry-run')
    assert preview['source_map']['file_sha256'] == sha256(RAW).hexdigest()
    assert preview['source_map']['entries'][0]['status'] == 'provenance_only'
    assert files(tmp_path) == before


def test_reject_unusable_or_conflicting_root_before_validation(tmp_path):
    linked_project(tmp_path / 'model')
    checkout = tmp_path / 'checkout'
    checkout.mkdir()
    (tmp_path / 'alias').symlink_to(checkout, target_is_directory=True)
    put(tmp_path, 'regular', b'not a directory')
    before = files(tmp_path)
    for name, code, options in (('absent', 5, []), ('regular', 7, []), ('alias', 7, []),
                                ('checkout', 2, ['--partial'])):
        result = execute(['validate', '--project', 'model', '--code-root', name,
                          '--format', 'json', *options], cwd=tmp_path).result
        assert result.exit_code == code and not result.complete, result.as_dict()
    assert files(tmp_path) == before


def _check_request(record):
    return {'command_id': 'code-ref.check', 'arguments': {'target': record['id']},
            'options': {'--project': 'model', '--code-root': 'checkout', '--format': 'json'}}


def test_missing_is_an_observation_but_linked_and_nested_sources_are_errors(tmp_path):
    raw = b'present only under the model\n'
    record = record_value('code_ref', path='src/reader.py', file_sha256=sha256(raw).hexdigest())
    project = linked_project(tmp_path / 'model', [record])
    put(project, record['path'], raw)
    checkout = tmp_path / 'checkout'
    checkout.mkdir()
    request = _check_request(record)
    before = files(project)
    missing = execute_request(request, cwd=tmp_path).result
    assert missing.exit_code == 0 and missing.complete, missing.as_dict()
    assert missing.result['state'] == 'missing' and missing.result['reason'] == 'target_missing'
    assert missing.result['file_sha256'] is None and not files(checkout)

    parent = checkout / 'src'
    parent.symlink_to(project / 'src', target_is_directory=True)
    linked = execute_request(request, cwd=tmp_path).result
    assert linked.exit_code == 7 and not linked.complete and parent.is_symlink()
    parent.unlink()
    put(checkout, record['path'], raw)
    put(parent, 'specroad.json')
    nested = files(checkout)
    blocked = execute_request(request, cwd=tmp_path).result
    assert blocked.exit_code == 7 and not blocked.complete, blocked.as_dict()
    assert files(checkout) == nested and files(project) == before


def test_git_identity_is_required_even_if_working_bytes_match(tmp_path):
    raw = b'same contents\n'
    repo = GitFixture(tmp_path / 'checkout')
    commit = repo.commit({'reader.py': raw})
    other = repo.commit({'reader.py': raw}, parent=commit)
    put(repo.root, 'reader.py', raw)
    record = record_value('code_ref', path='reader.py', file_sha256=sha256(raw).hexdigest(),
                          git_commit=commit, git_blob=repo.object('blob', b'other contents\n'))
    linked_project(tmp_path / 'model', [record])
    request = _check_request(record)
    before = files(tmp_path)
    mismatch = execute_request(request, cwd=tmp_path).result
    assert mismatch.exit_code == 3 and not mismatch.complete, mismatch.as_dict()
    assert mismatch.diagnostics[0].rationale == 'code_reference_git_blob_mismatch'
    request['options']['--git-commit'] = other
    wrong = execute_request(request, cwd=tmp_path).result
    assert wrong.exit_code == 2 and not wrong.complete, wrong.as_dict()
    assert wrong.diagnostics[0].rationale == 'code_reference_git_commit_mismatch'
    assert files(tmp_path) == before


def _check_then_change(root, record, change):
    """Run the actual reader. Introduce the change between its result and delivery."""
    check = builtin_registry().resolve('code-ref.check')
    observations = []

    def interrupted(invocation):
        result = check.handler(invocation)
        observations.append(result)
        change()
        return result

    registry = CommandRegistry((replace(check, handler=interrupted),))
    result = execute_request(_check_request(record), cwd=root, registry=registry).result
    original, = observations
    assert original.exit_code == 0 and original.complete, original.as_dict()
    assert not result.complete and result.result is None, result.as_dict()
    return original.result, result


@pytest.mark.parametrize('event', ['model', 'checkout', 'reference', 'configuration', 'edit', 'appearance'])
def test_observation_stays_bound_until_delivery(tmp_path, event):
    raw = b'one\n'
    record = record_value('code_ref', path='reader.py', file_sha256=sha256(raw).hexdigest())
    model = linked_project(tmp_path / 'model', [record])
    checkout = tmp_path / 'checkout'
    checkout.mkdir()
    if event != 'appearance':
        put(checkout, record['path'], raw)

    def change():
        if event in ('model', 'checkout'):
            path = tmp_path / event
            old = path.rename(tmp_path / 'former')
            copytree(old, path)
        elif event in ('reference', 'configuration'):
            path = model / ('specroad.json' if event == 'configuration'
                            else artifact_path('code_ref', record['id'], 'SR'))
            path.write_bytes(path.read_bytes() + b'\n')
        else:
            put(checkout, record['path'], b'two\n')

    observed, response = _check_then_change(tmp_path, record, change)
    assert observed['state'] == ('missing' if event == 'appearance' else 'current')
    assert response.exit_code == (7 if event in ('model', 'checkout') else 6), response.as_dict()


def test_linked_parent_cannot_redirect_an_already_bound_root(tmp_path):
    raw = b'one\n'
    record = record_value('code_ref', path='reader.py', file_sha256=sha256(raw).hexdigest())
    root = tmp_path / 'caller'
    root.mkdir()
    linked_project(root / 'model', [record])
    put(root / 'checkout', record['path'], raw)

    def redirect():
        moved = root.rename(tmp_path / 'renamed')
        root.symlink_to(moved, target_is_directory=True)

    observed, response = _check_then_change(root, record, redirect)
    assert observed['state'] == 'current'
    assert response.exit_code == 7, response.as_dict()


def test_git_blob_lost_before_delivery_cannot_be_replaced_by_a_working_file(tmp_path):
    repo = GitFixture(tmp_path / 'checkout')
    raw = b'stored\n'
    oid = repo.commit({'reader.py': raw})
    blob = repo.object('blob', raw)
    record = record_value('code_ref', path='reader.py', file_sha256=sha256(raw).hexdigest(),
                          git_commit=oid, git_blob=blob)
    model = linked_project(tmp_path / 'model', [record])
    working = put(repo.root, record['path'], raw)
    original = files(model)
    obj = repo.git / 'objects' / blob[:2] / blob[2:]
    observed, response = _check_then_change(tmp_path, record, obj.unlink)
    assert observed['state'] == 'current' and observed['git_commit'] == oid
    assert response.exit_code == 6, response.as_dict()
    missing = execute_request(_check_request(record), cwd=tmp_path).result
    assert missing.exit_code == 0 and missing.result['state'] == 'missing', missing.as_dict()
    assert missing.result['file_sha256'] is None and missing.result['git_commit'] == oid
    assert files(model) == original and working.read_bytes() == raw and not obj.exists()
