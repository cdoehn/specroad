"""Coverage and Release readiness over original bytes and native services."""
from datetime import datetime, timezone
from pathlib import Path
from ..model.errors import ModelError
from ..diagnostics import Diagnostic, assess_diagnostics
from .contracts import CommandProtocol, PositionalSpec, WorkContract
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .options import global_options
from .results import CommandResult, FailureKind, OperationFailure


class VerificationFiles:
    """Explicit independent roles; neither filenames nor the descriptor infer a build."""
    def __init__(self, invocation, *, original=False):
        from ..authoring.inputs import _read_input
        from ..storage.json_syntax import parse_json_object
        from ..security import ProjectBoundary
        options, cwd = invocation.options, invocation.resolved.working_directory
        if original:
            options = {name.replace('--original-', '--', 1): value
                       for name, value in options.items() if name.startswith('--original-')}
        self.observed = []
        self.inputs = self.roles = self.evaluation = None
        def read(path):
            raw = _read_input(path, cwd, None)
            if path != '-':
                self.observed.append((lambda: _read_input(path, cwd, None), raw))
            return raw
        self.external_runs = None
        if '--external-runs' in options:
            if options['--external-runs'] == '-':
                raise OperationFailure(FailureKind.USAGE, 'External runs require a re-readable file.')
            self.external_runs = read(options['--external-runs'])
        if '--evaluation' in options:
            from ..verification.evaluation import VerificationEvaluation
            self.evaluation = VerificationEvaluation(read(options['--evaluation']))
        if '--evaluation-inputs' in options:
            data = parse_json_object(read(options['--evaluation-inputs']))
            if (set(data) != {'format_version', 'root', 'roles'}
                    or data['format_version'] != 'verification-files-v1'
                    or type(data['root']) is not str or not data['root']
                    or type(data['roles']) is not dict
                    or any(v not in ('input', 'evidence', 'result', 'evaluation', 'selection_metadata')
                           for v in data['roles'].values())):
                raise ModelError('verification_files_invalid')
            boundary = ProjectBoundary((Path.cwd() if cwd is None else Path(cwd)) / data['root'])
            self.inputs, self.roles = {}, dict(data['roles'])
            for path in sorted(self.roles):
                raw = boundary.read_bytes(path)
                self.inputs[path] = raw
                self.observed.append((lambda p=path: boundary.read_bytes(p), raw))

    def arguments(self):
        return dict(evaluation=self.evaluation, inputs=self.inputs, input_roles=self.roles)

    def verify_current(self):
        from ..verification.read_input import VerificationReadBindingConflict
        for read, original in self.observed:
            if read() != original:
                raise VerificationReadBindingConflict('verification_read_bytes_changed')


def command(invocation):
    from ..security import SafetyViolation
    from ..bundles.errors import BundleError
    from ..query._read_errors import read_failure, read_details
    name = invocation.command.command_id
    project = None
    try:
        from ..authoring._inspection_snapshot import InspectionSnapshot
        from ..exchange._export_scope import native_scope_bindings
        from ..query.show import _preflight
        from ..verification.read_input import prepare_verification_read_input
        from ..verification.coverage import assess_verification_coverage
        from ..graph.scope_descriptors import ScopeDescriptor
        snapshot = InspectionSnapshot(invocation.resolved.project_root, None,
            include_archive_objects=True, include_plan_sources=True)
        _preflight(snapshot.source)
        model = snapshot.model
        project = dict(project_id=model.configuration.project_id,
            project_root=str(snapshot.source.boundary.root))
        files = VerificationFiles(invocation)
        bindings = native_scope_bindings(model)[3]
        release = (invocation.arguments['id'] if name == 'release.readiness'
                   else invocation.options.get('--release'))
        configuration = invocation.options.get('--configuration')
        now = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
        scope = None if release is None else ScopeDescriptor(dict(scope_version='scope-v1',
            scope_kind='release', selector={'release_id': release}, configuration_id=configuration,
            closure_profile='core-closure-v1', boundary_policy='closed'))
        if name == 'coverage':
            verification = prepare_verification_read_input(model, files.evaluation,
                configuration_id=configuration, inputs=files.inputs, input_roles=files.roles,
                evaluated_at=now, scope_descriptor=scope,
                scope_bindings=None if scope is None else bindings)
            payload = assess_verification_coverage(model, verification).data
            from ..authoring.relation_status import relation_status_report
            payload['relations'] = relation_status_report(model)
            diagnostics = tuple(Diagnostic(row.get('code', 'SRV176'), row.get('severity', 'error'),
                'verification', row.get('reason', 'Verification finding'),
                artifact_id=row.get('artifact_id')) for row in payload['diagnostics'])
            assessment = assess_diagnostics(diagnostics, complete=True,
                **{k: invocation.resolved.values[k] for k in ('fail_on', 'strict')})
            code = assessment.exit_code
        else:
            from ..planning.readiness import ReleaseReadinessContext, assess_release_readiness
            from ..qualification.project import project_validation_inputs
            qualified, _, gates, _ = project_validation_inputs(
                {**snapshot.raw, **snapshot.receipts.payloads},
                services=invocation.restore_services)
            if qualified._sources_sha256 != model._sources_sha256:
                raise ModelError('readiness_model_binding_mismatch')
            context = ReleaseReadinessContext(model, release, scope_bindings=bindings,
                evaluated_at=now, configuration_id=configuration,
                evaluation=files.evaluation, inputs=files.inputs, input_roles=files.roles,
                profile_provider=invocation.restore_services.release_profiles)
            reviews, verifier = (), None
            provider = invocation.restore_services.release_blockers
            if provider is not None:
                supplied = provider(model.snapshot(), context)
                if type(supplied) is not tuple or len(supplied) != 2:
                    raise ModelError('release_blocker_native_inputs_required')
                reviews, verifier = supplied
            readiness = assess_release_readiness(context, gates=gates,
                blocker_reviews=reviews, blocker_verifier=verifier,
                preview_profile=invocation.options.get('--preview-profile'),
                external_runs=files.external_runs, run_authority=invocation.restore_services.external_runs,
                explain=invocation.options.get('--explain', False))
            payload, code = readiness.data, readiness.exit_code
            # Keep the detached result through the final currentness checks.
            # Release the encoded report and input before freezing the CLI result.
            del readiness, context
            diagnostics = (() if code == 0 else (Diagnostic('CORE_MODEL', 'error', 'readiness',
                'The native Release gates do not establish readiness.'),))
        files.verify_current()
        snapshot.verify_current()
        _preflight(snapshot.source)
        if code:
            return CommandResult.failed(name, FailureKind(code), complete=True,
                result=payload, diagnostics=diagnostics, project=project, details=read_details())
        return CommandResult(name, result=payload, diagnostics=diagnostics,
            project=project, details=read_details())
    except (ModelError, BundleError, OperationFailure, SafetyViolation, OSError) as error:
        return read_failure(name, error, project, read_details())


def commands():
    from ..model._release_profiles import PROFILE_NAMES
    result = []
    for name in ('coverage', 'release.readiness'):
        release = name == 'release.readiness'
        result.append(CommandSpec(name, tuple(name.split('.')), CommandClass.READ_ONLY,
            PreflightProfile.PROJECT_READ, EffectScope.NONE, requires_project=True,
            configuration_schema_required=True, handler=command,
            positionals=(PositionalSpec('id'),) if release else (),
            options=(OptionSpec('--project', takes_value=True),
                OptionSpec('--configuration', takes_value=True),
                OptionSpec('--evaluation', takes_value=True), OptionSpec('--evaluation-inputs', takes_value=True),
                *((OptionSpec('--preview-profile', takes_value=True, choices=PROFILE_NAMES), OptionSpec('--explain'),
                   OptionSpec('--external-runs', takes_value=True))
                  if release else (OptionSpec('--release', takes_value=True), *global_options('--fail-on', '--strict'))),
                OptionSpec('--format', takes_value=True, choices=('pretty', 'json')),
                OptionSpec('--quiet'), OptionSpec('--no-color')),
            protocol=CommandProtocol('release-readiness-v2' if release else 'verification-coverage-v1',
                {'command_id': name, **({'arguments': {'id': 'SR-REL-' + '0' * 26}} if release else {})},
                handler_exit_codes=tuple(range(8)), diagnostic_codes=('CORE_USAGE', 'CORE_POLICY',
                    'CORE_MODEL', 'CORE_ENVIRONMENT', 'CORE_CONFLICT', 'CORE_SECURITY', 'SRV175', 'SRV176'),
                work=WorkContract('current_native_verification',
                    ('independent_scope', 'original_product_bytes', 'explicit_role_bindings')))))
    return tuple(result)
