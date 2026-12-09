"""Exchange complete SQLite images without opening the live ledger for monitoring."""
from contextlib import closing, contextmanager, ExitStack
import os
from pathlib import Path
import sqlite3
import tempfile


def image_bytes(connection, private_directory):
    serialize = getattr(connection, 'serialize', None)
    if serialize is not None:
        return serialize()

    # Python 3.10 has SQLite's backup API. The caller publishes only the
    # closed, complete image with its usual exclusive, durable writer.
    with tempfile.TemporaryDirectory(prefix='.control-seed-', dir=private_directory) as directory:
        path = Path(directory) / 'seed.sqlite3'
        with closing(sqlite3.connect(path)) as copy:
            connection.backup(copy)
        return path.read_bytes()


def _ram_backed(stream):
    device = os.fstat(stream.fileno()).st_dev
    major_minor = f'{os.major(device)}:{os.minor(device)}'.encode('ascii')
    with open('/proc/self/mountinfo', 'rb') as mounts:
        for line in mounts:
            mount, filesystem = line.split(b' - ', 1)
            if mount.split()[2] == major_minor and filesystem.split()[0] in (b'tmpfs', b'ramfs'):
                return True
    return False


@contextmanager
def open_image(raw):
    if getattr(sqlite3.Connection, 'deserialize', None) is not None:
        with closing(sqlite3.connect(':memory:')) as memory:
            memory.deserialize(raw)
            yield memory
        return

    # Keep the Linux monitor memory-only even when Python lacks deserialize.
    # Check the opened file's filesystem before writing any history bytes.
    with ExitStack() as stack:
        with tempfile.NamedTemporaryFile(dir='/dev/shm', prefix='specroad-history-') as image:
            if not _ram_backed(image):
                raise OSError('A memory-backed SQLite snapshot is required')
            image.write(raw)
            image.flush()
            uri = Path(image.name).as_uri() + '?mode=ro&immutable=1'
            snapshot = stack.enter_context(closing(sqlite3.connect(uri, uri=True)))
        # The name is gone before inspection. Only the read-only handle lives on.
        yield snapshot
