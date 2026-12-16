"""Optional external snapshots. The trust record lives outside the cache.

Only the writer records the digest of its own in-memory bytes. A file supplied
by the cache is never enrolled. A torn pair or concurrent replacement is a miss.
"""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import os
from pathlib import Path
import secrets
import stat

_NAME = 'specroad-validation-v1.json'
_BLOCK = 65536


class CacheMiss(Exception):
    """Reason codes are operational and never carry paths or input bytes."""


def _separate(a, b):
    if a == b or a in b.parents or b in a.parents:
        raise CacheMiss('overlap')


@contextmanager
def _directory(path, create):
    """Walk from / with no link traversal, including during creation."""
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    fd = os.open('/', flags)
    try:
        for part in path.parts[1:]:
            parent = os.fstat(fd)
            if (parent.st_uid not in (0, os.geteuid()) or
                    parent.st_mode & 0o022 and not parent.st_mode & stat.S_ISVTX):
                raise CacheMiss('unsafe_parent')
            try:
                child = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
                child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise CacheMiss('not_private')
        yield fd
    finally:
        os.close(fd)


def _private_file(info):
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_uid != os.geteuid() or info.st_mode & 0o077):
        raise CacheMiss('unsafe_file')


def _read(directory, name, limit):
    _private_file(os.stat(name, dir_fd=directory, follow_symlinks=False))
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(fd, 'rb', buffering=0) as stream:
        info = os.fstat(fd)
        _private_file(info)
        if info.st_size > limit:
            raise CacheMiss('read_budget')
        raw = bytearray()
        while len(raw) < info.st_size:
            block = stream.read(min(_BLOCK, info.st_size - len(raw)))
            if not block:
                raise CacheMiss('short_read')
            raw.extend(block)
        if os.fstat(fd).st_size != len(raw):
            raise CacheMiss('changed')
        return raw


def _check_destination(directory, name):
    try:
        _private_file(os.stat(name, dir_fd=directory, follow_symlinks=False))
    except FileNotFoundError:
        pass


def _publish(directory, name, data):
    _check_destination(directory, name)
    temporary = '.specroad-' + secrets.token_hex(16)
    fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, 'wb') as stream:
            for start in range(0, len(data), _BLOCK):
                stream.write(memoryview(data)[start:start + _BLOCK])
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
    finally:
        try:
            os.unlink(temporary, dir_fd=directory)
        except FileNotFoundError:
            pass


def _destination(path):
    # Reject ambiguous paths before collapsing '..' across a symlink.
    absolute = Path(os.path.abspath(path))
    if absolute != Path(path).resolve():
        raise CacheMiss('unsafe_parent')
    return absolute


def _identity(resolved):
    info = resolved.stat()
    if not stat.S_ISDIR(info.st_mode):
        raise CacheMiss('source_changed')
    return sha256(os.fsencode(resolved)).hexdigest(), info.st_dev, info.st_ino


class Store:
    def __init__(self, path, protected, limit):
        if os.name != 'posix' or not hasattr(os, 'O_NOFOLLOW'):
            raise CacheMiss('unsupported')
        home = os.environ.get('XDG_STATE_HOME') or str(Path.home() / '.local/state')
        if not Path(home).is_absolute():
            raise CacheMiss('state_unavailable')
        self.root = _destination(path)
        self.state = _destination(Path(home) / 'specroad-validation-v1')
        self.stamp = sha256(os.fsencode(self.root)).hexdigest() + '.sha256'
        self.limit = limit - 32
        if self.limit <= 0:
            raise CacheMiss('read_budget')
        _separate(self.root, self.state)
        self.protected = tuple(Path(source) for source in protected)
        self.sources = self._sources()

    def _sources(self):
        identities = []
        for source in self.protected:
            current = source.resolve(strict=True)
            _separate(self.root, current)
            _separate(self.state, current)
            identities.append(_identity(current))
        return identities

    def _verify_sources(self):
        if self._sources() != self.sources:
            raise CacheMiss('source_changed')

    def load(self):
        self._verify_sources()
        with _directory(self.state, False) as state:
            expected = _read(state, self.stamp, 32)
            if len(expected) != 32:
                raise CacheMiss('untrusted')
        with _directory(self.root, False) as root:
            data = _read(root, _NAME, self.limit)
        if sha256(data).digest() != expected:
            raise CacheMiss('untrusted')
        return data

    def save(self, data):
        if len(data) > self.limit:
            raise CacheMiss('write_budget')
        self._verify_sources()
        with ExitStack() as stack:
            root = stack.enter_context(_directory(self.root, True))
            state = stack.enter_context(_directory(self.state, True))
            self._verify_sources()
            _check_destination(state, self.stamp)
            _publish(root, _NAME, data)
            _publish(state, self.stamp, sha256(data).digest())
