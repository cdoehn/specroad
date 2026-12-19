"""One physical project root per reservation, scoped to one CLI execution.

The outer flock authorizes no writes. Native phases borrow exclusion only
inside that invocation, still using their own verified descriptors and owners.
Project-free calls need neither Linux imports nor project I/O.
"""
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
import os
from threading import get_ident


_current = ContextVar('specroad_project_use', default=None)


class _Reservation:
    def __init__(self, owner):
        self.owner = owner
        self.writer = None
        self.observers = 0

    def borrow(self, files):
        from .changes.lock_values import ProjectLockError
        self.owner.require_held()
        if self.writer is not None or self.observers:
            raise ProjectLockError('project_lock_busy')
        self.writer = files

    @contextmanager
    def observe(self):
        self.owner.require_held()
        self.observers += 1
        try:
            yield self.writer is not None
            self.owner.require_held()
        finally:
            self.observers -= 1


class _Invocation:
    def __init__(self, command, jobs):
        self.command = command
        self.jobs = jobs
        self.pid = os.getpid()
        self.thread = get_ident()
        self.roots = {}
        self.stack = ExitStack()
        self.active = True

    def reserve(self, boundary):
        from .changes._lock_files import LockFiles
        from .changes.lock_values import ProjectLockError
        key = boundary._root_identity
        if key in self.roots:
            self.roots[key].owner.require_held()
            boundary._check_root()
            return
        if any(value.owner.boundary.root == boundary.root for value in self.roots.values()):
            raise ProjectLockError('lock_root_changed', exit_code=6)
        with ExitStack() as pending:
            files = pending.enter_context(LockFiles(boundary.root))
            if files.boundary._root_identity != key:
                raise ProjectLockError('lock_root_changed', exit_code=6)
            files._acquire_kernel()
            from .changes._invocation_owner import advertise
            pending.enter_context(advertise(key, self.command, self.jobs))
            self.roots[key] = _Reservation(files)
            self.stack.enter_context(pending.pop_all())


@contextmanager
def command_lifetime(command, jobs):
    # A nested public dispatch is independent, even on the same thread.
    current = _Invocation(command, jobs)
    token = _current.set(current)
    try:
        with current.stack:
            yield
    finally:
        current.active = False
        _current.reset(token)


def current():
    value = _current.get()
    if (value is not None and value.active and value.pid == os.getpid()
            and value.thread == get_ident()):
        return value
    return None


def reservation(boundary):
    call = current()
    return None if call is None else call.roots.get(boundary._root_identity)
