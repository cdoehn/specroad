"""Live document readers bind original plans and reject late source changes.

Only machine-readable observations and source effects are asserted, not markup.
"""
import pytest

from specroad.cli.application import dispatch_result
from specroad.documents import compose_document, resolve_builtin_view, resolve_diagram, resolve_view
from specroad.documents.project_read import document_read_steps
from specroad.query.read_work import complete_read_steps
from support.model import put
from support.plan_views import supplied, view, document_values, PATH, PARENT
from support.read_only import inventory, no_write_attempts
from support.records import ref


CASES = ('document', 'builtin', 'view', 'diagram')


def project(root, case):
    # One two-level plan; only the records consumed by this reader are added.
    values = document_values() if case == 'document' else [view()] if case == 'view' else []
    model = supplied(values)
    for path, raw in model.source_files.items():
        put(root, path, raw)
    return model


def selection(case):
    if case == 'document':
        return 'render', ref('DOC'), {'output_format': 'markdown'}
    if case == 'builtin':
        return 'render', None, {'view': 'traceability', 'output_format': 'markdown'}
    if case == 'view':
        return 'view.render', ref('VIEW'), {'output_format': 'markdown'}
    return 'diagram', 'trace', {'start_id': PARENT, 'direction': 'outgoing',
        'max_depth': 1, 'max_nodes': 3, 'max_edges': 2, 'output_format': 'mermaid'}


def expected(model, case):
    if case == 'document':
        return compose_document(model, ref('DOC')).data
    if case == 'builtin':
        return resolve_builtin_view(model, 'traceability').data
    if case == 'view':
        return resolve_view(model, ref('VIEW')).data
    return resolve_diagram(model, 'trace', start_id=PARENT, direction='outgoing',
        max_depth=1, max_nodes=3, max_edges=2).data


@pytest.mark.parametrize('case', CASES)
def test_public_document_readers_keep_the_complete_native_plan_observation(tmp_path, case):
    root = tmp_path/'project'
    model = project(root, case)
    operation, identifier, options = selection(case)
    words = operation.split('.') + ([] if identifier is None else [identifier])
    if case == 'diagram':
        words.append(options.pop('start_id'))
    for key, value in options.items():
        words += ['--' + key.replace('_', '-'), str(value)]
    before = inventory(root)
    with no_write_attempts():
        result = dispatch_result(words + ['--project', str(root)])
        native = expected(model, case)
    assert result.exit_code == 0 and result.complete
    data = result.as_dict()['result']
    assert data['operation'] == operation and data['data'] == native
    assert data['generated'] and not data['normative']
    assert not data['write_authorized'] and not data['approval_granted']
    assert inventory(root) == before


@pytest.mark.parametrize('case', CASES)
@pytest.mark.parametrize('change', ['prose', 'remove', 'add'])
def test_late_plan_source_change_prevents_publishing_document_success(tmp_path, case, change):
    root = tmp_path/'project'
    project(root, case)
    operation, identifier, options = selection(case)
    steps = document_read_steps(root, operation, identifier, **options)
    before = inventory(root)
    with no_write_attempts():
        assert next(steps) == 'loaded' and next(steps) == 'evaluated'
    assert inventory(root) == before
    path = root/PATH
    if change == 'prose':
        path.write_bytes(path.read_bytes().replace(b'Original plan prose.', b'Changed plan prose.', 1))
    elif change == 'remove':
        path.unlink()
    else:
        # Membership must be rechecked even for a newly added invalid carrier.
        path.with_name('SR-IPLAN-' + '0'*25 + 'Z.md').write_bytes(b'invalid plan')
    changed = inventory(root)
    with no_write_attempts():
        result = complete_read_steps(steps)
    assert result.exit_code == 6 and not result.complete and result.result is None
    assert inventory(root) == changed


@pytest.mark.parametrize('case', CASES)
def test_document_reader_cannot_ignore_an_invalid_plan_source(tmp_path, case):
    root = tmp_path/'project'
    project(root, case)
    (root/PATH).write_bytes(b'invalid plan')
    before = inventory(root)
    operation, identifier, options = selection(case)
    with no_write_attempts():
        result = complete_read_steps(document_read_steps(root, operation, identifier, **options))
    assert result.exit_code == 3 and not result.complete and result.result is None
    assert inventory(root) == before
