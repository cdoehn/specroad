"""Explicit raw import inputs; no candidate reports or paths grant authority."""
from pathlib import Path
from hashlib import sha256
from .contracts import CommandSpec, CommandClass, PreflightProfile, EffectScope, CommandProtocol, WorkContract
from .parameters import OptionSpec, PositionalSpec
from .results import CommandResult, FailureKind, OperationFailure
from ..diagnostics import Diagnostic


class _Input:
    def __init__(self, path, cwd):
        from ..security import ProjectBoundary
        from ..changes.request_ids import AuthoringError
        if path == '-':
            raise AuthoringError('import_requires_recheckable_input_file', exit_code=2)
        target = Path(path)
        if not target.is_absolute():
            target = Path.cwd().joinpath(target) if cwd is None else Path(cwd).joinpath(target)
        self.boundary = ProjectBoundary(target.parent)
        self.name = target.name
        self.raw = self.boundary.read_bytes(self.name)

    def check(self):
        from ..changes.request_ids import AuthoringError
        if self.boundary.read_bytes(self.name) != self.raw:
            raise AuthoringError('raw_import_input_changed', exit_code=6)


def command(invocation):
    from ..authoring.project_sources import AuthoringSources
    from ..exchange.raw_execution import prepared, execute
    from ..model.errors import ModelError
    from ..bundles.errors import BundleError
    from ..security import SafetyViolation
    from ..qualification.project import validate_project
    options, name = invocation.options, invocation.command.command_id
    try:
        cwd = invocation.resolved.working_directory
        source = _Input(invocation.arguments['input'], cwd)
        metadata = _Input(options['--metadata'], cwd)
        saved = _Input(options['--plan'], cwd) if name == 'import.apply' else None
        proposal = _Input(options['--proposal-input'], cwd) if '--proposal-input' in options else None
        from ..storage.json_syntax import parse_json_object
        proposal_fields = None if proposal is None else parse_json_object(proposal.raw)
        def guard():
            for item in (source, metadata, saved, proposal):
                if item is not None:
                    item.check()
        root = invocation.resolved.project_root
        if name == 'import.plan':
            sources = AuthoringSources(root)
            validate_project({**sources.snapshot.raw, **sources.receipts.payloads}, services=invocation.restore_services)
            report, _ = prepared(sources, source.raw, invocation.arguments['import_format'], metadata.raw,
                guard=guard, services=invocation.restore_services, strict=options.get('--strict', False))
            value = dict(format_version='raw-import-command-v1', plan=report.data, plan_sha256=report.sha256,
                project_writes_performed=False, approval_granted=False)
            if not report.plan_valid:
                return CommandResult.failed(name, FailureKind.MODEL, complete=True, result=value,
                    diagnostics=(Diagnostic('CORE_MODEL', 'error', 'import', 'Import target is not valid.'),))
            changed = report.data['change_plan']['base']['model_root_sha256'] != report.data['target_model_root_sha256']
            if changed and options.get('--fail-on-change', False):
                return CommandResult.failed(name, FailureKind.POLICY, complete=True, result=value,
                    diagnostics=(Diagnostic('CORE_POLICY', 'error', 'import', 'Import would change the project.'),))
        else:
            function = execute
            extra = {}
            if options.get('--force', False):
                from ..exchange.raw_execution import execute_force
                function = execute_force
                extra['force_reason'] = options.get('--force-reason')
                extra['_fail_on_change'] = options.get('--fail-on-change', False)
            value = function(root, source.raw, invocation.arguments['import_format'], metadata.raw, saved.raw,
                expected_plan_sha256=options['--expected-plan-sha256'],
                actor=dict(actor_type=options['--actor-type'], actor_id=options['--actor-id']),
                request_id=options.get('--request-id'), guard=guard,
                dry_run=options.get('--dry-run', False), authority=invocation.publication_authority,
                services=invocation.restore_services, strict=options.get('--strict', False),
                as_proposal=options.get('--as-proposal', False), proposal_fields=proposal_fields, **extra)
            if options.get('--force', False):
                from .force_domain_result import result
                return result(name, value)
        if (name == 'import.apply' and options.get('--dry-run', False)
                and options.get('--fail-on-change', False)
                and value['outcome'].get('would_change', not value['outcome'].get('no_change', False))):
            return CommandResult.failed(name, FailureKind.POLICY, complete=True, result=value,
                diagnostics=(Diagnostic('CORE_POLICY', 'error', 'import', 'Import would change the project.'),))
        return CommandResult(name, result=value)
    except (ModelError, BundleError, SafetyViolation, OSError) as error:
        if 'guard' in locals():
            try:
                guard()
            except (ModelError, BundleError, SafetyViolation, OSError) as changed:
                error = changed
        code = 7 if isinstance(error, SafetyViolation) else 5 if isinstance(error, OSError) else getattr(error, 'exit_code', 3)
        raise OperationFailure(FailureKind(code), getattr(error, 'reason', 'Import input failed'),
            details={'diagnostic': error.diagnostic() if isinstance(error, ModelError) else {},
                     'authoring_attempt': getattr(error, 'authoring_attempt', None)}) from error


def commands():
    result = []
    for phase in ('plan', 'apply'):
        write = phase == 'apply'; name = 'import.' + phase
        options = [OptionSpec('--metadata', takes_value=True, required=True),
            OptionSpec('--project', takes_value=True), OptionSpec('--strict'),
            OptionSpec('--format', takes_value=True, choices=('pretty', 'json')), OptionSpec('--no-color'), OptionSpec('--quiet')]
        example = {'--metadata': 'import-request.json', '--format': 'json'}
        if write:
            options.extend((OptionSpec('--plan', takes_value=True, required=True),
                OptionSpec('--expected-plan-sha256', takes_value=True, required=True),
                OptionSpec('--actor-type', takes_value=True, required=True, choices=('human', 'ai', 'ci', 'tool')),
                OptionSpec('--actor-id', takes_value=True, required=True), OptionSpec('--request-id', takes_value=True),
                OptionSpec('--dry-run'), OptionSpec('--fail-on-change'), OptionSpec('--as-proposal'), OptionSpec('--proposal-input', takes_value=True)))
            example.update({'--plan': 'import-plan.json', '--expected-plan-sha256': '0'*64,
                '--actor-type': 'human', '--actor-id': 'author', '--dry-run': True})
        else:
            options.append(OptionSpec('--fail-on-change'))
        result.append(CommandSpec(name, ('import', phase),
            CommandClass.NORMATIVE_WRITE if write else CommandClass.PLAN_OUTPUT,
            PreflightProfile.PROJECT_WRITE if write else PreflightProfile.PROJECT_READ,
            EffectScope.NORMATIVE_TRANSACTION if write else EffectScope.EXTERNAL_OUTPUT,
            handler=command, requires_project=True, configuration_schema_required=True,
            positionals=(PositionalSpec('import_format', choices=('csv', 'ndjson', 'reqif', 'reqifz')), PositionalSpec('input')),
            options=tuple(options), protocol=CommandProtocol('raw-import-execution-v1' if write else 'raw-import-command-v1',
                {'command_id': name, 'arguments': {'import_format': 'csv', 'input': 'source.csv'}, 'options': example},
                handler_exit_codes=tuple(range(8)), diagnostic_codes=('CORE_USAGE', 'CORE_POLICY', 'CORE_MODEL',
                    'CORE_ENVIRONMENT', 'CORE_CONFLICT', 'CORE_SECURITY'), lock_kind='writer' if write else 'none',
                work=WorkContract('native_raw_import', ('actual_source_bytes', 'complete_native_target', 'current_inputs')))))
    return tuple(result)
