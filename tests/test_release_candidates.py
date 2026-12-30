"""20.m: original deliverables, isolated offline starts and a small native W route."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import pytest
from specroad import __version__
from release_packaging.build import build_candidate
from language_packaging.inventory import NUMPY, MODEL_SHA256
from language_packaging.verify import probe_package
from support.transport_outbound import ROOT, child
from support.plan_transport import returned
from support.release_wheels import WHEELS, materialize_wheels


@pytest.fixture(scope='module')
def candidate(tmp_path_factory):
    root = tmp_path_factory.mktemp('release-candidate')
    wheelhouse = materialize_wheels(WHEELS, root / 'wheelhouse')
    package = build_candidate(ROOT/'src', wheelhouse,
        ROOT/'tools/distribution_assets/patchharbor206', root/'candidate.zip')
    # Only the two Core routes and the original runtime are needed on disk.
    # Add-on bytes remain in their separate archives until explicitly probed.
    with ZipFile(package) as archive:
        manifest = json.loads(archive.read('candidate.json'))
        for name in archive.namelist():
            if name.startswith(('core/', 'runtime/')):
                path = root/name; path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read(name))
    return root, package, manifest


def test_actual_candidate_resources_and_separate_abi_packages_start_offline(candidate, tmp_path):
    root, package, manifest = candidate
    assert manifest['program_version'] == __version__
    assert manifest['patchharbor']['format_version'] == 2
    assert manifest['patchharbor']['version'] == '2.0.6'
    assert manifest['patchharbor']['source_commit'] == 'f094950c8896ee41140a776c1dec53edb10fc8c3'
    assert manifest['patchharbor']['runtime']['size'] == 1305721
    assert manifest['patchharbor']['runtime']['filename'] == 'patchharbor-2.0.6.pyz'
    assert manifest['patchharbor']['runtime']['sha256'] == 'e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6'
    assert manifest['release_approved'] is False
    assert manifest['human_acceptance'] == manifest['resource_acceptance'] == 'pending'
    assert manifest['python_support']['tested_minors'] == []
    assert manifest['python_support']['fully_verified_minors'] == []
    from prepare_github_release import export_candidate
    from release_packaging.github_assets import language_name
    version = manifest['program_version']
    assert export_candidate(package, tmp_path, version) == manifest['core_build']['build_sha256']
    with ZipFile(package) as archive:
        assert set(archive.namelist()) == set(manifest['files']) | {'candidate.json'}
        for name, row in manifest['files'].items():
            raw = archive.read(name)
            assert row == dict(size=len(raw), sha256=sha256(raw).hexdigest())
        assert set(manifest['language_packages']) == set(NUMPY)
        for minor, row in manifest['language_packages'].items():
            released = tmp_path / language_name(version, row['abi'])
            assert sha256(released.read_bytes()).hexdigest() == manifest['files'][row['path']]['sha256']
            with ZipFile(released) as addon:
                data = json.loads(addon.read('manifest.json'))
                assert data['python_minor'] == minor and data['abi'] == NUMPY[minor]['abi']
                assert data['core_build'] == manifest['core_build']
                assert data['model']['sha256'] == MODEL_SHA256
                assert data['runtime_verification'] == 'not_run' and not data['release_approved']
                assert all(d['licenses'] and all(addon.read(p) for p in d['licenses'])
                           for d in data['dependencies'])
        current = '.'.join(map(str, sys.version_info[:2]))
        path = tmp_path/'language.zip'
        path.write_bytes(archive.read(manifest['language_packages'][current]['path']))
    probe = probe_package(path, sys.executable, expected_core_sha256=manifest['core_build']['build_sha256'])
    assert probe['observation']['python_minor'] == current and not probe['release_approved']
    registry = manifest['language_registry']
    assert sha256((root/'core/module/specroad/language_data/registry.txt').read_bytes()).hexdigest() == registry['sha256']
    assert {r['package_id'] for r in manifest['label_packages']['packages']} == {
        'de','en','hi','id','pt','es','ru','ja','zh-Hans'}
    for route in ('module','specroad.pyz'):
        answer = child(tmp_path, '''
import json, sys
def deny(event, args):
    if event.startswith('socket.') or event in {'subprocess.Popen', 'os.system'}:
        raise AssertionError('unexpected offline bootstrap effect')
    if event == 'import' and args[0].split('.')[0] in {'numpy','py3langid','patchharbor'}:
        raise AssertionError('optional dependency loaded by Core bootstrap')
sys.addaudithook(deny)
from specroad.runtime.identity import version_info
from specroad.cli.application import dispatch_result
v = dispatch_result(['version','--format','json']).as_dict()
c = dispatch_result(['capabilities','--format','json']).as_dict()
s = dispatch_result(['schema','list','--format','json']).as_dict()
f = dispatch_result(['command','describe','plan.update','--format','json']).as_dict()
print(json.dumps(dict(version=v, capabilities=c, schema=s, force=f)))
''', source=root/'core'/route)
        version = answer['version']['result']
        assert version['program_version'] == __version__
        assert version['distribution_kind'] == ('module' if route=='module' else 'zipapp')
        assert version['build_sha256'] == manifest['core_build']['build_sha256']
        assert not version['release_approved'] and version['python_support']['tested_minors'] == []
        assert version['supported_schema_versions'] == ['0.2.0','0.3.0']
        assert version['supported_output_format_versions']['json'] == ['2.1.0']
        assert answer['capabilities']['status'] == answer['schema']['status'] == 'success'
        ids = {row['schema_id'] for row in answer['schema']['result']['schemas']}
        assert {'urn:specroad:schema:0.3.0:artifact-plan:implementation_plan',
                'urn:specroad:schema:0.3.0:artifact-plan:plan_entry'} <= ids
        assert '--force' in {row['flag'] for row in answer['force']['result']['options']}


@pytest.mark.parametrize('route',[0,1], ids=['module','pyz'])
def test_delivered_artifacts_produce_original_result_and_validate_mixed_return(candidate,tmp_path,monkeypatch,route):
    root, _, manifest = candidate
    # Select actual delivered bytes, without substituting a transport or result.
    import support.transport_outbound as outbound
    import support.transport_runtime as runtime
    monkeypatch.setattr(outbound, 'FIXTURE', root/'runtime')
    monkeypatch.setattr(runtime, 'RUNTIME_FIXTURE', root/'runtime')
    distribution = root/'core/module', root/'core/specroad.pyz'
    handoff, package, proposal, target = returned(tmp_path, distribution, route=route)
    from support.plan_bundles import snapshot
    before = snapshot(handoff['origin'])
    assert target.plan_sources != before.plan_sources
    assert len(proposal.data['change_plan']['operations']) > 1
    with ZipFile(handoff['source']) as archive:
        reference = archive.read('reference/result.zip')
        assert archive.read('runtime/specroad.pyz') == distribution[1].read_bytes()
        outbound_manifest = json.loads(archive.read('handoff.json'))
        assert sha256(reference).hexdigest() == outbound_manifest['reference']['sha256']
    original = tmp_path/'remote/sandbox/reference/result.zip'
    assert original.read_bytes() == reference
    value = child(tmp_path/'remote', '''
import json
from pathlib import Path
from specroad.transport import PatchHarborRuntime
runtime=PatchHarborRuntime(Path('''+repr(str(root/'runtime/patchharbor-2.0.6.pyz'))+'''),
    trusted_artifact_sha256='''+repr(manifest['patchharbor']['runtime']['sha256'])+''',
    workspace=Path('''+repr(str(tmp_path/'remote/validation-runtime'))+'''))
api=runtime.load_api(required=('inspect_task','validate_task'))
patch=Path('''+repr(str(package))+''');reference=Path('''+repr(str(original))+''')
checked=api.validate_task(patch,reference_bundle=reference)
assert checked.binding_matches is True
assert checked.reference_sha256 == __import__('hashlib').sha256(reference.read_bytes()).hexdigest()
inspected=api.inspect_task(patch)
caps=api.integration_capabilities()
print(json.dumps(dict(hash=inspected.package_sha256, snapshot=caps.snapshot_contract_version,
    safe=caps.safe_reference_contract_version, guarded=caps.guarded_execute_contract_version)))
''', source=distribution[route])
    assert value == dict(hash=sha256(package.read_bytes()).hexdigest(),snapshot=2,safe=1,guarded=2)
    assert snapshot(handoff['origin']).source_files == before.source_files


def test_missing_abi_prevents_any_candidate_publication(tmp_path):
    with pytest.raises(ValueError,match='Missing offline wheel'):
        build_candidate(ROOT/'src',tmp_path,ROOT/'tools/distribution_assets/patchharbor206',tmp_path/'candidate.zip')
    assert not (tmp_path/'candidate.zip').exists()
