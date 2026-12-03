"""Canonical regular-file ZIP bytes and exclusive publication."""
from io import BytesIO
import os
from pathlib import Path, PurePosixPath
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_STORED


def archive_bytes(payload, *, compression=ZIP_STORED):
    stream = BytesIO()
    with ZipFile(stream, 'w', compression=compression, compresslevel=9 if compression != ZIP_STORED else None) as archive:
        for name, raw in sorted(payload.items()):
            path = PurePosixPath(name)
            if (not name or path.is_absolute() or str(path) != name or '\\' in name
                    or '..' in path.parts or type(raw) is not bytes):
                raise ValueError('Unsafe candidate member')
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.compress_type = compression
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return stream.getvalue()


def publish(raw, output):
    output = Path(output).absolute()
    if any(p.is_symlink() for p in (output, *output.parents)):
        raise ValueError('Linked candidate destination')
    if os.path.lexists(output):
        raise FileExistsError(output)
    fd, name = tempfile.mkstemp(prefix='.release-candidate-', dir=output.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.link(temporary, output)
        directory = os.open(output.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        temporary.unlink(missing_ok=True)
    return output
