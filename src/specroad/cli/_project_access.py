"""Nonblocking admission at the point where a live project is selected."""
from .._invocation_lock import current
from .results import FailureKind, OperationFailure, failed_result


class ProjectBusy(OperationFailure):
    def __init__(self, boundary):
        from ..changes._invocation_owner import busy_info
        self.boundary = boundary
        info = busy_info(boundary)
        message = 'Project is already in use'
        if 'command' in info:
            message += ' by specroad ' + info['command']
            if info['jobs'] is not None:
                message += ' --jobs ' + str(info['jobs'])
        if 'process_id' in info:
            message += f" (PID {info['process_id']})"
        message += '. Wait for it to finish or use another working copy.'
        facts = dict(state='busy', reason='project_in_use', model_loaded=False,
                     write_authorized=False, normal_operation_started=False,
                     recovery_performed=False)
        # Keep the more specific, pre-existing native writer diagnosis. Never
        # start a handler just because the other process exits during diagnosis.
        if 'command' not in info:
            from ..changes.write_guard_read import inspect_write_state
            observed = inspect_write_state(boundary.root)
            if observed['state'] == 'writer_active':
                facts.update(observed, reason='project_writer_active', exit_code=6)
        super().__init__(FailureKind.CONFLICT, message,
                         details={'project_use': info, 'preflight': facts})

    def result(self, command):
        if command == 'project.inspect' and self.details['preflight']['state'] == 'writer_active':
            from ..authoring.project_inspection import busy_inspection
            result = busy_inspection(self.boundary)
            if result is not None:
                return result
        return failed_result(command, self.kind, str(self), details=self.details)


def reserve_project(root):
    """Reserve a selected live root before reading any model bytes."""
    call = current()
    if call is None or call.command == 'lock.status':
        return
    from ..changes.lock_values import ProjectLockError
    from ..security import ProjectBoundary, SafetyViolation
    try:
        boundary = root if type(root) is ProjectBoundary else ProjectBoundary(root)
        call.reserve(boundary)
    except ProjectLockError as error:
        if error.reason == 'project_lock_busy':
            raise ProjectBusy(boundary) from error
        raise OperationFailure(FailureKind(error.exit_code), error.reason) from error
    except SafetyViolation as error:
        raise OperationFailure(FailureKind.SECURITY, 'Unsafe project directory.') from error


def reserve_sources(requests):
    for source in requests:
        if source.kind != 'bundle':
            reserve_project(source.root)
