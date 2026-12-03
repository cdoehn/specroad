"""One offline candidate containing actual Core, runtime and all five add-ons.

Build identity retains the existing payload-hash algorithm. Neither this recipe
nor the candidate manifest is runtime, corpus, resource or release evidence.
"""
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from build_core import build_core
from language_packaging.build import package_contents
from language_packaging.archive import encoded
from language_packaging.inventory import NUMPY
from language_packaging.wheels import regular_bytes
from specroad.transport import _contract
from .archive import archive_bytes, publish


def literal(raw, name):
    values = [ast.literal_eval(node.value) for node in ast.parse(raw).body
              if isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name]
    if len(values) != 1:
        raise ValueError('Missing candidate metadata: ' + name)
    return values[0]


def inventory(payload):
    return {name: dict(size=len(raw), sha256=sha256(raw).hexdigest())
            for name, raw in sorted(payload.items())}


def runtime_contents(directory):
    directory = Path(directory)
    raw = regular_bytes(directory / _contract.ARTIFACT_FILENAME)
    if len(raw) != _contract.ARTIFACT_SIZE or sha256(raw).hexdigest() != _contract.ARTIFACT_SHA256:
        raise ValueError('Unexpected PatchHarbor runtime')
    manifest_raw = regular_bytes(directory / 'runtime-manifest.json')
    if sha256(manifest_raw).hexdigest() != '05bd2ce38ecde037d64516bbe22eda44395ed4a05a6c1745df0a05d87ad70811':
        raise ValueError('Unexpected PatchHarbor provenance')
    license_raw = regular_bytes(directory / 'LICENSE')
    with ZipFile(BytesIO(raw)) as archive:
        if license_raw != archive.read('patchharbor/_runtime/LICENSE'):
            raise ValueError('PatchHarbor license differs')
    return {'runtime/' + _contract.ARTIFACT_FILENAME: raw,
            'runtime/runtime-manifest.json': manifest_raw,
            'runtime/LICENSE': license_raw}


def candidate_contents(source_root, wheelhouse, runtime_directory):
    with tempfile.TemporaryDirectory(prefix='specroad-release-core-') as temp:
        module, _ = build_core(source_root, Path(temp) / 'core')
        core = {p.relative_to(module).as_posix(): regular_bytes(p)
                for p in module.rglob('*') if p.is_file()}
    version = literal(core['specroad/_metadata.py'], '__version__')
    if version != '0.2.0':
        raise ValueError('A 0.2.0 candidate source is required')
    record = literal(core['specroad/_build.py'], 'BUILD_METADATA')
    payload = {'core/module/' + name: raw for name, raw in core.items()}
    payload['core/specroad.pyz'] = archive_bytes(core)
    payload.update(runtime_contents(runtime_directory))
    addons = {}
    for minor, abi in NUMPY.items():
        content = package_contents(source_root, wheelhouse, minor)
        manifest = json.loads(content['manifest.json'])
        if manifest['core_build'] != record or {
                name[len('adapter/'):]: raw for name, raw in content.items()
                if name.startswith('adapter/')} != core:
            raise ValueError('Candidate source changed during packaging')
        target = 'language/' + abi['abi'] + '.zip'
        payload[target] = archive_bytes(content, compression=ZIP_DEFLATED)
        addons[minor] = dict(path=target, abi=abi['abi'], glibc_min=abi['glibc_min'],
                            platform='linux-x86_64')
    registry = json.loads(core['specroad/language_data/snapshot.json'])
    labels = json.loads(core['specroad/language_data/packages.json'])
    if sha256(core['specroad/language_data/registry.txt']).hexdigest() != registry['sha256']:
        raise ValueError('Frozen language registry differs')
    for row in labels['packages']:
        if sha256(core['specroad/language_data/' + row['filename']]).hexdigest() != row['sha256']:
            raise ValueError('Frozen label package differs')
    manifest = dict(format_version=1, kind='specroad-release-candidate', program_version=version,
        core_build=record, distributions=['module', 'zipapp'],
        python_support=dict(implementation='cpython', declared_minors=list(NUMPY), tested_minors=[],
                            fully_verified_minors=[], evidence_refs=[]),
        language_packages=addons, language_registry=registry, label_packages=labels,
        patchharbor=json.loads(payload['runtime/runtime-manifest.json']),
        resource_acceptance='pending', human_acceptance='pending', release_approved=False,
        files=inventory(payload))
    payload['candidate.json'] = encoded(manifest)
    return payload


def build_candidate(source_root, wheelhouse, runtime_directory, output):
    # Refuse pre-existing destinations before expensive preparation.
    if Path(output).exists() or Path(output).is_symlink():
        raise FileExistsError(output)
    payload = candidate_contents(source_root, wheelhouse, runtime_directory)
    from .verify import _verify
    _verify(dict(payload))
    return publish(archive_bytes(payload), output)
