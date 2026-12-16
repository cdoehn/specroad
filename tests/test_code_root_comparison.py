"""Small comparisons against a local file view and the existing Python host."""
from hashlib import sha256
from shutil import copytree

from specroad.authoring.code_qualification import project_code_services
from specroad.cli.application import execute
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.security import ProjectBoundary
from specroad.storage.record_artifact import RecordArtifact
from specroad.verification.code_reference_state import assess_code_reference
from support.git_objects import GitFixture
from support.model import put
from support.native_plan_authoring import files, setup
from support.records import record_value
from support.scenario_authoring import run_as_author


def _model(root, value):
    return setup(root, with_plan=False, bundled=False, artifacts=[record_value('document'), value])


def test_native_check_matches_the_reader_on_a_separate_model_copy(tmp_path):
    raw = b'first\r\nkept\r\n'
    value = record_value('code_ref', path='src/example.py', reference_kind='line_range',
                         start_line=2, end_line=2, encoding='utf-8',
                         file_sha256=sha256(raw).hexdigest(),
                         selection_sha256=sha256(b'kept\n').hexdigest())
    # The old view exposes the file under the model. The isolated copy
    # instead has another working file under the same logical name.
    original = _model(tmp_path / 'original', value)
    model = copytree(original, tmp_path / 'model')
    checkout = tmp_path / 'checkout'
    path = artifact_path('code_ref', value['id'], 'SR')
    record = RecordArtifact((original / path).read_bytes(), expected_type='code_ref', path=path)
    put(model, value['path'], raw)
    argv = ['code-ref', 'check', record.id, '--format', 'json']
    for content, state in ((raw, 'current'), (b'edit\nkept\n', 'current'),
                           (b'preface\n' + raw, 'relocated'), (b'other\n', 'stale'),
                           (b'kept\nother\nkept\n', 'stale'), (None, 'missing')):
        for root in original, checkout:
            if content is None:
                (root / value['path']).unlink()
            else:
                put(root, value['path'], content)
        before = files(tmp_path)
        expected = assess_code_reference(ProjectBoundary(checkout), record).data
        local = execute(argv, cwd=original).result
        native = execute([*argv, '--code-root', '../checkout'], cwd=model).result
        assert local.exit_code == native.exit_code == 0 and local.complete and native.complete
        observed = native.as_dict()['result']
        assert observed == local.as_dict()['result']
        assert observed['state'] == state
        assert observed['file_sha256'] == (None if content is None else sha256(content).hexdigest())
        for field in ('path', 'state', 'reason', 'diagnostics', 'new_position', 'git_commit'):
            assert observed[field] == expected[field]
        assert files(tmp_path) == before
    # The missing external file cannot shadow a later project-local read.
    assert execute(argv, cwd=model).result.result['state'] == 'current'


def test_full_strict_validation_matches_host_bound_copy(tmp_path):
    raw = b'pass\n'
    value = record_value('code_ref', path='src/reader.py', file_sha256=sha256(raw).hexdigest())
    checkout = tmp_path / 'checkout'
    source = put(checkout, value['path'], raw)
    original = _model(checkout / 'model', value)
    model = copytree(original, tmp_path / 'model')
    argv = ['validate', '--strict', '--jobs', '6', '--format', 'json']
    for content in (raw, b'edit\n'):
        source.write_bytes(content)
        before = files(tmp_path)
        host = InvocationContextBuilder(restore_services=project_code_services(checkout, None))
        control = execute(argv, cwd=original, context_builder=host).result
        native = execute([*argv, '--project', 'model', '--code-root', 'checkout'], cwd=tmp_path).result
        assert control.exit_code == native.exit_code
        assert control.complete == native.complete
        old, new = control.as_dict(), native.as_dict()
        # Each copy has its own absolute path in both the envelope and preflight.
        # Check those bindings independently, then compare every other field.
        for body, root in ((old, original), (new, model)):
            for section in (body['project'], body['summary']['preflight']):
                assert section['project_root'] == str(root.resolve())
                del section['project_root']
        assert jcs(old) == jcs(new)
        if content == raw:
            assert native.exit_code == 0 and native.complete, new
            assert value['id'] in native.result['checked_ids']
            assert native.result['source_report']['validation_scope'] == 'loaded_model'
        else:
            assert native.exit_code == 3 and not native.complete, new
            assert native.diagnostics[0].rationale == 'restore_code_reference_not_current'
        assert files(tmp_path) == before


def test_manual_range_refresh_reads_the_pinned_blob_for_reselection(tmp_path):
    raw = b'first\nsecond\n'
    git = GitFixture(tmp_path / 'checkout')
    commit = git.commit({'example.py': raw})
    value = record_value('code_ref', path='example.py', reference_kind='line_range',
                         start_line=1, end_line=1, encoding='utf-8',
                         file_sha256=sha256(raw).hexdigest(), selection_sha256=sha256(b'first\n').hexdigest(),
                         git_commit=commit, git_blob=git.object('blob', raw))
    model = _model(tmp_path / 'model', value)
    put(model, value['path'], b'first\nmodel\n')
    put(git.root, value['path'], b'first\nworking\n')
    before = files(tmp_path)
    result = run_as_author(model, ['code-ref', 'refresh', value['id'], '--expected-revision', '1',
                                   '--code-root', '../checkout', '--accept-file-sha256', value['file_sha256'],
                                   '--start-line', '2', '--end-line', '2', '--dry-run'])
    assert result.exit_code == 0, result.as_dict()
    operation, = result.result['outcome']['plan']['operations']
    assert operation['target'] == value['id']
    changes = {row['path']: row['value'] for row in operation['patch'] if row['op'] == 'replace'}
    assert changes['/start_line'] == changes['/end_line'] == 2
    assert changes['/selection_sha256'] == sha256(b'second\n').hexdigest()
    assert files(tmp_path) == before
