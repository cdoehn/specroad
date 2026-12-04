"""Reject wrong offline media before installing or classifying a single text."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from language_packaging import acceptance
from language_packaging.archive import encoded, publish_archive
from language_packaging.inventory import NUMPY
from language_packaging.runtime_matrix import load_runtime_matrix
from support.portable import ROOT
from test_language_packaging import offline_package as offline_package


@pytest.mark.parametrize('bad,reason', [
    ('missing-wheel', 'Missing offline wheel'),
    ('incompatible-numpy', 'Wheel hash mismatch'),
    ('wrong-model', 'Package content binding differs'),
    ('wrong-abi', 'different ABI'),
    ('wrong-core', 'Unexpected Core identity'),
], ids=['missing-wheel', 'incompatible-numpy', 'wrong-model', 'wrong-abi', 'wrong-core'])
def test_invalid_offline_media_stops_before_classification(tmp_path, monkeypatch, offline_package, bad, reason):
    with ZipFile(BytesIO(offline_package)) as archive:
        manifest = json.loads(archive.read('manifest.json'))
        core = manifest['core_build']['build_sha256']
        path = tmp_path / 'package.zip'
        if bad in ('wrong-core', 'wrong-abi'):
            path.write_bytes(offline_package)
        else:
            files = {name: archive.read(name) for name in manifest['files']}
            wheel = 'wheels/' + NUMPY['3.14']['filename']
            if bad == 'missing-wheel':
                del files[wheel]
            elif bad == 'incompatible-numpy':
                wheelhouse = Path(load_runtime_matrix()['wheelhouse'])
                files[wheel] = (wheelhouse / NUMPY['3.10']['filename']).read_bytes()
            else:
                files[manifest['model']['path']] = b'wrong model'
            manifest['files'] = {name: {'size': len(raw), 'sha256': sha256(raw).hexdigest()}
                                 for name, raw in files.items()}
            publish_archive({**files, 'manifest.json': encoded(manifest)}, path)
    output = tmp_path / 'observations'
    monkeypatch.setattr(acceptance, 'install_verified', lambda *args: pytest.fail('invalid media reached installation'))
    with pytest.raises(ValueError, match=reason):
        acceptance.evaluate_package(ROOT, output, path, '3.10' if bad == 'wrong-abi' else '3.14',
                                    {}, '0'*64 if bad == 'wrong-core' else core)
    assert not output.exists()


def test_corpus_observations_cannot_cross_engine_or_package_identity():
    interpreter = {'version': '3.14.0', 'sha256': '1'*64}
    manifest = {'model': {'sha256': '2'*64}, 'dependencies': [{'name': 'numpy', 'version': '2.3.5'}]}
    runtime = {'implementation': 'cpython', 'python_version': '3.14.0', 'executable_sha256': '1'*64,
               'machine': 'x86_64', 'system': 'linux'}
    engine = {'model_sha256': {'value': '2'*64}, 'library_versions': {'value': {'numpy': '2.3.5'}}}
    group = {'run_status': 'complete', 'worker_runtime': runtime, 'engine': engine}
    assert acceptance.matches_engine(group, manifest, interpreter)
    for field in ('model_sha256', 'library_versions'):
        assert not acceptance.matches_engine({**group, 'engine': {**engine, field: {'value': None}}}, manifest, interpreter)
    for field in runtime:
        assert not acceptance.matches_engine({**group, 'worker_runtime': {**runtime, field: None}}, manifest, interpreter)
    identity = {'reference_package_sha256': '3'*64, 'build_sha256': '4'*64, 'python_minor': '3.14',
                'python_version': '3.14.0', 'interpreter_sha256': '1'*64}
    resources = dict(policy_id='RESOURCE-FINAL-809', status='deferred', measurement_status='passed',
                     final_required=False, final_obligation='pending', measurement=dict(identity, status='passed', cpu_max_seconds=3))
    assert acceptance.resource_binding(resources, identity)['package_measurement'] == resources['measurement']
    for key in identity:
        actual = acceptance.resource_binding(resources, {**identity, key: 'other'})
        assert actual['package_measurement'] is None and actual['final_obligation'] == 'pending'
        assert actual['package_measurement_status'] == 'not_measured'
