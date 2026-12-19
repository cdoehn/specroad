"""Private, flat spec/<kind>/<file> images bound to an existing writer.

The source of the new bytes is the fully qualified target. Never clone by
hard link, traverse arbitrary project trees or recursively delete by pathname.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
import stat

from ..authoring._bootstrap_io import directory
from ..model.paths import ARTIFACT_PATHS
from ..security import paths as guards
from ._publication_observation import _stamp
from ._staging_files import _image, _write_new
from .write_guard_values import require


def _check(condition):
    require(condition, 'write_tree_changed', exit_code=6)


def _entry(fd, name):
    return os.stat(name, dir_fd=fd, follow_symlinks=False)


def _ordinary(fd, device):
    info = os.fstat(fd)
    return (info.st_dev == device and not info.st_mode & 0o7000
            and info.st_uid == os.geteuid() and info.st_gid == os.getegid()
            and (not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o700 == 0o700)
            and not os.listxattr(fd))


def _folders(payload):
    groups = {}
    for path in payload:
        if path.startswith('spec/'):
            _, kind, name = path.split('/')
            groups.setdefault(kind, {})[name] = path
    return groups


class SpecTree:
    def __init__(self, payload, modes):
        self.payload = payload
        self.folders = _folders(payload)
        self.modes = modes
        self.parents = {}
        self.ids = {}
        self.times = {}

    def capture(self, session, root):
        """Decline if an exchange would drop unrelated entries or metadata."""
        device = os.fstat(session.files.root_fd).st_dev
        if not _ordinary(root, device):
            return False
        self.parents[('spec',)] = _stamp(os.fstat(root))
        kinds = {item[0] for item in ARTIFACT_PATHS.values()}
        for kind in os.listdir(root):
            if kind not in kinds or not stat.S_ISDIR(_entry(root, kind).st_mode):
                return False
            with directory(root, (kind,)) as fd:
                names = self.folders.setdefault(kind, {})
                if not _ordinary(fd, device) or set(os.listdir(fd)) != names.keys():
                    return False
                self.parents['spec', kind] = _stamp(os.fstat(fd))
                for name, path in names.items():
                    info = _entry(fd, name)
                    _check(guards._identity(info) == session.identities[path])
                    file = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
                    try:
                        _check(guards._signature(os.fstat(file)) == guards._signature(info))
                        if not _ordinary(file, device):
                            return False
                    finally:
                        os.close(file)
                    self.ids[path] = guards._identity(info)
                    self.times[path] = (info.st_atime_ns, info.st_mtime_ns)
        _check(set(os.listdir(root)) == self.folders.keys())
        return True

    def _write(self, fd, items, source):
        result = {}
        for name, path in items:
            data = self.payload[path]
            times = source.times[path] if data == source.payload.get(path) else None
            result[path] = _write_new(fd, name, data, mode=self.modes[path], times=times)
        return result

    def build(self, stage, source, jobs):
        """Workers own disjoint names in private directories, never live paths."""
        for kind in source.folders:
            self.folders.setdefault(kind, {})
        cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)
        workers = min(jobs, cpu_count() or 1)
        os.mkdir('spec', 0o700, dir_fd=stage)
        with directory(stage, ('spec',)) as root:
            for kind, names in self.folders.items():
                os.mkdir(kind, 0o700, dir_fd=root)
                with directory(root, (kind,)) as fd:
                    items = list(names.items())
                    count = min(workers, len(items))
                    if count <= 1:
                        self.ids.update(self._write(fd, items, source))
                    else:
                        with ThreadPoolExecutor(max_workers=count) as pool:
                            chunks = [pool.submit(self._write, fd, items[i::count], source)
                                      for i in range(count)]
                            for chunk in chunks:
                                self.ids.update(chunk.result())
                    key = ('spec', kind)
                    os.fchmod(fd, source.parents.get(key, {}).get('mode', 0o700))
                    os.fsync(fd)
                    self.parents[key] = _stamp(os.fstat(fd))
            os.fchmod(root, source.parents[('spec',)]['mode'])
            os.fsync(root)
            self.parents[('spec',)] = _stamp(os.fstat(root))
        os.fsync(stage)

    def check_root(self, parent):
        _check(_stamp(_entry(parent, 'spec')) == self.parents[('spec',)])

    def verify(self, parent, *, private=True, remove=False):
        """Only unlink a verified private image, using its original names and IDs."""
        _check(private or not remove)
        if private:
            _check(os.fstat(parent).st_mode & 0o077 == 0 and set(os.listdir(parent)) == {'spec'})
        self.check_root(parent)
        with directory(parent, ('spec',)) as root:
            _check(_stamp(os.fstat(root)) == self.parents[('spec',)])
            _check(set(os.listdir(root)) == self.folders.keys())
            for kind, names in self.folders.items():
                with directory(root, (kind,)) as fd:
                    expected = self.parents['spec', kind]
                    _check(_stamp(os.fstat(fd)) == expected)
                    _check(set(os.listdir(fd)) == names.keys())
                    for name, path in names.items():
                        data = self.payload[path]
                        _image(fd, name, len(data), sha256(data).hexdigest(), identity=self.ids[path])
                        info = _entry(fd, name)
                        _check(guards._identity(info) == self.ids[path] and info.st_nlink == 1
                               and stat.S_IMODE(info.st_mode) == self.modes[path]
                               and (info.st_uid, info.st_gid) == (os.geteuid(), os.getegid()))
                        if remove:
                            os.unlink(name, dir_fd=fd)
                    if remove:
                        os.fsync(fd)
                _check(_stamp(_entry(root, kind)) == expected)
                if remove:
                    os.rmdir(kind, dir_fd=root)
            if remove:
                os.fsync(root)
        self.check_root(parent)
        if remove:
            os.rmdir('spec', dir_fd=parent)
            os.fsync(parent)
