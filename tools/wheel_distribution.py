"""Build the installable distribution using the same closed payload as the portable Core."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_core import build_core

ROOT = Path(__file__).resolve().parents[1]
PATCHHARBOR_INPUTS = Path('tools/distribution_assets/patchharbor206')
ASSETS = ROOT / PATCHHARBOR_INPUTS
MANIFEST_SHA256 = '9f5499c3a2148a289b8d23d9b48c63892b57bad6978c6711f0a1bb8c08689a53'


def assets_for_wheel():
    manifest = (ASSETS / 'runtime-manifest.json').read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST_SHA256:
        raise ValueError('PatchHarbor release manifest digest mismatch')
    binding = json.loads(manifest)['runtime']
    name = binding['filename']
    pyz = (ASSETS / name).read_bytes()
    if len(pyz) != binding['size'] or sha256(pyz).hexdigest() != binding['sha256']:
        raise ValueError('PatchHarbor release artifact digest mismatch')
    with ZipFile(BytesIO(pyz)) as archive:
        license_bytes = archive.read('patchharbor/_runtime/LICENSE')
    if (ASSETS / 'LICENSE').read_bytes() != license_bytes:
        raise ValueError('PatchHarbor license mismatch')
    return {name: pyz, 'patchharbor-LICENSE': license_bytes, 'runtime-manifest.json': manifest}


def write_portable(module, target):
    """Use a fixed timestamp, path order and mode for the wheel's companion PYZ."""
    with ZipFile(target, 'x') as archive:
        for path in sorted(module.rglob('*')):
            if path.is_file():
                info = ZipInfo(path.relative_to(module).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED)


def prepare_wheel_payload(target):
    """Write the Core build record, portable artifacts and their inventory."""
    with TemporaryDirectory() as temporary:
        module, _ = build_core(ROOT / 'src', Path(temporary) / 'portable')
        assets = assets_for_wheel()
        portable = Path(temporary) / 'specroad.pyz'
        write_portable(module, portable)
        assets['specroad.pyz'] = portable.read_bytes()
        (target / '_build.py').write_bytes((module / 'specroad' / '_build.py').read_bytes())
    output = target / '_installed'
    output.mkdir(exist_ok=True)
    for name, raw in assets.items():
        (output / name).write_bytes(raw)
    hashes = {name: sha256(raw).hexdigest() for name, raw in sorted(assets.items())}
    (output / 'SHA256SUMS').write_text(''.join(f'{digest}  {name}\n' for name, digest in hashes.items()),
                                       encoding='ascii')
