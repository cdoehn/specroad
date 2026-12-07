"""Passive independent candidate checks, with an external full-byte identity."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tempfile
from zipfile import ZipFile, ZIP_STORED, BadZipFile

from build_core import ARCHIVE_MAIN
from core_build_metadata import build_record_source
from language_packaging.archive import encoded
from language_packaging.inventory import NUMPY
from language_packaging.gnu_sources import companion_descriptor
from language_packaging.verify import verify_package
from specroad.transport import _contract
from .build import RUNTIME_MANIFEST_SHA256, inventory, literal

LIMIT = 512 * 1024**2


def read_candidate(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Linked candidate input')
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > LIMIT:
        raise ValueError('Invalid candidate input')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno()); raw = stream.read(LIMIT + 1)
        after = os.fstat(stream.fileno())
    signature = lambda s: (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    if not (signature(before) == signature(opened) == signature(after) == signature(path.lstat())
            and len(raw) == before.st_size):
        raise ValueError('Candidate changed while reading')
    return raw


def members(raw):
    if len(raw) > LIMIT:
        raise ValueError('Candidate archive exceeds limit')
    with ZipFile(BytesIO(raw)) as archive:
        infos = archive.infolist(); names = [i.filename for i in infos]
        if (names != sorted(set(names)) or len(names) > 10000 or archive.comment
                or sum(i.file_size for i in infos) > LIMIT):
            raise ValueError('Invalid candidate inventory')
        payload = {}
        for info in infos:
            name = PurePosixPath(info.filename)
            if (name.is_absolute() or str(name) != info.filename or '\\' in info.filename
                    or '..' in name.parts or any(part.startswith('.') for part in name.parts)
                    or info.is_dir() or info.external_attr >> 16 != 0o100644
                    or info.date_time != (1980,1,1,0,0,0) or info.compress_type != ZIP_STORED
                    or info.flag_bits & ~0x800 or info.extra or info.comment):
                raise ValueError('Unsafe candidate member')
            payload[info.filename] = archive.read(info)
    return payload


def verify_candidate(path, *, expected_sha256):
    if not _contract.valid_digest(expected_sha256):
        raise ValueError('Independent full candidate hash required')
    raw = read_candidate(path)
    if sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('Candidate hash mismatch')
    try:
        payload = members(raw)
        del raw
        return _verify(payload)
    except (KeyError, TypeError, SyntaxError, UnicodeError, BadZipFile) as error:
        raise ValueError('Invalid candidate structure') from error


def _verify(payload):
    manifest_raw = payload.pop('candidate.json'); manifest = json.loads(manifest_raw)
    fields = {'format_version','kind','program_version','core_build','distributions','python_support',
        'language_packages','language_registry','label_packages','patchharbor','resource_acceptance',
        'human_acceptance','release_approved','files'}
    if manifest.get('format_version') == 2:
        fields.add('source_companion')
        if manifest.get('source_companion') != companion_descriptor():
            raise ValueError('Candidate GNU source archive identity differs')
    if (set(manifest) != fields or encoded(manifest) != manifest_raw
            or type(manifest['format_version']) is not int or manifest['format_version'] not in (1, 2)
            or manifest['kind'] != 'specroad-release-candidate' or manifest['program_version'] != '0.2.0'
            or manifest['distributions'] != ['module','zipapp'] or manifest['release_approved'] is not False
            or manifest['human_acceptance'] != 'pending' or manifest['resource_acceptance'] != 'pending'
            or manifest['python_support'] != dict(implementation='cpython',declared_minors=list(NUMPY),
                tested_minors=[],fully_verified_minors=[],evidence_refs=[])
            or manifest['files'] != inventory(payload)):
        raise ValueError('Invalid candidate manifest')
    core = {name[len('core/module/'):]: raw for name,raw in payload.items() if name.startswith('core/module/')}
    from specroad.transport._core_artifact import _RESOURCES
    allowed = {'specroad/' + name for name in _RESOURCES}
    if manifest['format_version'] == 1 and 'specroad/LICENSE' not in core:
        # Legacy, independently hash-bound candidates predate the license resources.
        allowed -= {'specroad/LICENSE', 'specroad/NOTICE.txt', 'specroad/IANA-CC0.txt'}
    elif (core.get('specroad/LICENSE') != (Path(__file__).resolve().parents[2] / 'LICENSE').read_bytes()
          or core.get('specroad/IANA-CC0.txt') !=
          (Path(__file__).resolve().parents[2] / 'src/specroad/IANA-CC0.txt').read_bytes()
          or core.get('specroad/NOTICE.txt') !=
          (Path(__file__).resolve().parents[2] / 'src/specroad/NOTICE.txt').read_bytes()):
        raise ValueError('Candidate license bytes differ')
    if (any(not (name in allowed or name == '__main__.py' or
            name.startswith('specroad/') and name.endswith('.py')) for name in core)
            or core.get('__main__.py') != ARCHIVE_MAIN.encode()
            or literal(core['specroad/_metadata.py'],'__version__') != '0.2.0'
            or not {'specroad/__init__.py','specroad/__main__.py'} <= core.keys()
            or not allowed <= core.keys()
            or core != members(payload['core/specroad.pyz'])
            or core['specroad/_build.py'] != build_record_source({Path(k):v for k,v in core.items()},ARCHIVE_MAIN)
            or literal(core['specroad/_build.py'],'BUILD_METADATA') != manifest['core_build']):
        raise ValueError('Candidate Core inventory differs')
    if manifest['format_version'] == 1 and 'specroad/LICENSE' in core:
        raise ValueError('Licensed Core requires a version 2 candidate')
    registry = json.loads(core['specroad/language_data/snapshot.json'])
    labels = json.loads(core['specroad/language_data/packages.json'])
    if (manifest['language_registry'] != registry or manifest['label_packages'] != labels
            or sha256(core['specroad/language_data/registry.txt']).hexdigest() != registry['sha256']):
        raise ValueError('Candidate language resources differ')
    for row in labels['packages']:
        if sha256(core['specroad/language_data/'+row['filename']]).hexdigest() != row['sha256']:
            raise ValueError('Candidate label resource differs')
    runtime = 'runtime/'+_contract.ARTIFACT_FILENAME
    if (sha256(payload[runtime]).hexdigest() != _contract.ARTIFACT_SHA256
            or sha256(payload['runtime/runtime-manifest.json']).hexdigest() != RUNTIME_MANIFEST_SHA256
            or manifest['patchharbor'] != json.loads(payload['runtime/runtime-manifest.json'])):
        raise ValueError('Candidate PatchHarbor binding differs')
    with ZipFile(BytesIO(payload[runtime])) as archive:
        if payload['runtime/LICENSE'] != archive.read('patchharbor/_runtime/LICENSE'):
            raise ValueError('Candidate runtime license differs')
    expected = {'core/module/'+name for name in core} | {
        'core/specroad.pyz',runtime,'runtime/runtime-manifest.json','runtime/LICENSE'}
    matrix = {minor:dict(path='language/'+abi['abi']+'.zip',abi=abi['abi'],
        glibc_min=abi['glibc_min'],platform='linux-x86_64') for minor,abi in NUMPY.items()}
    expected.update(row['path'] for row in matrix.values())
    if manifest['language_packages'] != matrix or set(payload) != expected:
        raise ValueError('Unexpected candidate member or ABI matrix')
    with tempfile.TemporaryDirectory(prefix='candidate-passive-check-') as temp:
        for minor, abi in NUMPY.items():
            name = matrix[minor]['path']
            path = Path(temp)/'addon.zip'; path.write_bytes(payload[name])
            checked, files, _ = verify_package(path, expected_core_sha256=manifest['core_build']['build_sha256'])
            if (checked['python_minor'] != minor or
                    {n[len('adapter/'):]:v for n,v in files.items() if n.startswith('adapter/')} != core):
                raise ValueError('Candidate add-on differs')
            path.unlink()
    return manifest
