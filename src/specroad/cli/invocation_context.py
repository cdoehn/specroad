"""Current-call prerequisites only; no cached root, session or model service.

This prepares the current option/metadata layer and its read-profile transaction
gate. Resource budgets and write authority remain separate contracts.
"""

from dataclasses import dataclass, replace
from typing import Callable

from .. import runtime
from .contracts import CommandUsageError, Invocation, PreflightProfile
from .options import resolve_options
from .results import FailureKind, OperationFailure


@dataclass(frozen=True)
class InvocationContextBuilder:
    """Trusted dependencies, separate from the command registry's handlers.

    Injection is a Python embedding seam, never controlled by project data.
    Neither this builder nor its default services retain a selected root.
    """
    runtime_check: Callable | None = None
    option_resolver: Callable | None = None
    restore_services: object = None
    publication_authority: object = None
    migration_gates: tuple = ()

    def prepare(self, invocation, *, cwd=None, profile_layers=(), configuration_layer=None):
        if not isinstance(invocation, Invocation):
            raise CommandUsageError("A parsed invocation is required")
        # An old context is not a reusable preflight certificate.
        current = replace(invocation, resolved=None, restore_services=None, publication_authority=None, migration_gates=())
        check = runtime.check_runtime if self.runtime_check is None else self.runtime_check
        resolve = resolve_options if self.option_resolver is None else self.option_resolver
        try:
            check()
        except runtime.UnsupportedRuntimeError as error:
            raise OperationFailure(FailureKind.ENVIRONMENT, "The current runtime is unsupported.") from error
        if (current.command.command_id.startswith('proposal.')
                and current.command.words[0] == 'proposal'):
            from .proposal_basis import check_proposal_basis_options
            check_proposal_basis_options(current, cwd=cwd)
        if self.publication_authority is not None:
            from ..changes.publication_values import PublicationAuthority
            if type(self.publication_authority) is not PublicationAuthority:
                raise CommandUsageError('A trusted PublicationAuthority is required')
        if type(self.migration_gates) is not tuple:
            raise CommandUsageError('Trusted native migration gates are required')
        if self.migration_gates:
            from ..validation import ModelGate
            if any(type(g) is not ModelGate for g in self.migration_gates):
                raise CommandUsageError('Trusted native migration gates are required')
        services = None
        # Bootstrap does not load project services merely to create defaults.
        # Explicit host inputs still receive their native type validation.
        if (self.restore_services is not None
                or current.command.preflight_for(current.options) is not PreflightProfile.BOOTSTRAP):
            from ..qualification.services import native_services
            services = native_services(self.restore_services)
        resolved = resolve(current, cwd=cwd, profile_layers=profile_layers,
                           configuration_layer=configuration_layer)
        if '--code-root' in current.options:
            from pathlib import Path
            from ..authoring.code_qualification import project_code_services
            from ..security import SafetyViolation
            if services is not None and services.code_source is not None:
                raise OperationFailure(FailureKind.SECURITY, 'The host already selected the code source.')
            origin = Path.cwd() if cwd is None else Path(cwd)
            try:
                services = project_code_services(origin / current.options['--code-root'], services,
                                                 explicit=True, model_root=resolved.project_root)
            except (SafetyViolation, RuntimeError) as error:
                raise OperationFailure(FailureKind.SECURITY, 'Unsafe code root.') from error
            except OSError as error:
                raise OperationFailure(FailureKind.ENVIRONMENT, 'Code root unavailable.') from error
        elif current.command.command_id.startswith('proposal.') and resolved.project_root is not None:
            from ..authoring.code_qualification import project_code_services
            services = project_code_services(resolved.project_root, services)
        return replace(current, publication_authority=self.publication_authority,
                       migration_gates=self.migration_gates, restore_services=services, resolved=resolved)


def prepare_invocation(invocation, **context_inputs):
    """Default context builder without stored per-invocation state."""
    return InvocationContextBuilder().prepare(invocation, **context_inputs)
