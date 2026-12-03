"""Build the installable distribution using the same closed payload as the portable Core."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from setuptools.command.build_py import build_py

from build_core import build_core

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'tools' / 'distribution_assets' / 'patchharbor201'
MANIFEST_SHA256 = '512c08c89260889bdeda11f5bd2d2169628864e7d055da9e820d545c6bbb5c0d'


def assets_for_wheel():
    manifest = (ASSETS / 'runtime-manifest.json').read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST_SHA256:
        raise ValueError('PatchHarbor release manifest digest mismatch')
    binding = json.loads(manifest)['runtime']
    name = binding['filename']
    pyz = (ASSETS / name).read_bytes()
    if len(pyz) != binding['size'] or sha256(pyz).hexdigest() != binding['sha256']:
        raise ValueError('PatchHarbor release artifact digest mismatch')
    from io import BytesIO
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


class WheelModules(build_py):
    def run(self):
        super().run()
        target = Path(self.build_lib) / 'specroad'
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
