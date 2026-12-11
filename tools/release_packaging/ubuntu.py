"""Build complete, deterministic Ubuntu packages from the already verified release media."""
from dataclasses import dataclass
import gzip
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from language_packaging.gnu_sources import ARCHIVE_NAME
from language_packaging.verify import install_verified, verify_package
from specroad.transport._contract import ARTIFACT_FILENAME
from .completion import bash_completion

ROOT = Path(__file__).resolve().parents[2]
REVISION = 2
PACKAGE_TAG = re.compile(r'v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-deb\.([1-9][0-9]*))?')
EPOCH = 946684800


@dataclass(frozen=True)
class Ubuntu:
    codename: str
    series: str
    minor: str
    glibc: str

    @property
    def abi(self):
        return 'cp' + self.minor.replace('.', '')

    def dependencies(self):
        major, minor = self.minor.split('.')
        return (f'python3 (>= {self.minor}), python3 (<< {major}.{int(minor) + 1}), '
                f'libc6 (>= {self.glibc}), libgcc-s1, libstdc++6, zlib1g, git')


TARGETS = (Ubuntu('jammy', '22.04', '3.10', '2.35'), Ubuntu('noble', '24.04', '3.12', '2.39'),
           Ubuntu('resolute', '26.04', '3.14', '2.42'))


def tag_parts(tag):
    match = PACKAGE_TAG.fullmatch(tag)
    if not match or match[4] == '1':
        raise ValueError(f'Tag is not a supported release tag: {tag!r}')
    return '.'.join(match.groups()[:3]), int(match[4] or 1)


def package_version(version, target, revision=REVISION):
    return f'{version}-{revision}ubuntu{target.series}.1'


def deb_name(version, target, revision=REVISION):
    return f'specroad_{package_version(version, target, revision)}_amd64.deb'


def write(root, relative, data, mode=0o644):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.chmod(mode)


def manual(readme):
    return subprocess.run(['pandoc', '--from=gfm', '--to=man', '--standalone',
                           '--metadata=title:SPECROAD',
                           '--metadata=section:1', '--metadata=date:', str(readme)],
                          check=True, stdout=subprocess.PIPE, env={**os.environ, 'SOURCE_DATE_EPOCH': str(EPOCH)}).stdout


def control(version, target, size_kib, revision=REVISION):
    return (f'Package: specroad\nVersion: {package_version(version, target, revision)}\n'
            'Section: devel\nPriority: optional\nArchitecture: amd64\n'
            'Maintainer: SpecRoad maintainers <cdoehn@users.noreply.github.com>\n'
            'Homepage: https://github.com/cdoehn/specroad\n'
            f'Installed-Size: {size_kib}\nDepends: {target.dependencies()}\n'
            'Suggests: bash-completion, man-db\n'
            'Description: Offline specification, verification and repository exchange CLI\n'
            ' Includes the native language analyzer and the pinned PatchHarbor runtime.\n').encode()


def pack(root, output, version, target, revision=REVISION):
    size = sum((p.stat().st_size + 1023) // 1024 for p in root.rglob('*') if p.is_file())
    write(root, 'DEBIAN/control', control(version, target, size, revision))
    for path in [root, *root.rglob('*')]:
        path.chmod(0o755 if path.is_dir() or path.stat().st_mode & 0o111 else 0o644)
        os.utime(path, (EPOCH, EPOCH))
    subprocess.run(['dpkg-deb', '--root-owner-group', '-Zxz', '-z2',
                    '--build', root, output], check=True,
                   env={**os.environ, 'SOURCE_DATE_EPOCH': str(EPOCH), 'LC_ALL': 'C', 'DPKG_DEB_THREADS_MAX': '1'})


def build_packages(assets, version, tag, core_hash, wheel, language_name):
    if tag_parts(tag) != (version, REVISION):
        raise ValueError('Debian packaging revision and release tag differ')
    manpage = gzip.compress(manual(ROOT / 'README.md'), mtime=0)
    completion = bash_completion()
    for target in TARGETS:
        path = assets / language_name(version, target.abi)
        manifest, files, _ = verify_package(path, expected_core_sha256=core_hash)
        if manifest['python_minor'] != target.minor:
            raise ValueError('Debian package and language runtime ABI differ')
        with TemporaryDirectory(dir=assets.parent) as temp:
            root = Path(temp)
            site = root / 'usr/lib/specroad'
            site.parent.mkdir(parents=True)
            install_verified(site, manifest, files)
            # The wheel and both standalone PYZ files were compared by export_wheel.
            prefix = 'specroad/_installed/'
            with ZipFile(wheel) as archive:
                for name in ('specroad.pyz', ARTIFACT_FILENAME, 'runtime-manifest.json',
                             'patchharbor-LICENSE', 'SHA256SUMS'):
                    write(site, prefix + name, archive.read(prefix + name))
            launcher = ("#!/usr/bin/python3 -ISB\nimport sys\nsys.path.insert(0, '/usr/lib/specroad')\n"
                        "from specroad.cli import main\nraise SystemExit(main())\n")
            write(root, 'usr/bin/specroad', launcher.encode(), 0o755)
            doc = Path('usr/share/doc/specroad')
            sources_url = f'https://github.com/cdoehn/specroad/releases/download/{tag}/{ARCHIVE_NAME}'
            copyright_text = ('SpecRoad and its bundled components\n\n' +
                              (ROOT / 'LICENSE').read_text() + '\n' +
                              (ROOT / 'THIRD_PARTY.md').read_text() +
                              f'\nExact corresponding sources: {sources_url}\n')
            write(root, doc / 'copyright', copyright_text.encode())
            write(root, doc / 'README.md.gz', gzip.compress((ROOT / 'README.md').read_bytes(), mtime=0))
            write(root, doc / 'licenses/PatchHarbor.txt', (site / prefix / 'patchharbor-LICENSE').read_bytes())
            for name, raw in files.items():
                if name.startswith('licenses/'):
                    write(root, doc / name, raw)
            write(root, 'usr/share/man/man1/specroad.1.gz', manpage)
            write(root, 'usr/share/bash-completion/completions/specroad', completion.encode())
            pack(root, assets / deb_name(version, target), version, target)
