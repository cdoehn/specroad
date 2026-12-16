"""Registry-owned read check and native representation writer."""
from dataclasses import replace
from .contracts import CommandProtocol, WorkContract, CommandUsageError
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .native_authoring import common_options, command as write_command
from .results import CommandResult, FailureKind, OperationFailure
from ..diagnostics import Diagnostic

_WRITE_OPTIONS = frozenset(('--code-root', '--actor-type', '--actor-id', '--request-id', '--dry-run',
    '--as-proposal', '--proposal-input', '--expected-model-root-sha256'))


def select_check(options):
    checking = options.get('--check', False)
    if checking and _WRITE_OPTIONS.intersection(options):
        raise CommandUsageError('Format check does not accept a write request')
    if not checking and not {'--actor-type', '--actor-id'} <= set(options):
        raise CommandUsageError('Format publication requires an explicit actor')
    return checking


def check(invocation):
    from ..authoring._inspection_snapshot import InspectionSnapshot
    from ..authoring.formatting import operations
    from ..query.show import _preflight
    from ..query._read_errors import read_failure, read_details
    from ..model.errors import ModelError
    from ..bundles.errors import BundleError
    from ..security import SafetyViolation
    project = None
    try:
        snapshot = InspectionSnapshot(invocation.resolved.project_root, None, include_plan_sources=True)
        _preflight(snapshot.source)
        project = dict(project_id=snapshot.model.configuration.project_id,
            project_root=str(snapshot.source.boundary.root))
        rows = operations(snapshot.model.configuration, snapshot.model.source_files)
        changed = [r['path'] for r in rows if r['expected_byte_sha256'] != r['target_byte_sha256']]
        snapshot.verify_current()
        _preflight(snapshot.source)
        payload = {'format_version': 'format-check-v1', 'files': rows,
            'changed_paths': changed, 'change_required': bool(changed),
            'project_writes_performed': False, 'approval_granted': False}
        if changed and invocation.options.get('--fail-on-change', False):
            return CommandResult.failed('format', FailureKind.POLICY, complete=True,
                result=payload, project=project, details=read_details(),
                diagnostics=(Diagnostic('CORE_POLICY', 'error', 'format',
                    'Current mutable JSON requires representation normalization.'),))
        return CommandResult('format', result=payload, project=project, details=read_details())
    except (ModelError, BundleError, OperationFailure, SafetyViolation, OSError) as error:
        return read_failure('format', error, project, read_details())


def command():
    options = tuple(replace(o, required=False) if o.flag in ('--actor-type', '--actor-id') else o
        for o in common_options())
    return CommandSpec('format', ('format',), CommandClass.NORMATIVE_WRITE,
        PreflightProfile.PROJECT_WRITE, EffectScope.NORMATIVE_TRANSACTION,
        requires_project=True, configuration_schema_required=True, handler=write_command,
        options=(*options, OptionSpec('--check')),
        protocol=CommandProtocol('native-authoring-command-v1',
            {'command_id': 'format', 'options': {'--actor-type': 'human', '--actor-id': 'author'}},
            handler_exit_codes=tuple(range(8)), diagnostic_codes=('CORE_USAGE', 'CORE_POLICY',
                'CORE_MODEL', 'CORE_ENVIRONMENT', 'CORE_CONFLICT', 'CORE_SECURITY'), lock_kind='writer',
            work=WorkContract('native_representation_normalization', ('complete_current_mutable_json', 'native_writer'))))


def check_contract(base):
    return replace(base, command_class=CommandClass.READ_ONLY,
        preflight_profile=PreflightProfile.PROJECT_READ, effect_scope=EffectScope.NONE,
        handler=check, options=tuple(o for o in base.options if o.flag not in _WRITE_OPTIONS),
        protocol=replace(base.protocol, result_schema='format-check-v1', lock_kind='none',
            example={'command_id': 'format', 'options': {'--check': True}},
            work=WorkContract('current_representation_check', ('complete_current_mutable_json',))))
