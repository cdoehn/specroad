"""Supply the two original source RPMs as one reusable offline companion."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ASSETS = Path(__file__).resolve().parents[1] / 'distribution_assets' / 'gnu-runtime'
ARCHIVE_NAME = 'specroad-gnu-runtime-sources-v1.zip'
ARCHIVE_BYTES = 216768740
ARCHIVE_SHA256 = '533ee8597c217a1f23810ad32e84e8340fe022c4acbbd95e96d2ac03ac39dc08'
DOWNLOAD_URL = 'https://github.com/cdoehn/specroad/releases/latest/download/' + ARCHIVE_NAME
NOTICES = ('GCC-exception-3.1.txt', 'GPL-3.0.txt', 'LGPL-2.1.txt', 'LGPL-3.0.txt',
           'NumPy-NOTICES.txt', 'SOURCES.md', 'originals.json')


def companion_descriptor():
    return dict(filename=ARCHIVE_NAME, size=ARCHIVE_BYTES, sha256=ARCHIVE_SHA256, download_url=DOWNLOAD_URL)


def notices():
    return {name: (ASSETS / name).read_bytes() for name in NOTICES}


def source_inventory(documents):
    components = json.loads(documents['originals.json'])['components']
    return {row['source_rpm']: (row['source_rpm_bytes'], row['source_rpm_sha256'])
            for row in components}


def copy_checked(source, destination, size, digest):
    total = 0
    check = sha256()
    while total <= size:
        block = source.read(min(1024 * 1024, size - total + 1))
        if not block:
            break
        total += len(block)
        check.update(block)
        if destination is not None:
            destination.write(block)
    if total != size or check.hexdigest() != digest:
        raise ValueError('GNU source size or SHA-256 differs')


@contextmanager
def input_file(path):
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Linked GNU source input')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError('Regular GNU source input required')
        yield stream


def member(name):
    info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    info.compress_type = ZIP_STORED
    return info


def verify_companion(path):
    """Bind the whole ZIP, including its member names, unmodified bytes and framing."""
    with input_file(Path(path).absolute()) as stream:
        if os.fstat(stream.fileno()).st_size != ARCHIVE_BYTES:
            raise ValueError('GNU source archive size differs')
        copy_checked(stream, None, ARCHIVE_BYTES, ARCHIVE_SHA256)


def prepare_companion(source_directory, output_directory):
    """Reuse a verified companion or publish it completely before the binaries."""
    directory = Path(output_directory).absolute()
    if any(p.is_symlink() for p in (directory, *directory.parents)) or not directory.is_dir():
        raise ValueError('Regular GNU source output directory required')
    output = directory / ARCHIVE_NAME
    if os.path.lexists(output):
        verify_companion(output)
        return output
    originals = Path(source_directory).absolute()
    documents = notices()
    expected = source_inventory(documents)
    fd, name = tempfile.mkstemp(prefix='.gnu-sources-', dir=directory)
    try:
        with os.fdopen(fd, 'w+b') as stream:
            with ZipFile(stream, 'w') as archive:
                for key in sorted(set(documents) | set(expected)):
                    if key in documents:
                        archive.writestr(member(key), documents[key])
                    else:
                        size, digest = expected[key]
                        with input_file(originals / key) as source, archive.open(member(key), 'w') as dest:
                            copy_checked(source, dest, size, digest)
            stream.flush()
            os.fsync(stream.fileno())
        verify_companion(name)
        os.chmod(name, 0o644)
        try:
            os.link(name, output)
        except FileExistsError:
            verify_companion(output)
        dfd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    finally:
        Path(name).unlink(missing_ok=True)
    return output
