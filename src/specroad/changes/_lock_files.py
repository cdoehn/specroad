"""Descriptor-bound lock storage. All three lock kinds share the root-inode mutex.

Linux local filesystems are the native scope. flock is advisory: independent
noncooperating writers or a hostile filesystem are not sandboxed. There is no
persistent mutex pathname to unlink and accidentally split into two mutexes.
"""
from __future__ import annotations
from contextlib import contextmanager
import errno
import os
import stat
import sys
from ..security import ProjectBoundary, SafetyViolation
from .._invocation_lock import reservation
from ..model.errors import ModelError
from ..model.operational_paths import OPERATIONAL_DIRECTORIES, EMPTY_OPERATIONAL_DIRECTORIES, passive_journal_directory
from ..security import paths as guards
from .lock_values import ProjectLockError, LockRecord, MAX_LOCK_BYTES, LOCK_PATH


def identity(info):
    return {'device': str(info.st_dev), 'inode': str(info.st_ino)}


def require_native_lock():
    if not sys.platform.startswith('linux') or not guards._HAS_SAFE_OPEN:
        raise ProjectLockError('native_lock_unavailable')


class LockFiles:
    def __init__(self, root):
        self.boundary = ProjectBoundary(root)
        self.root_fd = None
        self.held = False
        self._observing = False
        self._borrowed = None
        self.creator_pid = os.getpid()
        self._fcntl = None

    def __enter__(self):
        require_native_lock()
        self.boundary._check_root()
        self.root_fd = os.open(self.boundary.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0))
        try:
            self.check_root()
        except BaseException:
            os.close(self.root_fd); self.root_fd = None
            raise
        return self

    def check_root(self):
        self.boundary._check_root()
        if self.root_fd is None or guards._identity(os.fstat(self.root_fd)) != self.boundary._root_identity:
            raise ProjectLockError('lock_root_changed', exit_code=6)

    def acquire(self):
        if self._observing:
            raise ProjectLockError('read_observation_cannot_acquire_writer', exit_code=7)
        if self.creator_pid != os.getpid():
            raise ProjectLockError('inherited_lock_handle', exit_code=7)
        outer = reservation(self.boundary)
        if outer is not None:
            self.check_root()
            outer.borrow(self)
            self._borrowed = outer
            self.held = True
            return
        self._acquire_kernel()

    def _acquire_kernel(self):
        import fcntl
        self._fcntl = fcntl
        try:
            fcntl.flock(self.root_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno in (errno.EAGAIN, errno.EACCES):
                raise ProjectLockError('project_lock_busy') from error
            raise ProjectLockError('native_lock_unavailable') from error
        self.held = True
        self.check_root()

    @contextmanager
    def observe_mutex(self):
        """Observe contention under a shared guard, without writer authority.

        Concurrent observers may coexist. A successful probe excludes a new
        writer only until this scope ends; it is not a reusable admission.
        Never downgrade or unlock a caller's exclusive or inherited handle.
        """
        if self.creator_pid != os.getpid() or self.held or self._observing:
            raise ProjectLockError('mutex_observation_requires_unheld_handle', exit_code=7)
        self.check_root()
        outer = reservation(self.boundary)
        if outer is not None:
            self._observing = True
            try:
                with outer.observe() as busy:
                    yield busy
                    self.check_root()
            finally:
                self._observing = False
            return
        import fcntl
        busy = False
        try:
            fcntl.flock(self.root_fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno not in (errno.EAGAIN, errno.EACCES):
                raise ProjectLockError('native_lock_unavailable') from error
            busy = True
        self._observing = True
        try:
            self.check_root()
            yield busy
            self.check_root()
        finally:
            try:
                if not busy and self.creator_pid == os.getpid():
                    fcntl.flock(self.root_fd, fcntl.LOCK_UN)
            finally:
                self._observing = False

    def __exit__(self, *args):
        if self.root_fd is not None:
            try:
                # Forked children must never issue LOCK_UN on the parent's OFD.
                if self._borrowed is not None:
                    self._borrowed.writer = None
                    self._borrowed = None
                elif self.held and self.creator_pid == os.getpid():
                    self._fcntl.flock(self.root_fd, self._fcntl.LOCK_UN)
            finally:
                os.close(self.root_fd); self.root_fd = None; self.held = False

    def require_held(self):
        if not self.held or self.creator_pid != os.getpid():
            raise ProjectLockError('lock_not_held_by_this_process', exit_code=7)
        if self._borrowed is not None:
            if reservation(self.boundary) is not self._borrowed or self._borrowed.writer is not self:
                raise ProjectLockError('lock_not_held_by_this_process', exit_code=7)
            self._borrowed.owner.require_held()
        self.check_root()

    @contextmanager
    def directory(self, parts, *, create=False):
        self.check_root()
        descriptors, opened = [], []
        parent = self.root_fd
        try:
            for name in parts:
                try:
                    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    if not create:
                        yield None
                        return
                    self.require_held()
                    try:
                        os.mkdir(name, mode=0o700, dir_fd=parent)
                        os.fsync(parent)
                    except FileExistsError:
                        pass
                    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
                guards._regular(before, directory=True)
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0), dir_fd=parent)
                descriptors.append(child)
                if guards._identity(os.fstat(child)) != guards._identity(before):
                    raise ProjectLockError('lock_directory_changed', exit_code=6)
                try:
                    os.stat('specroad.json', dir_fd=child, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    from ..force_operations import permit
                    if not permit(False, gate='path:nested_project', subject='/'.join(parts),
                            observed='nested_project', requested='explicit_root_relative_operation'):
                        raise ProjectLockError('nested_lock_project', exit_code=7)
                opened.append((parent, name, child, guards._identity(before)))
                parent = child
            yield parent
            for parent, name, child, expected in opened:
                now = os.stat(name, dir_fd=parent, follow_symlinks=False)
                guards._regular(now, directory=True)
                if guards._identity(now) != expected or guards._identity(os.fstat(child)) != expected:
                    raise ProjectLockError('lock_directory_changed', exit_code=6)
            self.check_root()
        except OSError as error:
            if error.errno in (errno.ELOOP, errno.ENOTDIR):
                raise ProjectLockError('unsafe_lock_path', exit_code=7) from error
            raise
        finally:
            for fd in reversed(descriptors):
                os.close(fd)

    def _read(self, parent, name):
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        guards._regular(before)
        from ..force_operations import permit
        if not permit(before.st_nlink == 1, gate='safety:owner_link_count', subject=name,
                observed=before.st_nlink, requested=1):
            raise ProjectLockError('unsafe_lock_record', exit_code=7)
        if not permit(before.st_size <= MAX_LOCK_BYTES, gate='resource_limit:owner_bytes', subject=name,
                observed=before.st_size, requested=MAX_LOCK_BYTES):
            raise ProjectLockError('unsafe_lock_record', exit_code=7)
        limit = max(MAX_LOCK_BYTES, before.st_size)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_CLOEXEC', 0), dir_fd=parent)
        try:
            first = os.fstat(fd); guards._regular(first)
            if first.st_nlink != before.st_nlink or guards._signature(first) != guards._signature(before):
                raise ProjectLockError('lock_record_changed', exit_code=6)
            data = bytearray()
            while len(data) <= limit:
                chunk = os.read(fd, min(8192, limit + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
            after = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if (len(data) != first.st_size or guards._signature(os.fstat(fd)) != guards._signature(first)
                    or guards._signature(after) != guards._signature(first)):
                raise ProjectLockError('lock_record_changed', exit_code=6)
            return bytes(data), guards._identity(first)
        finally:
            os.close(fd)

    def read_record(self):
        with self.directory(('.specroad', 'locks')) as directory:
            if directory is None:
                return None, None
            names = sorted(os.listdir(directory))
            if not names:
                return None, None
            if names != ['project.json']:
                raise ProjectLockError('unknown_lock_entries')
            raw, ident = self._read(directory, 'project.json')
            return LockRecord(raw), ident

    def create_record(self, record):
        self.require_held()
        with self.directory(('.specroad', 'locks'), create=True) as directory:
            if os.listdir(directory):
                raise ProjectLockError('lock_recovery_required')
            # O_EXCL publishes only this owner, never truncates a prior record.
            # Interrupted writes leave a blocker; not a false absence of owner.
            fd = os.open('project.json', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0), 0o600, dir_fd=directory)
            try:
                data = record.source_bytes
                offset = 0
                while offset < len(data):
                    n = os.write(fd, data[offset:])
                    if n <= 0:
                        raise ProjectLockError('lock_record_write_incomplete', mutation_possible=True)
                    offset += n
                os.fsync(fd)
                ident = guards._identity(os.fstat(fd))
                os.fsync(directory)
            finally:
                os.close(fd)
        self.check_root()
        return ident

    def remove_record(self, expected, expected_identity):
        self.require_held()
        with self.directory(('.specroad', 'locks')) as directory:
            if directory is None:
                raise ProjectLockError('lock_record_missing', exit_code=6)
            raw, ident = self._read(directory, 'project.json')
            if raw != expected.source_bytes or ident != expected_identity:
                raise ProjectLockError('lock_owner_changed', exit_code=6)
            self.check_root()
            os.unlink('project.json', dir_fd=directory)
            os.fsync(directory)

    def append_audit(self, event_id, phase, raw):
        """Create one immutable operational audit event; never replace history."""
        from uuid import UUID
        if str(UUID(event_id)) != event_id or phase not in ('intent', 'completed'):
            raise ProjectLockError('invalid_lock_audit_identity', exit_code=2)
        if type(raw) is not bytes or not 0 < len(raw) <= MAX_LOCK_BYTES:
            raise ProjectLockError('invalid_lock_audit_data', exit_code=2)
        self.require_held()
        with self.directory(('.specroad', 'recovery', 'lock-audit'), create=True) as directory:
            name = event_id + '.' + phase + '.json'
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0), 0o600, dir_fd=directory)
            try:
                offset = 0
                while offset < len(raw):
                    n = os.write(fd, raw[offset:])
                    if n <= 0:
                        raise ProjectLockError('lock_audit_write_incomplete', mutation_possible=True)
                    offset += n
                os.fsync(fd)
                os.fsync(directory)
            finally:
                os.close(fd)
        return '.specroad/recovery/lock-audit/' + name

    def active_write_state_names(self):
        with self.directory(('.specroad', 'write-state')) as fd:
            names = [] if fd is None else sorted(os.listdir(fd))
        if 'force-attempts' in names:
            try:
                from .force_operational_receipts import completed_attempts
                completed_attempts(self)
            except (ValueError, TypeError, KeyError, OSError, ModelError, SafetyViolation):
                # No claim of passivity without all native original bindings.
                # The caller still reports the original blocker.
                pass
            else:
                names.remove('force-attempts')
        return names

    def journal_entries(self):
        found = []
        with self.directory(('.specroad',)) as directory:
            if directory is not None:
                for name in sorted(os.listdir(directory)):
                    info = os.stat(name, dir_fd=directory, follow_symlinks=False)
                    guards._regular(info, directory=stat.S_ISDIR(info.st_mode))
                    if name not in OPERATIONAL_DIRECTORIES or not stat.S_ISDIR(info.st_mode):
                        found.append('.specroad/' + name)
                    elif name in EMPTY_OPERATIONAL_DIRECTORIES:
                        with self.directory(('.specroad', name)) as child:
                            if (self.active_write_state_names() if name == 'write-state' else os.listdir(child)):
                                found.append('.specroad/' + name)
        for folder in ('transactions', 'recovery'):
            with self.directory(('.specroad', folder)) as directory:
                if directory is None:
                    continue
                for name in sorted(os.listdir(directory)):
                    info = os.stat(name, dir_fd=directory, follow_symlinks=False)
                    guards._regular(info, directory=stat.S_ISDIR(info.st_mode))
                    # Only the explicit completed receipt / lock-audit namespaces
                    # are outside active journals; no self-declared terminal state.
                    reserved = passive_journal_directory(folder, name)
                    if reserved and stat.S_ISDIR(info.st_mode):
                        continue
                    found.append('.specroad/' + folder + '/' + name)
        return tuple(found)
