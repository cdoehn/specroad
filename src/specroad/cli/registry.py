"""Immutable command registry, binding and execution from one contract source."""

from dataclasses import replace
from types import MappingProxyType

from ._arguments import bind_arguments, bind_options, bind_values
from .options import check_global_contract
from .results import CommandResult, OperationFailure, normalize_result
from .contracts import (
    CommandClass, CommandExecutionError, CommandSpec, CommandUsageError,
    EffectScope, Invocation, OptionSpec, PreflightProfile,
)


class CommandRegistry:
    """An immutable validated set, with no unavailable command placeholders."""

    def __init__(self, commands: tuple[CommandSpec, ...]):
        by_id = {}
        routes = {}
        for command in commands:
            if not isinstance(command, CommandSpec) or command.command_id in by_id:
                raise CommandUsageError("Duplicate or invalid command declaration")
            check_global_contract(command)
            by_id[command.command_id] = command
            for route in (command.words, *command.aliases):
                if route in routes:
                    raise CommandUsageError("Duplicate command spelling")
                routes[route] = command
        self._commands = MappingProxyType(by_id)
        self._routes = MappingProxyType(routes)
        self._outbound = None
        if 'bundle.create' in by_id and any(o.flag == '--direction' for o in by_id['bundle.create'].options):
            from ._transport import outbound_contract
            self._outbound = outbound_contract(by_id['bundle.create'])
        self._return = None
        if self._outbound is not None:
            from ._transport_return import return_contract
            self._return = return_contract(by_id['bundle.create'])
        self._opening = {}
        from ._transport_opening import opening_contract
        for name in ('bundle.verify', 'bundle.extract'):
            if name in by_id and any(o.flag == '--runtime-workspace' for o in by_id[name].options):
                self._opening[name] = opening_contract(by_id[name])
        # Variants are registry-owned objects, just like transport contracts.
        # A fresh replace() during binding would break the identity guard.
        self._analyzer_project = {}
        for name in ('analyzer.run', 'analyzer.import', 'analyzer.show', 'analyzer.evaluate'):
            if name in by_id:
                command = by_id[name]
                example = command.protocol.example.as_dict()
                example['options'] = {**example.get('options', {}), '--project': 'project'}
                self._analyzer_project[name] = replace(command,
                    requires_project=True, configuration_schema_required=True,
                    preflight_profile=PreflightProfile.PROJECT_READ,
                    protocol=replace(command.protocol, example=example))
        self._plan_step = None
        if 'plan.context' in by_id and any(o.flag == '--step' for o in by_id['plan.context'].options):
            from .plan_context import step_contract
            self._plan_step = step_contract(by_id['plan.context'])
        self._validation_output = None
        if 'validate' in by_id and any(o.flag == '--cache-dir' for o in by_id['validate'].options):
            from .document_commands import validation_output_contract
            self._validation_output = validation_output_contract(by_id['validate'])
        self._plan_output = None
        if 'render' in by_id and any(o.flag == '--plan' for o in by_id['render'].options):
            from .document_commands import plan_output_contract
            self._plan_output = plan_output_contract(by_id['render'])
        self._format_check = None
        if 'format' in by_id:
            from .format_command import check_contract
            self._format_check = check_contract(by_id['format'])
        for command in self.commands:
            if command.protocol is not None:
                self.bind_request(command.protocol.example)

    def _bound_variant(self, command, options):
        if command.command_id == 'plan.context' and self._plan_step is not None:
            if '--step' in options:
                return self._plan_step
            if '--input' not in options:
                raise CommandUsageError('Select a planning request with --input or an entry with --step')
        if command.command_id == 'validate' and self._validation_output is not None:
            if '--cache-dir' in options and '--cache' not in options:
                raise CommandUsageError('Select a cache mode with --cache-dir')
            writing = options.get('--cache') == 'read-write'
            if writing and '--cache-dir' not in options:
                raise CommandUsageError('Writing the cache requires --cache-dir')
            if writing or '--status-file' in options:
                return self._validation_output
        if command.command_id == 'render' and self._plan_output is not None:
            if '--output-root' in options and '--output' not in options:
                raise CommandUsageError('An output root requires an output file')
            if '--output' in options:
                if '--plan' not in options:
                    raise CommandUsageError('A render output file requires a plan')
                return self._plan_output
        if command.command_id == 'format' and self._format_check is not None:
            from .format_command import select_check
            if select_check(options):
                return self._format_check
        if command.command_id in ('analyzer.request','analyzer.run') and '--analysis-id' in options:
            import re
            if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}', options['--analysis-id']) is None:
                raise CommandUsageError('Invalid analysis identity')
        if command.command_id == 'analyzer.run' and '--request' not in options:
            if '--analyzer' not in options:
                raise CommandUsageError('Analyzer selection or request required')
            return self._analyzer_project[command.command_id]
        if command.command_id in self._analyzer_project and '--project' in options:
            return self._analyzer_project[command.command_id]
        if command.command_id in self._opening:
            from ._transport_opening import opening_options
            if opening_options(options):
                return self._opening[command.command_id]
        if self._return is not None and command.command_id == 'bundle.create':
            from ._transport_return import return_options
            if return_options(options):
                return self._return
        if self._outbound is not None and command.command_id == 'bundle.create':
            from ._transport import outbound_options
            if outbound_options(options):
                return self._outbound
        return command

    def variants(self, command):
        if command.command_id == 'plan.context' and self._plan_step is not None:
            return (self._plan_step,)
        if command.command_id == 'validate' and self._validation_output is not None:
            return (self._validation_output,)
        if command.command_id == 'render' and self._plan_output is not None:
            return (self._plan_output,)
        if command.command_id == 'format' and self._format_check is not None:
            return (self._format_check,)
        if command.command_id in self._analyzer_project:
            return (self._analyzer_project[command.command_id],)
        if command.command_id in self._opening:
            return (self._opening[command.command_id],)
        return (self._outbound, self._return) if self._outbound is not None and command.command_id == 'bundle.create' else ()

    @property
    def commands(self) -> tuple[CommandSpec, ...]:
        return tuple(self._commands.values())

    def resolve(self, command_id: str) -> CommandSpec:
        try:
            return self._commands[command_id]
        except (KeyError, TypeError) as error:
            raise CommandUsageError("Command is not implemented") from error

    def resolve_selector(self, selector: str) -> CommandSpec:
        """Resolve an exact canonical ID or registered spelling, not a command line."""
        if not isinstance(selector, str) or not selector or "\0" in selector:
            raise CommandUsageError("Invalid command selector")
        matches = {cmd.command_id: cmd for cmd in self.commands
                   if selector == cmd.command_id or any(selector == " ".join(route)
                       for route in (cmd.words, *cmd.aliases))}
        if len(matches) != 1:
            raise CommandUsageError("Unknown or ambiguous command selector")
        return next(iter(matches.values()))

    def parse(self, arguments: list[str] | tuple[str, ...]) -> Invocation:
        if not isinstance(arguments, (list, tuple)) or not arguments or not all(isinstance(arg, str) and arg and "\0" not in arg for arg in arguments):
            raise CommandUsageError("Invalid argument vector")
        try:
            for item in arguments:
                item.encode('utf-8')
        except UnicodeError as error:
            raise CommandUsageError("Argument vector is not valid Unicode") from error
        help_command = self._commands.get("help")
        is_help = (help_command is not None and help_command.protocol is not None
                   and help_command.protocol.result_schema == "help-v1")
        if is_help and ("--help" in arguments or "-h" in arguments):
            from .help_topics import parse_help
            addressed = parse_help(self, help_command, tuple(arguments))
            if addressed is not None:
                return addressed
        candidates = []
        for route, command in self._routes.items():
            try:
                ordered = []
                positionals = () if is_help and command is help_command else command.positionals
                values, positions = bind_options(tuple(arguments), route, command.options, positionals, ordered=ordered)
            except CommandUsageError:
                continue
            candidates.append(Invocation(self._bound_variant(command, values), values, arguments=positions, option_order=tuple(ordered), raw_arguments=tuple(arguments)))
        if len(candidates) != 1:
            raise CommandUsageError("Unknown, invalid or ambiguous invocation")
        return candidates[0]

    def bind_request(self, request) -> Invocation:
        from .requests import CommandRequest
        if not isinstance(request, CommandRequest):
            raise CommandUsageError("A structured CommandRequest is required")
        command = self.resolve(request.command_id)
        values = bind_values(request.options, command.options)
        return Invocation(self._bound_variant(command, values), values,
                          arguments=bind_arguments(request.arguments, command.positionals))

    def invoke(self, arguments: list[str] | tuple[str, ...], **context_inputs) -> int:
        from .application import dispatch
        return dispatch(arguments, registry=self, **context_inputs)

    def execute(self, invocation: Invocation, **context_inputs) -> int:
        return self.execute_result(invocation, **context_inputs).exit_code

    def execute_result(self, invocation: Invocation, **context_inputs) -> CommandResult:
        """Public invocation API: resolve current inputs, never trust old context."""
        from .application import execute_request
        from .requests import CommandRequest
        self._require_registered(invocation)
        if invocation.raw_arguments:
            from .application import execute
            parsed = self.parse(invocation.raw_arguments)
            if (parsed.command is not invocation.command or parsed.options != invocation.options
                    or parsed.arguments != invocation.arguments or parsed.option_order != invocation.option_order):
                raise CommandUsageError("Invocation argument binding changed")
            return execute(invocation.raw_arguments, registry=self, **context_inputs).result
        request = CommandRequest(invocation.command.command_id, invocation.options, invocation.arguments)
        return execute_request(request, registry=self, **context_inputs).result

    def _require_registered(self, invocation):
        if (not isinstance(invocation, Invocation)
                or self._bound_variant(self.resolve(invocation.command.command_id), invocation.options)
                   is not invocation.command):
            raise CommandUsageError("Invocation is not bound to this registry")

    def _run_handler(self, invocation: Invocation) -> CommandResult:
        """Internal prepared-context seam; no alias-specific handler path."""
        self._require_registered(invocation)
        try:
            value = invocation.command.handler(replace(invocation, registry=self))
            result = normalize_result(value, invocation.command.command_id)
            result.verify_delivery()
            return result
        except (CommandUsageError, OperationFailure, OSError):
            raise
        except Exception as error:
            raise CommandExecutionError("Command handler failed") from error
