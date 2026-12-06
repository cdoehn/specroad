"""Public plan selection and generated-file effects using one small native carrier."""
from hashlib import sha256

import pytest

from specroad.cli.application import dispatch_result
from support.model import put
from support.plan_views import DONE, OPEN, OPTIONAL, PARENT, PATH, PLAN, carrier, supplied


def project(root, raw=None):
    model = supplied(raw=carrier() if raw is None else raw)
    for path, content in model.source_files.items():
        put(root, path, content)
    return root


def render(root, *options):
    return dispatch_result(['render', '--project', str(root), *options])


def test_plan_export_binds_the_original_order_hierarchy_and_stored_checkboxes(tmp_path):
    root = project(tmp_path/'project')
    original = (root/PATH).read_bytes()
    result = render(root, '--plan', PLAN)
    assert result.exit_code == 0
    payload = result.as_dict()['result']
    data = payload['data']
    assert [r['id'] for r in data['records']] == [PLAN, PARENT, DONE, OPEN, OPTIONAL]
    assert data['records'][1]['children'] == [DONE, OPEN]
    assert [r['implemented'] for r in data['records'][1:]] == [True, True, False, False]
    assert [r['description'].strip() for r in data['records']] == ['Original plan prose.'] + ['Entry prose.'] * 4
    assert data['source'] == PATH and data['source_sha256'] == sha256(original).hexdigest()
    assert payload['rendered']['size'] > 0 and payload['generated'] and not payload['normative']
    assert (root/PATH).read_bytes() == original and not (root/'generated').exists()


def test_plan_file_contains_exactly_the_inline_bytes_and_cannot_replace_an_existing_file(tmp_path):
    root = project(tmp_path/'project')
    inline = render(root, '--plan', PLAN, '--output-format', 'html').as_dict()['result']['rendered']
    result = render(root, '--plan', PLAN, '--output', 'plan.html')
    assert result.exit_code == 0
    data = result.as_dict()['result']
    receipt = data['data']['publication']
    assert data['rendered'] is None and receipt['kind'] == 'plan-export-publication-v1'
    assert receipt['path'] == 'generated/plan.html' and receipt['size'] == inline['size']
    path = root/receipt['path']
    assert receipt['format'] == 'html' and receipt['media_type'] == 'text/html'
    assert path.read_bytes() == inline['utf8'].encode() and receipt['sha256'] == inline['sha256']
    path.write_bytes(b'owned elsewhere')
    assert render(root, '--plan', PLAN, '--output', 'plan.html').exit_code == 6
    assert path.read_bytes() == b'owned elsewhere'


@pytest.mark.parametrize('args,code', [
    (['--plan', PARENT], 3),
    (['--plan', PLAN, '--view', 'roadmap'], 2),
    ([PLAN, '--plan', PLAN], 2),
    (['--plan', PLAN, '--output-format', 'pdf'], 2),
    (['--view', 'traceability', '--output', 'plan.html'], 2),
    (['--plan', PLAN, '--output-root', '/example'], 2),
])
def test_invalid_plan_selector_or_format_has_no_file_effect(tmp_path, args, code):
    root = project(tmp_path/'project')
    result = render(root, *args)
    assert result.exit_code == code and not (root/'generated').exists()


@pytest.mark.parametrize('suffix', ['md', 'json', 'csv'])
def test_text_file_formats_preserve_the_carrier_or_complete_projected_records(tmp_path, suffix):
    import json
    original = carrier().replace(b'Original plan prose.', 'Ort  Zürich — offline.'.encode())
    root = project(tmp_path/'project', original)
    name = 'export.' + suffix
    result = render(root, '--plan', PLAN, '--output', name)
    assert result.exit_code == 0
    receipt = result.as_dict()['result']['data']['publication']
    actual = (root/receipt['path']).read_bytes()
    assert receipt['sha256'] == sha256(actual).hexdigest() and receipt['size'] == len(actual)
    inline = render(root, '--plan', PLAN, '--output-format', receipt['format']).as_dict()['result']
    assert inline['rendered']['utf8'].encode() == actual
    if suffix == 'md':
        assert actual == original
    elif suffix == 'csv':
        import csv
        from io import StringIO
        rows = list(csv.DictReader(StringIO(actual.decode(), newline='')))
        assert [json.loads(row['record_json']) for row in rows] == inline['data']['records']
        assert all(row['source_sha256'] == sha256(original).hexdigest() for row in rows)
    else:
        assert json.loads(actual) == inline['data']
        assert inline['data']['records'][0]['description'].startswith('Ort  Zürich')
    assert (root/PATH).read_bytes() == original


@pytest.mark.parametrize('suffix', ['pdf', 'docx'])
def test_optional_office_adapter_converts_one_short_plan_or_reports_the_missing_runtime(tmp_path, suffix):
    from pathlib import Path
    from zipfile import ZipFile
    root = project(tmp_path/'project', carrier(rows=[]))
    original = (root/PATH).read_bytes()
    result = render(root, '--plan', PLAN, '--output', 'export.' + suffix)
    if not Path('/usr/bin/libreoffice').is_file():
        assert result.exit_code == 5 and not (root/'generated').exists()
    else:
        assert result.exit_code == 0
        receipt = result.as_dict()['result']['data']['publication']
        output = root/receipt['path']
        assert receipt['format'] == suffix and receipt['sha256'] == sha256(output.read_bytes()).hexdigest()
        if suffix == 'pdf':
            assert output.read_bytes().startswith(b'%PDF-') and output.read_bytes().rstrip().endswith(b'%%EOF')
        else:
            from xml.etree import ElementTree as ET
            with ZipFile(output) as package:
                assert package.testzip() is None
                document = ET.fromstring(package.read('word/document.xml'))
                assert PLAN in ''.join(document.itertext())
    assert (root/PATH).read_bytes() == original


def test_external_markdown_and_stale_html_leave_existing_sources_intact(tmp_path):
    from specroad.documents.project_read import document_read_steps
    from specroad.query.read_work import complete_read_steps
    root = project(tmp_path/'project')
    external = tmp_path/'output'
    external.mkdir()
    raw = (root/PATH).read_bytes()
    args = ('--plan', PLAN, '--output-root', str(external))
    result = render(root, *args, '--output', 'copy.md')
    assert result.exit_code == 0 and (external/'copy.md').read_bytes() == raw
    assert not (root/'generated').exists()
    steps = document_read_steps(root, 'render', plan=PLAN, output_root=str(external), output='copy.html')
    assert next(steps) == 'loaded' and next(steps) == 'evaluated'
    changed = raw.replace(b'Original plan prose.', b'Updated plan prose.', 1)
    (root/PATH).write_bytes(changed)
    assert complete_read_steps(steps).exit_code == 6 and not (external/'copy.html').exists()
    assert (root/PATH).read_bytes() == changed and (external/'copy.md').read_bytes() == raw


def test_unavailable_office_and_occupied_destination_do_not_create_output(tmp_path, monkeypatch):
    from specroad.documents import _plan_office
    monkeypatch.setattr(_plan_office, 'OFFICE_BINARY', tmp_path/'absent')
    root = project(tmp_path/'project', carrier(rows=[]))
    assert render(root, '--plan', PLAN, '--output', 'plan.pdf').exit_code == 5
    assert not (root/'generated').exists()
    other = tmp_path/'kept.pdf'
    other.write_bytes(b'keep these bytes')
    (root/'generated').mkdir()
    (root/'generated'/'plan.pdf').symlink_to(other)
    assert render(root, '--plan', PLAN, '--output', 'plan.pdf').exit_code == 6
    assert other.read_bytes() == b'keep these bytes' and (root/'generated'/'plan.pdf').is_symlink()


def test_explicit_partial_member_can_be_read_but_no_file_can_be_published(tmp_path):
    from specroad.bundles import prepare_partial_bundle
    from specroad.bundles.extraction import extract_bundle
    from support.plan_bundles import project as bundle_project, selection
    from support.plan_sources import PLAN as selected
    origin = tmp_path/'origin'
    model = bundle_project(origin, partial=True)
    bundle = prepare_partial_bundle(origin, selection())
    root = tmp_path/'partial'
    extract_bundle(bundle.source_bytes, root, expected_sha256=bundle.sha256)
    src = next(s for s in model.plan_sources if s.sections[0].artifact.data['id'] == selected)
    other = next(s for s in model.plan_sources if s.path != src.path)
    result = render(root, '--plan', selected, '--output-format', 'markdown')
    assert result.exit_code == 0 and result.as_dict()['status'] == 'partial'
    assert result.as_dict()['result']['rendered']['utf8'].encode() == src.source_bytes
    assert render(root, '--plan', other.sections[0].artifact.data['id']).exit_code == 3
    external = tmp_path/'external'
    external.mkdir()
    assert render(root, '--plan', selected, '--output-root', str(external), '--output', 'copy.md').exit_code != 0
    assert not (external/'copy.md').exists()


@pytest.mark.parametrize('body', ['**Größe** and `literal`.', 'See [note](meeting-notes.txt).', 'Spare <part> & cap.'])
def test_free_plan_prose_is_preserved_and_inline_render_needs_no_external_asset(tmp_path, body):
    raw = carrier(rows=[]).replace(b'Original plan prose.', body.encode())
    root = project(tmp_path/'project', raw)
    from support.read_only import inventory, no_write_attempts
    before = inventory(root)
    with no_write_attempts():
        result = render(root, '--plan', PLAN)
    assert result.exit_code == 0
    data = result.as_dict()['result']
    assert data['data']['records'][0]['description'].strip() == body
    assert data['rendered']['sha256'] == sha256(data['rendered']['utf8'].encode()).hexdigest()
    assert inventory(root) == before
