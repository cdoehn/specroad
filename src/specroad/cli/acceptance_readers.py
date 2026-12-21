"""Public readers over the existing Baseline and relation-status services."""
from ..diagnostics import Diagnostic
from ..model.errors import ModelError
from .contracts import CommandProtocol, PositionalSpec, WorkContract
from .options import global_options
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .results import CommandResult, FailureKind, OperationFailure


_FILES = ('--evaluation', '--evaluation-inputs', '--original-evaluation', '--original-evaluation-inputs')


def _explanation_inputs(invocation):
    from .verification_reads import VerificationFiles
    options = invocation.options
    if not options.get('--explain'):
        if any(name in options for name in (*_FILES, '--configuration')):
            raise OperationFailure(FailureKind.USAGE, 'Evaluation options require --explain.')
        return {}, ()
    if (('--evaluation-inputs' in options and '--evaluation' not in options)
            or ('--original-evaluation-inputs' in options and '--original-evaluation' not in options)
            or ('--original-evaluation' in options and '--evaluation' not in options)
            or sum(options.get(name) == '-' for name in _FILES) > 1):
        raise OperationFailure(FailureKind.USAGE, 'Pair each input set with its evaluation and use stdin once.')
    current = VerificationFiles(invocation)
    original = VerificationFiles(invocation, original=True)
    return dict(explain=True, configuration_id=options.get('--configuration'),
                evaluation=current.arguments(), original_evaluation=original.arguments()), (current, original)


def command(invocation):
    from ..bundles.errors import BundleError
    from ..query._read_errors import read_details, read_failure
    from ..security import SafetyViolation
    name = invocation.command.command_id
    project = None
    try:
        from ..storage.project import ProjectSource
        from ..query.show import _preflight
        source = ProjectSource(invocation.resolved.project_root)
        _preflight(source)
        project = dict(project_id=source.configuration.project_id,
                       project_root=str(source.boundary.root))
        if name == 'relation.status':
            from ..authoring._inspection_snapshot import InspectionSnapshot
            from ..authoring.relation_status import relation_status_report
            kwargs, files = _explanation_inputs(invocation)
            if '--review-set' in invocation.options:
                from ..authoring.project_sources import AuthoringSources
                if invocation.arguments.get('id') is not None or kwargs:
                    raise OperationFailure(FailureKind.USAGE, 'Use --review-set alone with explicit relation IDs.')
                # The writer also binds historical reservations and force provenance.
                snapshot = AuthoringSources(source.boundary.root, services=invocation.restore_services)
                kwargs['review_ids'] = invocation.options['--review-set']
            else:
                snapshot = InspectionSnapshot(source.boundary.root, None, include_plan_sources=True)
            observed = relation_status_report(snapshot.model, invocation.arguments.get('id'),
                fail_on=invocation.resolved.values['fail_on'],
                strict=invocation.resolved.values['strict'], **kwargs)
            for inputs in files:
                inputs.verify_current()
            snapshot.verify_current()
            code = observed['exit_code']
        elif name == 'baseline.compare':
            from ..query.comparison_sources import ComparisonSourceSnapshot, compare_sources
            before = ComparisonSourceSnapshot(source.boundary.root, kind='baseline',
                reference=invocation.arguments['id'], expected_project_id=source.configuration.project_id)
            reference = invocation.arguments['other']
            after = ComparisonSourceSnapshot(source.boundary.root,
                kind='local' if reference is None else 'baseline', reference=reference,
                expected_project_id=source.configuration.project_id)
            compared = compare_sources(before, after,
                before_configuration_id=invocation.options.get('--configuration'),
                after_configuration_id=invocation.options.get('--configuration'))
            before.verify_before_result()
            after.verify_before_result()
            observed = compared.data
            code = int(invocation.options.get('--fail-on-change', False) and observed['changed'])
        else:
            from ..archive._baseline_view import show_baseline_snapshot
            from ..model.paths import artifact_path
            path = artifact_path('baseline', invocation.arguments['id'], source.configuration.id_prefix)
            from ..authoring._inspection_snapshot import InspectionSnapshot
            snapshot = InspectionSnapshot(source.boundary.root, None,
                include_archive_objects=True, include_plan_sources=True)
            raw = source.read_normative(path)
            observed = show_baseline_snapshot(source.boundary, raw)
            snapshot.verify_current()
            if source.read_normative(path) != raw:
                from ..authoring._inspection_snapshot import InspectionChanged
                raise InspectionChanged('baseline_record_changed')
            code = 0 if observed['integrity']['snapshot_integrity_verified'] else 3
        source.check_current()
        _preflight(source)
        payload = {'format_version': 'acceptance-read-v1', 'command_id': name, 'observation': observed}
        if code:
            return CommandResult.failed(name, FailureKind(code), complete=True,
                result=payload, project=project, details=read_details(),
                diagnostics=(Diagnostic('CORE_' + FailureKind(code).name, 'error', 'read',
                    'The complete native observation did not meet the requested policy.'),))
        return CommandResult(name, result=payload, project=project, details=read_details())
    except (BundleError, ModelError, SafetyViolation, OperationFailure, OSError) as error:
        return read_failure(name, error, project, read_details())


def commands():
    result = []
    for name in ('relation.status', 'baseline.show', 'baseline.verify', 'baseline.compare'):
        optional = name == 'relation.status'
        arguments = {} if optional else {'id': 'SR-BASE-' + '0' * 26}
        if name == 'baseline.compare':
            arguments['other'] = 'SR-BASE-' + '0' * 25 + '1'
        extra = ((*global_options('--fail-on', '--strict'), OptionSpec('--explain'),
                  OptionSpec('--review-set', takes_value=True, repeatable=True, excludes=('--explain',)),
                  *(OptionSpec(key, takes_value=True) for key in ('--configuration', *_FILES))) if optional else
                 (OptionSpec('--configuration', takes_value=True),
                  OptionSpec('--fail-on-change')) if name == 'baseline.compare' else ())
        result.append(CommandSpec(name, tuple(name.split('.')), CommandClass.READ_ONLY,
            PreflightProfile.PROJECT_READ, EffectScope.NONE, requires_project=True,
            configuration_schema_required=True, handler=command,
            positionals=(PositionalSpec('id', required=not optional),
                *((PositionalSpec('other'),) if name == 'baseline.compare' else ())),
            options=(*extra, OptionSpec('--project', takes_value=True),
                OptionSpec('--format', takes_value=True, choices=('pretty', 'json')),
                OptionSpec('--quiet'), OptionSpec('--no-color')),
            protocol=CommandProtocol('acceptance-read-v1', {'command_id': name, 'arguments': arguments},
                handler_exit_codes=(0, 1, 2, 3, 4, 5, 6, 7),
                diagnostic_codes=('CORE_USAGE', 'CORE_POLICY', 'CORE_MODEL', 'CORE_ENVIRONMENT',
                    'CORE_CONFLICT', 'CORE_SECURITY', 'SRV001', 'SRV002'),
                work=WorkContract('native_bound_read', ('current_project_inputs', 'native_integrity_checks')))))
    return tuple(result)
