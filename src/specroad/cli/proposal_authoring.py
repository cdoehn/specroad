"""Registered raw authoring and original-history inspection for Proposals."""
from pathlib import Path
from ..diagnostics import Diagnostic
from ..model.errors import ModelError
from .contracts import CommandProtocol, PositionalSpec, WorkContract
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .results import CommandResult, FailureKind, OperationFailure


def command(invocation):
    from ..bundles.errors import BundleError
    from ..security import SafetyViolation
    from ..authoring.inputs import _read_input
    from ..storage.json_syntax import parse_json_array, parse_json_object
    from ..proposals.command_authoring import author
    from .native_authoring import _integer
    name, options, args = invocation.command.command_id, invocation.options, invocation.arguments
    cwd = invocation.resolved.working_directory
    intent = {'command_id': name}
    try:
        if name == 'proposal.create':
            intent.update(title=options['--title'], rationale=options['--rationale'])
            for flag, key in (('--base-scope', 'base_scope'), ('--model-provenance', 'model_provenance')):
                if flag in options:
                    intent[key] = parse_json_object(_read_input(options[flag], cwd, None))
            if 'base_scope' in intent:
                from ..proposals.scope import require_proposal_scope
                try:
                    require_proposal_scope(intent['base_scope'], exit_code=2)
                except ModelError as error:
                    raise OperationFailure(FailureKind.USAGE, error.reason) from error
        else:
            intent.update(operand=args['proposal'], working_directory=str(cwd),
                expected_revision=_integer(options['--expected-revision']))
            if intent['expected_revision'] < 1:
                raise OperationFailure(FailureKind.USAGE, 'Positive revision required')
            if 'change_id' in args:
                intent['change_id'] = args['change_id']
            if '--position' in options:
                intent['position'] = _integer(options['--position'])
            if name == 'proposal.change.add-batch':
                intent['operations'] = parse_json_array(_read_input(options['--input'], cwd, None))
            if '--operation' in options:
                intent['operation'] = parse_json_object(_read_input(options['--operation'], cwd, None))
        common = dict(actor={'actor_type': options['--actor-type'], 'actor_id': options['--actor-id']},
            request_id=options.get('--request-id'), dry_run=options.get('--dry-run', False),
            authority=invocation.publication_authority, services=invocation.restore_services)
        if options.get('--force', False):
            from ..authoring.force_native import author_force
            from .force_domain_result import result
            outcome = author_force(invocation.resolved.project_root, intent, **common,
                force=True, force_reason=options.get('--force-reason'),
                _fail_on_change=options.get('--fail-on-change', False))
            return result(name, outcome)
        value = author(invocation.resolved.project_root, intent, **common)
        if options.get('--dry-run', False) and options.get('--fail-on-change', False) and not value['outcome'].get('no_change', False):
            return CommandResult.failed(name, FailureKind.POLICY, complete=True, result=value,
                diagnostics=(Diagnostic('CORE_POLICY','error','proposal','The dry run would change the project.'),))
        return CommandResult(name, result=value)
    except (ModelError, BundleError, SafetyViolation, OSError) as error:
        code = 7 if isinstance(error, SafetyViolation) else 5 if isinstance(error, OSError) else getattr(error, 'exit_code', 3)
        details = {'authoring_attempt': getattr(error, 'authoring_attempt', None)}
        pointer = getattr(error, 'pointer', '')
        if name == 'proposal.change.add-batch' and pointer:
            details['pointer'] = pointer
            first = pointer.removeprefix('/').split('/', 1)[0]
            if first.isdecimal():
                details['operation_index'] = int(first)
        raise OperationFailure(FailureKind(code), getattr(error, 'reason', 'Proposal authoring failed'),
                               details=details) from error


def show(invocation):
    from ..bundles.errors import BundleError
    from ..security import SafetyViolation
    from ..authoring._inspection_snapshot import InspectionSnapshot
    from ..proposals._validation_input import ProposalInput
    from ..proposals._review_checks import _initial_inputs
    from ..proposals.history import assess_proposal
    from ..query.show import _preflight
    from ..query._read_errors import read_failure, read_details
    project = None
    try:
        snapshot = InspectionSnapshot(invocation.resolved.project_root, None,
            include_archive_objects=True, include_plan_sources=True)
        _preflight(snapshot.source)
        project = dict(project_id=snapshot.model.configuration.project_id,
            project_root=str(snapshot.source.boundary.root))
        supplied = ProposalInput(snapshot.source, invocation.arguments['proposal'],
            invocation.resolved.working_directory)
        original = supplied.original()
        inputs = _initial_inputs(snapshot.model, original, invocation.restore_services)
        observed = assess_proposal(original, inputs, snapshot.model, services=invocation.restore_services)
        supplied.verify_current()
        snapshot.verify_current()
        _preflight(snapshot.source)
        return CommandResult('proposal.show', result=dict(format_version='proposal-show-v1',
            proposal=original.data, history=observed, approval_granted=False, write_authorized=False),
            project=project, details=read_details())
    except (ModelError, BundleError, OperationFailure, SafetyViolation, OSError) as error:
        return read_failure('proposal.show', error, project, read_details())


def commands():
    from ..model.authoring_command_ids import PROPOSAL_COMMANDS as COMMANDS
    rows = []
    common = (OptionSpec('--project', takes_value=True),
        OptionSpec('--format', takes_value=True, choices=('pretty', 'json')),
        OptionSpec('--quiet'), OptionSpec('--no-color'))
    for name in COMMANDS:
        create = name == 'proposal.create'
        action = name.split('.')[-1]
        args = {} if create else {'proposal': 'SR-PROP-' + '0' * 26}
        positionals = () if create else (PositionalSpec('proposal'),)
        options = [*common, OptionSpec('--actor-type', takes_value=True, required=True, choices=('human', 'ai', 'ci')),
            OptionSpec('--actor-id', takes_value=True, required=True), OptionSpec('--request-id', takes_value=True), OptionSpec('--dry-run'), OptionSpec('--fail-on-change')]
        example = {'--actor-type': 'human', '--actor-id': 'author'}
        if create:
            options += [OptionSpec('--title', takes_value=True, required=True),
                OptionSpec('--rationale', takes_value=True, required=True),
                OptionSpec('--base-scope', takes_value=True), OptionSpec('--model-provenance', takes_value=True)]
            example.update({'--title': 'Explicit proposal', '--rationale': 'Requested change'})
        else:
            options += [OptionSpec('--expected-revision', takes_value=True, required=True)]
            example['--expected-revision'] = '1'
            if action not in ('add', 'add-batch'):
                positionals += (PositionalSpec('change_id'),)
                args['change_id'] = 'CHG-' + '0' * 26
            if action == 'add-batch':
                options.append(OptionSpec('--input', takes_value=True, required=True))
                example['--input'] = 'operations.json'
            if action in ('add', 'update'):
                options += [OptionSpec('--operation', takes_value=True, required=True)]
                example['--operation'] = 'operation.json'
            if action in ('add', 'move'):
                options += [OptionSpec('--position', takes_value=True, required=action == 'move')]
                if action == 'move': example['--position'] = '0'
        rows.append(CommandSpec(name, tuple(name.split('.')), CommandClass.NORMATIVE_WRITE,
            PreflightProfile.PROJECT_WRITE, EffectScope.NORMATIVE_TRANSACTION,
            requires_project=True, configuration_schema_required=True, handler=command,
            positionals=positionals, options=tuple(options), protocol=CommandProtocol('proposal-authoring-v1',
                {'command_id': name, 'arguments': args, 'options': example},
                handler_exit_codes=tuple(range(8)), diagnostic_codes=('CORE_USAGE', 'CORE_POLICY', 'CORE_MODEL',
                    'CORE_ENVIRONMENT', 'CORE_CONFLICT', 'CORE_SECURITY'), lock_kind='writer',
                work=WorkContract('native_proposal_authoring', ('original_contexts', 'native_ordered_plan', 'guarded_writer')))))
    rows.append(CommandSpec('proposal.show', ('proposal', 'show'), CommandClass.READ_ONLY,
        PreflightProfile.PROJECT_READ, EffectScope.NONE, requires_project=True,
        configuration_schema_required=True, handler=show, positionals=(PositionalSpec('proposal'),),
        options=common, protocol=CommandProtocol('proposal-show-v1', {'command_id': 'proposal.show',
            'arguments': {'proposal': 'SR-PROP-' + '0' * 26}}, handler_exit_codes=tuple(range(8)),
            diagnostic_codes=('CORE_USAGE', 'CORE_POLICY', 'CORE_MODEL', 'CORE_ENVIRONMENT', 'CORE_CONFLICT', 'CORE_SECURITY'),
            work=WorkContract('native_proposal_history', ('original_contexts', 'current_host_verifier')))))
    return tuple(rows)
