"""Compact authoring CLI contracts and read-only code-reference observations."""
from .contracts import CommandProtocol, PositionalSpec, WorkContract
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .results import CommandResult, OperationFailure


def intent(invocation):
    from ..authoring.inputs import _read_input
    from ..storage.json_syntax import parse_json_object
    from ..changes.request_ids import AuthoringError
    from .native_authoring import _integer
    name = invocation.command.command_id
    options = invocation.options
    if name == 'change.batch':
        if '--source-map' in options and sum(options.get(key) == '-' for key in (
                '--input', '--source-map', '--proposal-input')) > 1:
            raise AuthoringError('single_stdin_required')
        document = parse_json_object(_read_input(options['--input'], invocation.resolved.working_directory, None))
        if set(document) != {'operations'}:
            raise AuthoringError('batch_operations_document_required')
        if '--source-map' in options:
            raw = _read_input(options['--source-map'], invocation.resolved.working_directory, None)
            document['source_map'] = parse_json_object(raw)
        return dict(command_id=name, **document)
    fields = dict(invocation.arguments)
    for flag in ('start-line', 'end-line', 'expected-revision'):
        if '--'+flag in options:
            fields[flag.replace('-', '_')] = _integer(options['--'+flag])
    for flag in ('git-commit', 'accept-file-sha256'):
        if '--'+flag in options:
            fields[flag.replace('-', '_')] = options['--'+flag]
    if '--link' in options:
        fields['links'] = list(options['--link'])
    return dict(command_id=name, **fields)


def compact_result(intent, result):
    audit = result['audit']
    proposal = result.get('proposal')
    plan = proposal['change_plan'] if proposal else None
    operations = plan['operations'] if plan else audit['operations']
    created = [op['artifact']['id'] for op in operations if op['op'] == 'create']
    aliases = {}
    if intent['command_id'] == 'change.batch':
        if 'source_map' in intent:
            from ..authoring.source_sections import SECTION
            targets = {entry['target']: key for key, entry in intent['source_map']['entries'].items()}
            allocated = {op['artifact']['provenance'][0]['extensions'][SECTION]['entry']: op['artifact']['id']
                         for op in operations if op['op'] == 'create'}
            aliases = {alias[1:]: allocated[key] for alias, key in targets.items()
                       if alias.startswith('@') and key in allocated}
        else:
            rows = (row for row in intent['operations'] if row['command_id'] == 'artifact.create')
            aliases = {row['as']:identity for row, identity in zip(rows, created) if 'as' in row}
    return dict(write_state=audit['write_state'], dry_run=audit['dry_run'], replayed=audit['replayed'],
                request_id=audit['request_id'], plan_sha256=plan['change_plan_sha256'] if plan else audit['plan_sha256'],
                operation_count=len(operations), aliases=aliases, created_artifacts=created,
                created_relations=[op['relation']['relation_id'] for op in operations if op['op'] == 'relation_add'],
                proposal_id=proposal['id'] if proposal else None, approval_granted=False,
                **({'source_map': result['source_map']} if 'source_map' in result else {}))


def check(invocation):
    from ..authoring.code_observation import summary
    from ..authoring.code_qualification import selected_checkout
    from ..bundles.errors import BundleError
    from ..model.errors import ModelError
    from ..query._read_errors import read_details, read_failure
    from ..query.show import _preflight
    from ..security import SafetyViolation
    from ..storage.project import ProjectSource
    project = None
    try:
        source = ProjectSource(invocation.resolved.project_root)
        project = dict(project_id=source.configuration.project_id, project_root=str(source.boundary.root))
        _preflight(source)
        payload = summary(source, invocation.arguments['target'], invocation.options.get('--git-commit'),
                          checkout=selected_checkout(invocation.restore_services))
        _preflight(source)
        return CommandResult('code-ref.check', result=payload, project=project, details=read_details())
    except (ModelError, BundleError, OperationFailure, SafetyViolation, OSError) as error:
        return read_failure('code-ref.check', error, project, read_details())


def commands():
    from .native_authoring import common_options, command
    from ..diagnostics.catalog import known_codes
    reference = 'SR-CODE-' + '0'*26
    git = OptionSpec('--git-commit', takes_value=True)
    lines = (OptionSpec('--start-line', takes_value=True), OptionSpec('--end-line', takes_value=True))
    definitions = (
        ('code-ref.capture', (PositionalSpec('path'),), (*lines, git, OptionSpec('--link', takes_value=True, repeatable=True)),
         {'path':'src/example.py'}, {}),
        ('code-ref.refresh', (PositionalSpec('target'),), (*lines, git, OptionSpec('--expected-revision', takes_value=True, required=True),
            OptionSpec('--accept-file-sha256', takes_value=True)), {'target':reference}, {'--expected-revision':'1'}),
        ('change.batch', (), (OptionSpec('--input', takes_value=True, required=True),
                              OptionSpec('--jobs', takes_value=True, positive_decimal=True),
                              OptionSpec('--source-map', takes_value=True)), {}, {'--input':'batch.json'}))
    specs = []
    for name, args, options, example_args, example_options in definitions:
        example = dict(command_id=name, arguments=example_args,
            options={'--actor-type':'human','--actor-id':'author', **example_options})
        protocol = CommandProtocol('native-authoring-command-v1', example, handler_exit_codes=tuple(range(8)),
            diagnostic_codes=('CORE_USAGE','CORE_POLICY','CORE_MODEL','CORE_ENVIRONMENT','CORE_CONFLICT','CORE_SECURITY'),
            lock_kind='writer', work=WorkContract('native_project_authoring',('complete_history_inventory','full_target_qualification','native_writer')))
        specs.append(CommandSpec(name, tuple(name.split('.')), CommandClass.NORMATIVE_WRITE, PreflightProfile.PROJECT_WRITE,
            EffectScope.NORMATIVE_TRANSACTION, handler=command, requires_project=True, configuration_schema_required=True,
            positionals=args, options=common_options()+options+(OptionSpec('--summary'),), protocol=protocol))
    specs.append(CommandSpec('code-ref.check', ('code-ref','check'), CommandClass.READ_ONLY, PreflightProfile.PROJECT_READ,
        EffectScope.NONE, requires_project=True, configuration_schema_required=True, handler=check,
        positionals=(PositionalSpec('target'),), options=(git, OptionSpec('--project',takes_value=True),
            OptionSpec('--format',takes_value=True,choices=('pretty','json')), OptionSpec('--quiet'), OptionSpec('--no-color')),
        protocol=CommandProtocol('code-ref-check-v1', dict(command_id='code-ref.check', arguments={'target':reference}),
            handler_exit_codes=tuple(range(8)), diagnostic_codes=('CORE_USAGE','CORE_POLICY','CORE_MODEL','CORE_ENVIRONMENT',
                'CORE_CONFLICT','CORE_SECURITY', *known_codes()), work=WorkContract('code_reference_check',('code_reference','source_bytes')))))
    return tuple(specs)
