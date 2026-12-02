"""Read private control files without creating or changing them."""
import json
import os
import stat

from dev.test_hosts.config import unique


def inspect_directory(root):
    for part in (root, *root.parents):
        if not stat.S_ISDIR(part.lstat().st_mode):
            raise ValueError('Linked or special control directory')
    info = root.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('Control directory must be private')


def inspect_file(info):
    _inspect_file(info, links=(1,))


def _inspect_file(info, *, links):
    if not stat.S_ISREG(info.st_mode) or info.st_nlink not in links or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('Control files must be private single regular files')


def read_json(path, *, max_bytes=1_000_000):
    inspect_directory(path.parent)
    for _ in range(8):
        named = path.lstat()
        # lstat can observe the old inode after a concurrent atomic unlink.
        # Do not admit or read that generation; retry the live name instead.
        _inspect_file(named, links=(0, 1))
        if named.st_nlink == 0:
            continue
        # A substituted FIFO must not block before its descriptor is checked.
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            if (named.st_dev, named.st_ino) != (before.st_dev, before.st_ino):
                continue
            # This inode was observed as a private single-link file above.
            # An atomic replacement can unlink it even before the first fstat.
            _inspect_file(before, links=(0, 1))
            return _read_generation(fd, before, max_bytes)
        finally:
            os.close(fd)
    raise ValueError('Live control file changed while opening')


def _read_generation(fd, before, max_bytes):
    if before.st_size > max_bytes:
        raise ValueError('Oversized live control file')
    with os.fdopen(os.dup(fd), 'rb') as stream:
        data = stream.read(max_bytes + 1)
    after = os.fstat(fd)
    _inspect_file(after, links=(0, 1))
    identity = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    if identity(before) != identity(after) or len(data) != before.st_size:
        raise ValueError('Live control file changed while reading')
    return json.loads(data, object_pairs_hook=unique)
