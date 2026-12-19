"""Renderer-free application boundary shared by all entry points."""

from contextlib import ExitStack
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Mapping

from .._invocation_lock import command_lifetime
from ._project_access import ProjectBusy, reserve_project
from .commands import builtin_registry
from .options import OptionResolutionError
from .invocation_context import InvocationContextBuilder
from .registry import CommandRegistry, CommandUsageError
from .requests import CommandRequest
from .results import CommandResult, FailureKind, OperationFailure, failed_result, thaw
from ..diagnostics import Diagnostic
from ..model.native_force_command_ids import COMMANDS as NATIVE_FORCE_COMMANDS


@dataclass(frozen=True)
class CommandResponse:
    result: CommandResult
    options: Mapping

    def __post_init__(self):
        object.__setattr__(self, "options", MappingProxyType(dict(self.options)))


def _error_options(arguments):
    """Honor an unambiguous error-report format without accepting invalid usage."""
    if isinstance(arguments, Mapping):
        arguments = arguments.get("options", {})
        if not isinstance(arguments, Mapping):
            return {}
    elif isinstance(arguments, CommandRequest):
        arguments = arguments.options
    if isinstance(arguments, Mapping):
        arguments = [flag + '=' + value if isinstance(value, str) else flag
                     for flag, value in arguments.items()
                     if flag in ("--format", "--quiet", "--no-color")
                     and (isinstance(value, str) or value is True)]
    if not isinstance(arguments, (list, tuple)) or not all(isinstance(item, str) for item in arguments):
        return {}
    # Tokens after the explicit option terminator are payload, never controls.
    if "--" in arguments:
        arguments = arguments[:arguments.index("--")]
    formats = []
    for index, item in enumerate(arguments):
        if item.startswith("--format="):
            formats.append(item.partition("=")[2])
        elif item == "--format":
            formats.append(arguments[index + 1] if index + 1 < len(arguments) else None)
    options = {"--format": formats[0]} if len(formats) == 1 and formats[0] in ("json", "sarif") else {}
    for flag in ("--quiet", "--no-color"):
        if arguments.count(flag) == 1:
            options[flag] = True
    return options


def execute(arguments: list[str] | tuple[str, ...] | CommandRequest, *, registry: CommandRegistry | None = None,
            cwd=None, profile_layers=(), configuration_layer=None,
            context_builder: InvocationContextBuilder | None = None, consumption=None,
            _progress=None, _lifetime=None) -> CommandResponse:
    with ExitStack() as local:
        return _run(arguments, registry, cwd, profile_layers, configuration_layer,
                    context_builder, consumption, _progress, _lifetime or local)


def _run(arguments, registry, cwd, profile_layers, configuration_layer, context_builder,
         consumption, _progress, lifetime):
    from ._validation_progress import ValidationOutput
    progress = ValidationOutput() if _progress is None else _progress
    try:
        response = _execute(arguments, registry, cwd, profile_layers, configuration_layer,
                            context_builder, consumption, progress, lifetime)
    except BaseException as error:
        progress.abort(error)
        raise
    # The console owns the last publication until stdout has been delivered.
    if progress.delivery is not None:
        progress.outcome = response.result.status.value
    if _progress is None and progress.delivery is not None:
        try:
            progress.finish(response.result.exit_code)
        except OSError:
            from ._delivery_failure import delivery_failure
            return CommandResponse(delivery_failure(response.result, FailureKind.ENVIRONMENT),
                                   response.options)
    return response


def _execute(arguments, registry, cwd, profile_layers, configuration_layer,
             context_builder, consumption, progress, lifetime):
    if isinstance(arguments, (list, tuple)):
        arguments = tuple(arguments)
    command = "unknown"
    options = _error_options(arguments)
    project = None
    preflight = None
    from ..force import ForceRequest, ForceDecisions, ForceContractError
    force = ForceDecisions()
    consumption_call = None
    operational_scope = ExitStack()
    try:
        selected = builtin_registry() if registry is None else registry
        invocation = (selected.bind_request(arguments) if isinstance(arguments, CommandRequest)
                      else selected.parse(arguments))
        command = invocation.command.command_id
        options = invocation.options
        lifetime.enter_context(command_lifetime(command, options.get('--jobs')))
        try:
            force = ForceDecisions(ForceRequest(options.get('--force', False), options.get('--force-reason')))
            from ..force_operations import scope, option_binding
            operational_scope.enter_context(scope(force, option_binding(options)))
        except (ForceContractError, UnicodeError) as error:
            raise CommandUsageError('Invalid explicit Force request') from error
        if (options.get('--metrics') is True or
                invocation.command.budget_policy_version == 'runtime-budget-v2'):
            from ..runtime.budget_policy import RESOURCE_OPTIONS, ResourcePolicyError
            from ..runtime.consumption import WorkConsumption, ConsumptionError
            try:
                targets = {k: v for k, v in options.items() if k in RESOURCE_OPTIONS}
                if targets or options.get('--metrics') is True:
                    work = WorkConsumption() if consumption is None else consumption
                    if type(work) is not WorkConsumption:
                        raise ConsumptionError('An owned work consumption ledger is required')
                    consumption_call = work.begin(targets)
            except (ResourcePolicyError, ConsumptionError) as error:
                raise CommandUsageError(str(error)) from error
        if (force.request.requested and invocation.command.command_class.value == 'normative_write'
                and command not in ('change.apply', *NATIVE_FORCE_COMMANDS)):
            raise CommandUsageError('This Force operation requires its native domain adapter')
        builder = InvocationContextBuilder() if context_builder is None else context_builder
        invocation = builder.prepare(
            invocation, cwd=cwd, profile_layers=profile_layers,
            configuration_layer=configuration_layer)
        invocation = replace(invocation, consumption_call=consumption_call)
        preflight = invocation.resolved.preflight
        if invocation.resolved.project_root is not None:
            # A trusted embedding can provide its own option resolver.
            reserve_project(invocation.resolved.project_root)
            # Identity and hashes remain unknown until a future model loader binds them.
            project = {"project_root": str(invocation.resolved.project_root),
                       "project_id": None, "model_root_sha256": None}
        if invocation.resolved.project_root is not None:
            from ..bundles._command_guard import require_partial_command
            require_partial_command(invocation)
        if '--code-root' in options:
            from ..changes.normal_access import guard_code_inputs
            verify = invocation.restore_services.code_source.checkout.verify
            operational_scope.enter_context(guard_code_inputs(verify))
        validation_session = None
        if command == 'validate':
            from ..runtime._validation_activity import observe
            from ..validation._reuse import session
            operational_scope.enter_context(observe(progress.start(invocation)))
            validation_session = operational_scope.enter_context(session(invocation))
        outcome = selected._run_handler(invocation)
        if '--code-root' in options and outcome.complete:
            from ..model.errors import ModelError
            from ..security import SafetyViolation
            try:
                verify()
            except SafetyViolation as error:
                raise OperationFailure(FailureKind.SECURITY, 'Unsafe code source.') from error
            except (ModelError, OSError) as error:
                raise OperationFailure(FailureKind.CONFLICT, 'Code input changed during the operation.') from error
        from .force_semantics import completed_policy
        outcome = completed_policy(invocation, outcome, force)
        if validation_session is not None:
            outcome = validation_session.finish(outcome)
    except ProjectBusy as error:
        outcome = error.result(command)
    except OperationFailure as error:
        outcome = failed_result(command, error.kind, str(error), complete=error.complete, details=error.details)
    except OptionResolutionError as error:
        outcome = failed_result(command, FailureKind(error.exit_code), str(error), details=error.details)
    except CommandUsageError as error:
        outcome = failed_result(command, FailureKind.USAGE, str(error))
    except OSError:
        outcome = failed_result(command, FailureKind.ENVIRONMENT, "A required I/O operation failed.")
    except Exception:
        outcome = failed_result(command, FailureKind.INTERNAL, "An internal command contract failed.")
    finally:
        operational_scope.close()
    attempted = outcome.details.get('authoring_attempt')
    if isinstance(attempted, Mapping) and attempted.get('force') is not None:
        outcome = replace(outcome, force=attempted['force'], validation_status=attempted['validation_status'])
    if not outcome.force['requested']:
        from .results import ResultStatus
        outcome = replace(outcome, force=force.summary,
            status=ResultStatus.FORCED if force.summary['used'] and outcome.status is ResultStatus.SUCCESS else outcome.status)
    if force.summary['used']:
        from ..force import validate_override
        for row in outcome.force['overrides']:
            checked = validate_override(thaw(row))
            force.decide(False if checked['original_decision'] == 'denied' else None,
                **{k: v for k, v in checked.items() if k != 'original_decision'})
        from .results import ResultStatus
        outcome = replace(outcome, force=force.summary,
            status=ResultStatus.FORCED if outcome.status is ResultStatus.SUCCESS else outcome.status)
    if outcome.project is None and project is not None:
        outcome = replace(outcome, project=project)
    # A handler can perform a later check against changed live state.
    # Keep that observation instead of replacing it with the entry check.
    if preflight is not None and 'preflight' not in outcome.details:
        outcome = replace(outcome, details={**outcome.details, 'preflight': preflight})
    observation = outcome.details.get('preflight')
    if (isinstance(observation, Mapping) and observation.get('preflight_detail_required')
            and not any(d.code == 'SRV167' for d in outcome.diagnostics)):
        outcome = replace(outcome, diagnostics=(*outcome.diagnostics,
            Diagnostic('SRV167', 'info', 'preflight_detail_required',
                       'Additional bounded metadata phases were required.')))
    if consumption_call is not None:
        if options.get('--metrics') is True:
            from ._runtime_metrics import attach_runtime_summary
            outcome = attach_runtime_summary(outcome, command, consumption_call)
        else:
            consumption_call.finish()
    return CommandResponse(outcome, options)


def execute_request(request: CommandRequest | Mapping, **context_inputs) -> CommandResponse:
    """Execute a canonical structured request through the normal CLI pipeline."""
    try:
        current = request if isinstance(request, CommandRequest) else CommandRequest.from_mapping(request)
    except CommandUsageError as error:
        return CommandResponse(failed_result("unknown", FailureKind.USAGE, str(error)), _error_options(request))
    return execute(current, **context_inputs)


def dispatch_result(arguments, **kwargs) -> CommandResult:
    return execute(arguments, **kwargs).result


def dispatch(arguments, **kwargs) -> int:
    try:
        return dispatch_result(arguments, **kwargs).exit_code
    except OperationFailure as error:
        return int(error.kind)
    except OSError:
        return 5
    except Exception:
        return 4
