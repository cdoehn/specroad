from hashlib import sha256
import json
from zipfile import ZipFile

import pytest

from support.transport_runtime import ARTIFACT_SHA256, RUNTIME_FIXTURE, adapter_source, native_patch, probe
from support.transport_snapshot import current_dirty_state


@pytest.mark.parametrize('foreign', ('2.0.0', '2.0.1', '2.0.2'))
def test_same_task_format_requires_exact_product_version(tmp_path, foreign):
    package = native_patch(tmp_path, version=foreign)
    provider = RUNTIME_FIXTURE / 'patchharbor-2.0.6.pyz'
    body = adapter_source(provider, ARTIFACT_SHA256, tmp_path/'runtime') + '''
api = runtime.load_api(required=('inspect_task',))
try:
    api.inspect_task(''' + repr(str(package)) + ''')
except api.PatchHarborError as error:
    print(json.dumps(error.reason.value))
else:
    raise AssertionError('foreign producer accepted')
'''
    assert probe(tmp_path, body) == 'task_bundle_error'


@pytest.mark.parametrize('foreign', ('2.0.0', '2.0.1', '2.0.2'))
def test_same_result_format_requires_exact_product_version(tmp_path, foreign):
    original = current_dirty_state(tmp_path/'producer')
    candidate = tmp_path / 'foreign.zip'
    with ZipFile(original) as src, ZipFile(candidate, 'w') as dst:
        for info in src.infolist():
            raw = src.read(info)
            if info.filename == 'manifest.json':
                manifest = json.loads(raw)
                assert manifest['marker'] == 'patch-harbor-state-bundle'
                assert manifest['format_version'] == 5 and manifest['patchharbor_version'] == '2.0.6'
                manifest['patchharbor_version'] = foreign
                raw = json.dumps(manifest).encode()
            dst.writestr(info, raw)
    provider = RUNTIME_FIXTURE / 'patchharbor-2.0.6.pyz'
    body = adapter_source(provider, ARTIFACT_SHA256, tmp_path/'runtime') + '''
from specroad.transport import TransportFailure
runtime.load_api()
try:
    runtime.read_snapshot(''' + repr(str(candidate)) + ''', expected_sha256=''' + repr(sha256(candidate.read_bytes()).hexdigest()) + ''')
except TransportFailure as error:
    print(json.dumps(error.as_dict()))
else:
    raise AssertionError('foreign producer accepted')
'''
    result = probe(tmp_path, body)
    assert result['patchharbor']['code'] == 'invalid_reference'
    assert result['full_reference_valid'] is False
