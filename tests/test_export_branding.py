"""Media admission, source bindings and file effects of the render switch."""
from base64 import b64decode
from hashlib import sha256
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

import pytest

from specroad.cli.application import dispatch_result, execute_request
from specroad.documents._export_mark import PNG_BASE64
from specroad.documents._plan_office import _flat_document
from specroad.documents.plan_rendering import render_plan
from support.inspection import inspection_project
from support.plan_views import PLAN, carrier, supplied
from support.read_only import inventory, no_write_attempts
from support.records import record_value
from test_plan_html_export import project, render


class Resources(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.icons = []
        self.images = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == 'link':
            assert dict(attrs)['rel'] == 'icon'
            self.icons.append(dict(attrs)['href'])
        if tag == 'img':
            self.images.append(dict(attrs)['src'])


def checked_html(outcome, *, marked):
    assert outcome.exit_code == 0, outcome.as_dict()
    payload = outcome.as_dict()['result']
    assert payload['generated'] and not payload['normative'] and not payload['write_authorized']
    rendered = payload.pop('rendered')
    raw = rendered['utf8'].encode()
    assert (rendered['size'], rendered['sha256']) == (len(raw), sha256(raw).hexdigest())
    resources = Resources(rendered['utf8'])
    allowed = ['data:image/png;base64,' + PNG_BASE64] if marked else []
    assert resources.icons == resources.images == allowed
    return payload, raw


def test_document_alias_and_structured_primary_view_preserve_the_read_binding(tmp_path):
    doc = record_value('document')
    inspection_project(tmp_path, artifacts=[doc])
    before = inventory(tmp_path)
    for flag, value in (('--document', doc['id']), ('--view', 'specification')):
        options = {'--project': str(tmp_path), '--output-format': 'html', flag: value}
        with no_write_attempts():
            normal = dispatch_result(['document', 'render', flag, value, '--project', str(tmp_path),
                                      '--output-format', 'html'])
            plain = execute_request({'command_id': 'render',
                'options': {**options, '--no-branding': True}}).result
        assert checked_html(normal, marked=True)[0] == checked_html(plain, marked=False)[0]
    assert inventory(tmp_path) == before


def test_plan_opt_out_binds_published_bytes_and_never_touches_the_carrier(tmp_path):
    root = project(tmp_path/'p', carrier(rows=[]))
    before = inventory(root)
    with no_write_attempts():
        marked = render(root, '--plan', PLAN)
        plain = render(root, '--plan', PLAN, '--no-branding')
    expected, content = checked_html(plain, marked=False)
    assert checked_html(marked, marked=True)[0] == expected
    assert inventory(root) == before
    output = tmp_path/'out'
    output.mkdir()
    result = render(root, '--plan', PLAN, '--no-branding', '--output-root', str(output),
                    '--output', 'one.html')
    assert result.exit_code == 0, result.as_dict()
    receipt = result.as_dict()['result']['data']['publication']
    assert (output/'one.html').read_bytes() == content
    assert receipt['sha256'] == sha256(content).hexdigest() and receipt['size'] == len(content)
    assert inventory(root) == before


def test_plan_data_exports_are_independent_of_the_mark():
    model = supplied(raw=carrier(rows=[]))
    with no_write_attempts():
        for fmt in ('markdown', 'json', 'csv'):
            assert render_plan(model, PLAN, fmt, branding=False) == render_plan(model, PLAN, fmt)


@pytest.mark.parametrize('branding', [True, False])
def test_office_input_only_admits_the_fixed_raster_and_no_external_references(branding):
    supplied_model = supplied(raw=carrier(rows=[]))
    data, _ = render_plan(supplied_model, PLAN, 'pdf')
    data['records'][0]['description'] = '<draw:image xlink:href="https://invalid.test/image"/>'
    with no_write_attempts():
        document = ET.fromstring(_flat_document(data, branding=branding))
    assert not any(name.endswith('}href') for node in document.iter() for name in node.attrib)
    images = document.findall('.//{*}image')
    assert len(images) == int(branding)
    binary = [node.text for node in document.iterfind('.//{*}binary-data')]
    assert binary == ([PNG_BASE64] if branding else [])
    if branding:
        assert b64decode(binary[0], validate=True).startswith(b'\x89PNG\r\n\x1a\n')
