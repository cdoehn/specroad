"""Small native projects exercise previously missing machine-format routes."""
import csv
from hashlib import sha256
from io import StringIO
import json

import pytest

from specroad.bundles import prepare_partial_bundle
from specroad.bundles.extraction import extract_bundle
from specroad.cli import main
from specroad.cli.application import dispatch_result, execute_request
from specroad.documents.exports import export_view
from specroad.model.errors import ModelError
from support.domain import domain_value
from support.inspection import inspection_project
from support.read_only import inventory, no_write_attempts
from support.records import record_value
from support.targets import SCOPE
from test_partial_bundle import scope


def test_native_partial_validation_has_equivalent_json_and_sarif_data(tmp_path):
    origin = tmp_path / 'origin'
    inspection_project(origin, artifacts=[domain_value('release')])
    bundle = prepare_partial_bundle(origin, scope('release'))
    root = tmp_path / 'partial'
    extract_bundle(bundle.source_bytes, root)
    before = inventory(root)
    documents = {}
    for output_format in ('json', 'sarif'):
        out, err = StringIO(), StringIO()
        with no_write_attempts():
            code = main(['validate', '--partial', '--project', str(root),
                '--format', output_format, '--quiet'], stdout=out, stderr=err)
        assert code == 0, out.getvalue()
        assert err.getvalue() == ''
        documents[output_format] = json.loads(out.getvalue())
    assert documents['sarif']['version'] == '2.1.0'
    run = documents['sarif']['runs'][0]
    assert run['invocations'] == [{'executionSuccessful': True, 'exitCode': 0}]
    assert run['properties']['specroad'] == documents['json']
    assert inventory(root) == before


@pytest.mark.parametrize('output_format', ['json', 'csv'])
def test_native_view_machine_export_keeps_selected_values_and_originals(tmp_path, output_format):
    goal = domain_value('goal', title='comma, quote " and Unicode Ω')
    view = record_value('view', scope_descriptor=SCOPE,
        columns=[{'source': {'kind': 'artifact_field', 'pointer': '/title'},
            'heading': 'Title', 'data_type': 'string', 'format': 'plain', 'missing': 'error'}],
        relation_projections=[], grouping=[], sort=[], formats=['json', 'csv', 'markdown', 'html'])
    model = inspection_project(tmp_path, artifacts=[goal, view])
    before = inventory(tmp_path)
    with no_write_attempts():
        result = execute_request({'command_id': 'view.render',
            'arguments': {'id': view['id']}, 'options': {
                '--project': str(tmp_path), '--output-format': output_format, '--format': 'json'}}).result
        expected = export_view(model, view['id'], output_format=output_format)
    assert result.exit_code == 0, result.as_dict()
    payload = result.as_dict()['result']
    rendered = payload['rendered']
    assert rendered == {'utf8': expected.decode(), 'size': len(expected), 'sha256': sha256(expected).hexdigest()}
    if output_format == 'json':
        exported = json.loads(expected)
        assert exported['kind'] == 'view-export-v1'
        assert any(row['artifact_id'] == goal['id'] and row['cells'] == [
            {'type': 'string', 'value': goal['title']}] for row in exported['rows'])
    else:
        rows = list(csv.reader(StringIO(expected.decode(), newline='')))
        assert ['data', '', goal['title']] in rows
        assert json.loads(rows[1][1])['kind'] == 'view-csv-v1'
    assert payload['normative'] is payload['write_authorized'] is payload['approval_granted'] is False
    assert inventory(tmp_path) == before


def test_partial_view_export_retains_boundary_and_does_not_authorize_full_export(tmp_path):
    from specroad.bundles._partial_read import partial_read_snapshot
    from specroad.documents._read_model import PartialDocumentModel
    from test_partial_read_consumers import view_partial
    from test_partial_read_commands_right import checked
    root, bundle, values, members, _ = view_partial(tmp_path, projections=False)
    before = inventory(root)
    view_id = record_value('view')['id']
    with no_write_attempts():
        result = dispatch_result(['view', 'render', view_id, '--project', str(root), '--output-format', 'json'])
        with pytest.raises(ModelError, match='document_target_model_required'):
            export_view(PartialDocumentModel(partial_read_snapshot(root)), view_id)
    payload = checked(result, bundle, members)
    exported = json.loads(payload['rendered']['utf8'])
    assert exported['model_root_sha256'] == bundle.manifest['bundle_model_root_sha256']
    assert [row['artifact_id'] for row in exported['rows']] == [values[-3]['id']]
    assert inventory(root) == before


def test_document_option_selects_the_same_native_document_and_rejects_ambiguity(tmp_path):
    document = record_value('document')
    inspection_project(tmp_path, artifacts=[document])
    before = inventory(tmp_path)
    with no_write_attempts():
        positional = dispatch_result(['render', document['id'], '--project', str(tmp_path)])
        explicit = dispatch_result(['render', '--document', document['id'], '--project', str(tmp_path)])
        duplicate = dispatch_result(['render', document['id'], '--document', document['id'], '--project', str(tmp_path)])
        competing = dispatch_result(['render', '--document', document['id'], '--view', 'roadmap', '--project', str(tmp_path)])
    assert positional.exit_code == explicit.exit_code == 0, explicit.as_dict()
    assert positional.as_dict() == explicit.as_dict()
    assert duplicate.exit_code == competing.exit_code == 2
    assert inventory(tmp_path) == before


@pytest.mark.parametrize('kind', ['document', 'view'])
def test_native_html_keeps_untrusted_values_inert_and_self_contained(tmp_path, kind):
    # This is an injection/resource-boundary oracle, not a layout or wording test.
    from html.parser import HTMLParser
    import re
    class Parsed(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.elements = []
            self.values = []
        def handle_starttag(self, tag, attrs):
            self.elements.append((tag, dict(attrs)))
        def handle_data(self, data):
            self.values.append(data)
    hostile = '<script src="https://invalid.test/x">run()</script><form>Ω & "</form>'
    item = record_value(kind, title=hostile)
    if kind == 'view':
        item.update(scope_descriptor=SCOPE, columns=[{
            'source': {'kind': 'artifact_field', 'pointer': '/title'},
            'heading': hostile, 'data_type': 'string', 'format': 'plain', 'missing': 'error'}],
            relation_projections=[], grouping=[], sort=[], formats=['html'])
    inspection_project(tmp_path, artifacts=[item])
    before = inventory(tmp_path)
    words = ['render', '--document', item['id']] if kind == 'document' else ['view', 'render', item['id']]
    with no_write_attempts():
        result = dispatch_result([*words, '--project', str(tmp_path), '--output-format', 'html'])
    assert result.exit_code == 0, result.as_dict()
    raw = result.as_dict()['result']['rendered']['utf8']
    parsed = Parsed(); parsed.feed(raw); parsed.close()
    assert hostile in ''.join(parsed.values)
    assert not {'script', 'form', 'input', 'iframe', 'object', 'embed', 'base'} & {
        tag for tag, _ in parsed.elements}
    # The only admitted link is a package-owned raster. Reject any other
    # relation, attributes, URL or media type, even with a data: scheme.
    from specroad.documents._export_mark import PNG_BASE64
    links = [attrs for tag, attrs in parsed.elements if tag == 'link']
    icon = {'rel': 'icon', 'type': 'image/png', 'href': 'data:image/png;base64,' + PNG_BASE64}
    assert links == ([icon] if kind == 'document' else [])
    for tag, attrs in parsed.elements:
        assert not any(name.startswith('on') for name in attrs)
        assert not {'action', 'formaction', 'srcset'} & attrs.keys()
        for name in ('href', 'src'):
            if name in attrs:
                assert attrs[name].startswith(('#', 'data:image/'))
        if tag == 'meta':
            assert attrs.get('http-equiv', '').lower() != 'refresh'
    # No external CSS acquisition is needed for either complete native output.
    assert not re.search(r'@import|url\s*\(', raw, re.IGNORECASE)
    assert inventory(tmp_path) == before
