"""Measured read-only Plan work and native publication/resume operations."""
from contextlib import nullcontext
from dataclasses import replace

from ..qualification.errors import require, guarded, persisted_contract
from ..work._public_errors import work_errors
from ..work.plan import prepare, protected_paths, checked, advance, resume, outcome
from ..work.root import WorkDirectory
from ..work.checkpoints import CheckpointStore
from ..work.resume import _runtime_build
from ..runtime.consumption import WorkConsumption
from ..runtime.plan_work import measured_plan_work, boundary
from .results import CommandResult, FailureKind, OperationFailure


def selected(invocation):
    from ..runtime.identity import version_info
    return (version_info()['build_identity_status'] == 'recorded'
        or '--work-dir' in invocation.options or invocation.consumption_call is not None)


def _store(invocation, initial):
    from .work_handler import absolute
    requested = invocation.options.get('--work-dir')
    if requested is not None:
        from pathlib import Path
        path = Path(requested)
        requested = absolute(str(path if path.is_absolute() else invocation.resolved.working_directory/path))
    return CheckpointStore(WorkDirectory(initial,protected_roots=(),
        protected_paths=protected_paths(initial),directory=requested),initial)


def _deliver(invocation, manifest, store):
    document, code = outcome(manifest)
    payload = document['result']
    command = invocation.command.command_id
    details = {k:v for k,v in document['summary'].items() if k not in ('complete','failure_kind','validation_status','force')}
    if payload is not None and payload.get('observation', {}).get('format_version') == 'plan-progress-summary-v1':
        evidence = details['input_snapshot']
        details['input_snapshot'] = dict(format_version='plan-work-snapshot-summary-v1',
            snapshot_sha256=evidence['snapshot_sha256'], file_count=len(evidence['files']),
            live_project_revalidated=evidence['live_project_revalidated'],
            project_writes_performed=evidence['project_writes_performed'])
    if command == 'work.resume':
        payload = dict(format_version='work-command-v1',operation='resume',data=payload)
    from ..model.canonical import canonical_json_bytes
    raw=canonical_json_bytes(payload)
    if not code and len(raw)>262144:
        from ..query._plan_context_delivery import publish_context
        from ..security import ProjectBoundary
        from pathlib import Path
        path=store._location.path or Path(document['project']['project_root'])
        reference=publish_context(raw,ProjectBoundary(path),schema=invocation.command.protocol.result_schema)
        return CommandResult(command,project=document['project'],result_ref=reference,details=details)
    return (CommandResult.failed(command,FailureKind(code),complete=True,result=payload,details=details)
        if code else CommandResult(command,project=document['project'],result=payload,details=details))


def _publish(store, chain):
    with store._location.for_checkpoint(require_empty=True) as held:
        for manifest in chain:
            store._publish_held(held,manifest,store._pointer(held))


def _run(invocation, store, current, *, chain=None):
    from .work_handler import continuation
    own = invocation.consumption_call is None
    call = WorkConsumption().begin() if own else invocation.consumption_call
    unavailable = False
    known=set(current.objects)
    retained=len(current.raw)+sum(len(raw) for raw in current.objects.values())
    call.account_bytes('memory',retained)
    try:
        with measured_plan_work(call):
            while current.as_dict()['state'] != 'completed':
                boundary('plan_work_unit','start')
                current = advance(current) if chain is not None else resume(store)
                if chain is not None: chain.append(current)
                added=len(current.raw)+sum(len(raw) for key,raw in current.objects.items() if key not in known)
                known.update(current.objects)
                retained+=added
                call.account_bytes('memory',added)
                exceeded = boundary('plan_work_unit','end')
                if exceeded and current.as_dict()['state'] != 'completed' and not unavailable:
                    if chain is not None:
                        try:
                            _publish(store,chain)
                        except OSError as error:
                            retained = sum(len(raw) for raw in current.objects.values()) + len(current.raw)
                            if retained * 8 > call._policy['effective_budgets']['memory']['value']:
                                raise OperationFailure(FailureKind.ENVIRONMENT,'plan_work_storage_unavailable',
                                    details=dict(errno=error.errno,blocked_reason='external_checkpoint_storage',
                                        attempted_alternatives=['bounded_blocks','in_memory_completion'],
                                        required='writable_external_work_directory')) from error
                            unavailable = True
                        else:
                            return continuation(invocation.command.command_id,store,current)
                    else:
                        return continuation('work.resume',store,current)
            return _deliver(invocation,current,store)
    finally:
        call.account_bytes('memory',retained,release=True)
        if own: call.finish()


@guarded
@persisted_contract
@work_errors
def start(invocation, *, selection=None, options=None):
    initial = prepare(invocation,selection=selection,options=options)
    return _run(invocation,_store(invocation,initial),initial,chain=[initial])


@guarded
@persisted_contract
@work_errors
def work_command(invocation, store, operation):
    from .work_handler import _payload, absolute
    require(not any(k in invocation.options for k in ('--project','--force','--expected-lock-sha256',
        '--expected-work-lock-sha256','--work-recovery-reason','--accept-remote-risk')),
        'plan_work_read_only_override',exit_code=2)
    checked(store.read())
    if operation == 'export':
        from ..work.package_publication import publish_work_package
        # A partial live capture cannot be advertised as self-contained.
        _,_,_,evidence = checked(store.read())
        require('seal' in evidence,'plan_work_snapshot_incomplete',exit_code=6)
        output = absolute(invocation.options['--output'])
        return _payload(operation,publish_work_package(store,output_root=output.parent,output=output.name))
    if operation == 'cancel':
        from ..work.control import _cancel
        return _payload(operation,_cancel(store,invocation.options['--reason'],_runtime_build(),checked,
                                          lambda current:nullcontext()))
    require(operation == 'resume','plan_work_operation_invalid',exit_code=2)
    return _run(invocation,store,store.read())
