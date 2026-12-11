"""Prepare the complete GitHub downloads from a tagged checkout, without uploading."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src')]

from language_packaging import gnu_sources
from language_packaging.inventory import LANGID, NUMPY
from language_packaging.wheelhouse import materialize_wheels
from release_packaging.archive import archive_bytes
from release_packaging.build import build_candidate
from release_packaging.ubuntu import build_packages
from release_packaging.chatbot import build_chatbot, smoke_chatbot
from release_packaging.github_assets import (ARTIFACT_FILENAME, candidate_name, language_name,
    release_inventory, release_version, wheel_name, wheelhouse_name)
from specroad.transport._core_artifact import core_identity
from verify_install_matrix import wheel_info
from wheel_distribution import ASSETS, assets_for_wheel


def export_candidate(candidate, output, version):
    """Offer the five exact members already checked by the native candidate builder."""
    with ZipFile(candidate) as archive:
        manifest = json.loads(archive.read('candidate.json'))
        for row in manifest['language_packages'].values():
            name = row['path']
            raw = archive.read(name)
            if manifest['files'][name] != {'size': len(raw), 'sha256': sha256(raw).hexdigest()}:
                raise ValueError('Candidate language package differs')
            (output / language_name(version, row['abi'])).write_bytes(raw)
    return manifest['core_build']['build_sha256']


def export_wheel(wheel, output, version, core_hash):
    """Bind the installable wheel and its two standalone PYZs to the checked Core and transport."""
    if wheel.name != wheel_name(version) or wheel_info(wheel)['version'] != version:
        raise ValueError('SpecRoad wheel version or filename differs from the tag')
    with ZipFile(wheel) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names):
            raise ValueError('Duplicate SpecRoad wheel member')
        prefix = 'specroad/_installed/'
        runtime = assets_for_wheel()
        for name, raw in runtime.items():
            if archive.read(prefix + name) != raw:
                raise ValueError(f'Unexpected wheel transport asset: {name}')
        portable = archive.read(prefix + 'specroad.pyz')
        if core_identity(portable)['build_sha256'] != core_hash:
            raise ValueError('SpecRoad wheel and candidate Core differ')
        with ZipFile(BytesIO(portable)) as pyz:
            modules = {n for n in names if n.startswith('specroad/') and not n.startswith(prefix)}
            if modules != set(pyz.namelist()) - {'__main__.py'} or any(
                    archive.read(name) != pyz.read(name) for name in modules):
                raise ValueError('Installed wheel modules differ from the portable Core')
        installer = (ROOT / 'tools/install_specroad.py').read_bytes()
        if archive.read(f'specroad-{version}.data/data/share/specroad/install_specroad.py') != installer:
            raise ValueError('Wheel installer differs from the checked-out installer')
    (output / 'specroad.pyz').write_bytes(portable)
    (output / ARTIFACT_FILENAME).write_bytes(runtime[ARTIFACT_FILENAME])
    (output / 'install_specroad.py').write_bytes(installer)
    shutil.copyfile(wheel, output / wheel.name)


def write_wheelhouse(assets, wheels, version):
    core = wheel_name(version)
    media = {'wheels/' + core: (assets / core).read_bytes(),
             'install_specroad.py': (assets / 'install_specroad.py').read_bytes()}
    for row in [LANGID, *NUMPY.values()]:
        name = row['filename']
        media['wheels/' + name] = (wheels / name).read_bytes()
    (assets / wheelhouse_name(version)).write_bytes(archive_bytes(media))


def prepare(tag, wheel, gnu_archive, output):
    version = release_version(tag)
    output = Path(output).absolute()
    wheel = Path(wheel)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    gnu_sources.verify_companion(gnu_archive)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix='.release-build-') as name:
        work = Path(name)
        assets = work / 'assets'
        assets.mkdir()
        wheels = materialize_wheels(ROOT / 'tests/data/language_wheels', work / 'wheels')
        candidate = assets / candidate_name(version)
        build_candidate(ROOT / 'src', wheels, ASSETS, candidate, expected_version=version)
        core_hash = export_candidate(candidate, assets, version)
        export_wheel(wheel, assets, version, core_hash)
        build_packages(assets, version, tag, core_hash, wheel, language_name)
        build_chatbot(assets, version)
        write_wheelhouse(assets, wheels, version)
        shutil.copyfile(gnu_archive, assets / gnu_sources.ARCHIVE_NAME)
        release_inventory(assets, version, seal=True)
        smoke_chatbot(assets, version)
        assets.rename(output)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--wheel', type=Path, required=True)
    parser.add_argument('--gnu-archive', type=Path, required=True)
    parser.add_argument('--output-directory', type=Path, required=True)
    args = parser.parse_args()
    print(prepare(args.tag, args.wheel, args.gnu_archive, args.output_directory))
