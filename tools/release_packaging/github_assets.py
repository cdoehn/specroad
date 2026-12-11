"""The closed set of downloads for one tagged SpecRoad release."""
from hashlib import sha256
from pathlib import Path
import stat

from .ubuntu import REVISION, TARGETS, deb_name, tag_parts
from .chatbot import FILENAME as CHATBOT_ZIP, verify_chatbot
from language_packaging import gnu_sources
from language_packaging.inventory import NUMPY
from specroad._metadata import __version__
from specroad.transport._contract import ARTIFACT_FILENAME


def release_version(tag):
    if tag_parts(tag) != (__version__, REVISION):
        raise ValueError(f'Tag {tag!r} must match SpecRoad {__version__}')
    return __version__


def wheel_name(version):
    return f'specroad-{version}-py3-none-any.whl'


def candidate_name(version):
    return f'specroad-{version}-offline-linux-x86_64.zip'


def wheelhouse_name(version):
    return f'specroad-{version}-wheelhouse-linux-x86_64.zip'


def language_name(version, abi):
    return f'specroad-language-{version}-{abi}-linux-x86_64.zip'


def download_names(version):
    return {wheel_name(version), candidate_name(version), wheelhouse_name(version),
            'specroad.pyz', ARTIFACT_FILENAME, CHATBOT_ZIP, 'install_specroad.py', gnu_sources.ARCHIVE_NAME,
            *(deb_name(version, target) for target in TARGETS),
            *(language_name(version, row['abi']) for row in NUMPY.values())}


def file_identity(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f'Regular release file required: {path.name}')
    digest = sha256()
    size = 0
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            size += len(chunk)
            digest.update(chunk)
    return size, digest.hexdigest()


def release_inventory(directory, version, *, seal=False):
    """Seal freshly built bytes or validate the complete on-disk upload set."""
    directory = Path(directory)
    names = download_names(version)
    sums = directory / 'SHA256SUMS'
    expected = names if seal else names | {sums.name}
    actual = {p.name for p in directory.iterdir()}
    if expected != actual:
        raise ValueError(f'Release files differ: missing={sorted(expected-actual)}, extra={sorted(actual-expected)}')
    records = {name: file_identity(directory / name) for name in sorted(names)}
    if records[gnu_sources.ARCHIVE_NAME] != (gnu_sources.ARCHIVE_BYTES, gnu_sources.ARCHIVE_SHA256):
        raise ValueError('GNU source archive size or SHA-256 differs')
    if any(size == 0 for size, _ in records.values()):
        raise ValueError('Empty release file')
    canonical = ''.join(f'{digest}  {name}\n' for name, (_, digest) in records.items()).encode('ascii')
    if seal:
        verify_chatbot(directory, version)
        with sums.open('xb') as stream:
            stream.write(canonical)
    records[sums.name] = file_identity(sums)
    if records[sums.name] != (len(canonical), sha256(canonical).hexdigest()):
        raise ValueError('Release SHA256SUMS differs from the downloads')
    if not seal:
        verify_chatbot(directory, version)
    return records
