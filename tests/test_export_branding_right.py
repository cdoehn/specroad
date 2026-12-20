"""Protect the distinction between trusted optional media and project data."""
from base64 import b64decode
from xml.etree import ElementTree as ET

import pytest

from specroad.cli.application import execute_request
from specroad.cli.results import FailureKind, OperationFailure
from specroad.documents._export_mark import PNG_BASE64
from specroad.documents import _plan_office
from specroad.documents.builtin_views import render_builtin_view
from specroad.documents.plan_rendering import render_plan
from specroad.documents.rendering import render_document
from specroad.documents.type_fallback import render_type_fallback
from specroad.model.errors import ModelError
from support.plan_views import PLAN, carrier
from support.read_only import inventory, no_write_attempts
from support.records import ref
from test_document_rendering_right import supplied_asset
from test_export_branding import Resources
from test_plan_html_export import project, render


def test_opt_out_keeps_identical_project_owned_raster():
    model = supplied_asset(raw=b64decode(PNG_BASE64, validate=True))
    with no_write_attempts():
        content = render_document(model, ref('DOC'), output_format='html', branding=False)
    resources = Resources(content.decode('utf-8'))
    assert resources.icons == []
    assert resources.images == ['data:image/png;base64,' + PNG_BASE64]


def test_python_switch_rejects_non_booleans_before_reading_any_source():
    class Trap:
        def __bool__(self):
            raise AssertionError('Do not evaluate caller code')

    with no_write_attempts():
        for call, args, kwargs in (
            (render_document, (None, ref('DOC')), {}),
            (render_builtin_view, (None, 'specification'), {}),
            (render_plan, (None, PLAN, 'html'), {}),
            (render_type_fallback, (None,), {'source_kind': 'legacy'}),
        ):
            for invalid in (None, 0, 'false', Trap()):
                with pytest.raises(ModelError) as rejected:
                    call(*args, **kwargs, branding=invalid)
                assert rejected.value.reason == 'render_branding_boolean_required'
                assert rejected.value.pointer == '/branding'


def test_malformed_request_flags_never_publish(tmp_path):
    root = project(tmp_path/'p', carrier(rows=[]))
    options = {'--project': str(root), '--plan': PLAN, '--output': 'private.html'}
    before = inventory(root)
    with no_write_attempts():
        for invalid in (False, 1, 'true', 'false'):
            result = execute_request({'command_id': 'render',
                'options': {**options, '--no-branding': invalid}}).result
            assert result.exit_code == 2, result.as_dict()
    assert inventory(root) == before


@pytest.mark.parametrize('suffix,flags', [('pdf', ()), ('docx', ('--no-branding',))])
def test_writer_failure_cannot_publish_or_overwrite(tmp_path, monkeypatch, suffix, flags):
    root = project(tmp_path/'p', carrier(rows=[]))
    target = tmp_path/'out'
    target.mkdir()
    taken = target/('prior.' + suffix)
    taken.write_bytes(b'other owner')
    before = inventory(root), inventory(target)
    observed = []

    def interrupted(data, output_format, project_root, *, branding):
        source = ET.fromstring(_plan_office._flat_document(data, branding=branding))
        observed.append((output_format, len(source.findall('.//{*}binary-data'))))
        raise OperationFailure(FailureKind.ENVIRONMENT, 'Converter interrupted')

    monkeypatch.setattr(_plan_office, 'office_bytes', interrupted)
    args = ('--plan', PLAN, *flags, '--output-root', str(target), '--output')
    assert render(root, *args, taken.name).exit_code == 6
    assert not observed
    assert render(root, *args, 'new.' + suffix).exit_code == 5
    assert observed == [(suffix, 0 if flags else 1)]
    assert (inventory(root), inventory(target)) == before
