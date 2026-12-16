"""Normal project access observes interruption state; it never repairs it.

Only a live native writer capability can read its own unchanged inputs and
completion records. A matching PID or a serialized owner is not that capability.
"""
from contextlib import contextmanager
from contextvars import ContextVar

from .write_guard_values import WriteGuardError

_writer = ContextVar('specroad_native_writer', default=None)
_reader = ContextVar('specroad_native_read_mutex', default=None)
_code_guard = ContextVar('specroad_code_input_guard', default=None)


@contextmanager
def guard_code_inputs(verify):
    """Add a freshness check to every native writer without lending it read authority."""
    token = _code_guard.set(verify)
    try:
        yield
    finally:
        _code_guard.reset(token)


def verify_code_inputs():
    verify = _code_guard.get()
    if verify is not None:
        from ..model.errors import ModelError
        try:
            verify()
        except ModelError as error:
            raise WriteGuardError(error.reason, exit_code=6) from error


@contextmanager
def normal_read_mutex(files):
    """Reuse a held root mutex for Work or generated-output source checks.

    This lends no writer authority and does not bypass interruption metadata.
    Each observation must still verify the exact root and live capability.
    """
    from ._lock_files import LockFiles
    if type(files) is not LockFiles:
        raise TypeError('An actual native root mutex is required')
    files.require_held()
    token = _reader.set(files)
    try:
        yield
        files.require_held()
    finally:
        _reader.reset(token)


class NormalAccessError(WriteGuardError):
    def __init__(self, observation):
        self.observation = dict(observation)
        super().__init__('project_' + observation['state'],
                         exit_code=6 if observation['state'] == 'writer_active' else 5)

    def diagnostic(self):
        return {**super().diagnostic(), **self.observation,
                'normal_operation_started': False, 'recovery_performed': False}


def require_normal_access(root, *, expected_project_id=None):
    from ..authoring.bootstrap_guard import require_bootstrap_complete
    require_bootstrap_complete(root)
    from .locking import HeldProjectLock
    from ..security import ProjectBoundary
    held = _writer.get()
    boundary = ProjectBoundary(root)
    if type(held) is HeldProjectLock and held._files.boundary.root == boundary.root:
        held.check()
        if (held.record.data['kind'] == 'writer'
                and held._files.boundary._root_identity == boundary._root_identity
                and (expected_project_id is None or held.record.data['project_id'] == expected_project_id)
                and not held._files.journal_entries()
                and getattr(held, '_write_release_allowed', True)):
            return
    from ..storage.operational_preflight import observe_operational_preflight
    observed = observe_operational_preflight(boundary)
    observation = observe_normal_state(root, observed, expected_project_id=expected_project_id)
    from ..force_operations import read_access
    if not read_access(root, observation):
        raise NormalAccessError(observation)


def observe_normal_state(root, observed, *, expected_project_id=None):
    """Do not defeat the bounded metadata scan with an unbounded diagnosis."""
    from .write_guard_read import inspect_write_state
    if not observed['inspection_complete']:
        state = 'corrupted' if (observed['unresolved_paths'] or any(
            p.startswith('.specroad/write-state/') for p in observed['unknown_paths'])) else 'unknown'
        return dict(state=state, project_corrupted=state == 'corrupted',
                    manual_git_restore_required=state == 'corrupted',
                    normal_operation_started=False, write_authorized=False,
                    recovery_performed=False, observation_only=True)
    result = inspect_write_state(root, expected_project_id=expected_project_id,
                                 _held_files=_reader.get())
    if result['state'] == 'writer_active':
        result['exit_code'] = 6
    if result['state'] == 'clean' and observed['consistency_state'] != 'consistent':
        # An unclassified entry cannot be made harmless by a narrower reader.
        result.update(state='unknown', exit_code=5)
    return result
