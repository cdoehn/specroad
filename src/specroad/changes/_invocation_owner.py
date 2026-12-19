"""Optional Linux status hints. Only flock decides admission.

The empty anonymous descriptor names the command, never its raw arguments.
No writable directory, PID file, host configuration or recovery is needed.
Restricted procfs or unavailable memfd only removes optional display fields.
"""
from contextlib import contextmanager, suppress
from datetime import datetime, timezone
from itertools import islice
import os
import re
import time

_COMMAND = re.compile(r'[a-z][a-z0-9._-]{0,80}')
_JOBS = re.compile(r'[1-9][0-9]{0,8}')


def _prefix(key):
    return f'specroad-v1:{key[0]}:{key[1]}:'


@contextmanager
def advertise(key, command, jobs):
    fd = None
    if hasattr(os, 'memfd_create') and _COMMAND.fullmatch(command):
        count = jobs if isinstance(jobs, str) and _JOBS.fullmatch(jobs) else ''
        name = f'{_prefix(key)}{command}:{count}:{int(time.time())}:{int(time.monotonic())}'
        with suppress(OSError):
            fd = os.memfd_create(name, os.MFD_CLOEXEC)
    try:
        yield
    finally:
        if fd is not None:
            with suppress(OSError):
                os.close(fd)


def _holder(key):
    # /proc/locks uses hexadecimal major/minor and a decimal inode.
    expected = os.major(key[0]), os.minor(key[0]), key[1]
    with open('/proc/locks', 'rb') as stream:
        for line in islice(stream, 4096):
            row = line.split()
            if len(row) < 6 or row[1:4] != [b'FLOCK', b'ADVISORY', b'WRITE']:
                continue
            major, minor, inode = row[5].split(b':')
            if (int(major, 16), int(minor, 16), int(inode)) == expected:
                pid = int(row[4])
                if 0 < pid < 2**31:
                    return pid
    return None


def _label(pid, key):
    prefix = '/memfd:' + _prefix(key)
    with os.scandir(f'/proc/{pid}/fd') as entries:
        for entry in islice(entries, 256):
            try:
                link = os.readlink(entry.path)
            except OSError:
                continue
            if not link.startswith(prefix):
                continue
            command, jobs, epoch, start = link[len(prefix):].removesuffix(' (deleted)').split(':')
            if (_COMMAND.fullmatch(command) and (not jobs or _JOBS.fullmatch(jobs))
                    and epoch.isdecimal() and start.isdecimal()):
                stamp = datetime.fromtimestamp(int(epoch), timezone.utc)
                return dict(command=command.replace('.', ' '), jobs=int(jobs) if jobs else None,
                            started_at=stamp.isoformat(), elapsed_seconds=max(0, int(time.monotonic()) - int(start)))
    return {}


def busy_info(boundary):
    facts = {'state': 'busy'}
    with suppress(OSError, ValueError, OverflowError):
        key = boundary._root_identity
        pid = _holder(key)
        if pid is not None:
            facts['process_id'] = pid
            facts.update(_label(pid, key))
    return facts


def observe_use(boundary):
    from ._lock_files import LockFiles
    from .lock_values import ProjectLockError
    from ..security import SafetyViolation
    try:
        with LockFiles(boundary.root) as files:
            with files.observe_mutex() as busy:
                pass
        return busy_info(boundary) if busy else {'state': 'idle'}
    except (OSError, ProjectLockError, SafetyViolation):
        return {'state': 'unknown'}
