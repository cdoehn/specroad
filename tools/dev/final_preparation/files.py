"""Owned, byte-bound preparation artifacts; existing inputs are never replaced."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(',', ':'), allow_nan=False) + '\n').encode('utf-8')


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def regular(path):
    path = Path(path).absolute()
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'linked_input')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'regular_private_input_required')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read()
        after = os.fstat(stream.fileno())
    signature = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    require(signature(before) == signature(opened) == signature(after) == signature(path.lstat()), 'changed_input')
    return raw


def inventory(root):
    root = Path(root).absolute()
    require(root.is_dir() and not any(p.is_symlink() for p in (root, *root.parents)), 'regular_directory_required')
    result = {}
    for path in sorted(root.rglob('*')):
        require(not path.is_symlink(), 'linked_input')
        if path.is_dir():
            continue
        raw = regular(path)
        result[path.relative_to(root).as_posix()] = dict(sha256=digest(raw), size=len(raw))
    return result


def write(root, name, raw):
    path = Path(root) / name
    require(not Path(name).is_absolute() and '..' not in Path(name).parts, 'unsafe_output_name')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


@contextmanager
def destination(output):
    output = Path(output).absolute()
    require(not any(p.is_symlink() for p in (output, *output.parents)), 'linked_output')
    require(not os.path.lexists(output), 'output_exists')
    stage = Path(tempfile.mkdtemp(prefix='.final-preparation-', dir=output.parent))
    try:
        yield stage
        require(not os.path.lexists(output), 'output_exists')
        # Native no-replace rename also covers a concurrent empty-directory creator.
        from specroad.authoring._bootstrap_io import rename_function, rename_new
        fd = os.open(output.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            rename_new(rename_function(), fd, stage.name, fd, output.name)
        finally:
            os.close(fd)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
