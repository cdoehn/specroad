"""Machine command contracts and effects, never help text or presentation."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from specroad.cli.application import dispatch_result, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.contracts import CommandProtocol, PositionalSpec
from specroad.cli.registry import (CommandClass, CommandRegistry, CommandSpec,
    CommandUsageError, EffectScope, OptionSpec, PreflightProfile)
from specroad.cli.requests import CommandRequest
from specroad.cli.results import CommandResult
from specroad.cli.self_description import describe_command
from support import run_cli


def described_fixture(handler):
    return CommandSpec('fixture.action', ('fixture', 'action'), CommandClass.GENERATED_OUTPUT,
        PreflightProfile.INPUT_READ, EffectScope.EXTERNAL_OUTPUT, handler=handler,
        options=(OptionSpec('--mode', takes_value=True, required=True, choices=('a', 'b')),
                 OptionSpec('--left', excludes=('--right',)), OptionSpec('--right'),
                 OptionSpec('--select', takes_value=True, repeatable=True)),
        positionals=(PositionalSpec('name'), PositionalSpec('detail', required=False)),
        protocol=CommandProtocol('fixture-result-v1', {
            'command_id': 'fixture.action', 'arguments': {'name': 'sample'},
            'options': {'--mode': 'a'}}))


NATIVE_WRITERS = ('code-ref.capture', 'code-ref.refresh', 'change.batch', 'format', 'proposal.create', 'proposal.change.add', 'proposal.change.add-batch', 'proposal.change.update', 'proposal.change.remove', 'proposal.change.move', 'import.apply', 'artifact.create', 'artifact.update', 'lifecycle.transition', 'relation.add', 'relation.remove', 'view.create', 'document.create', 'section.add', 'section.move', 'section.remove', 'block.add', 'block.update', 'block.remove', 'baseline.create', 'relation.review', 'evidence.record', 'evidence.import', 'change.apply', 'plan.create', 'plan.update', 'plan.remove', 'plan.entry.add', 'plan.entry.update', 'plan.entry.move', 'plan.entry.remove', 'plan.entry.check', 'plan.entry.uncheck', 'plan.rebind')


class DescriptionWorkTests(unittest.TestCase):
    def test_each_published_example_runs_the_actual_command(self):
        registry = builtin_registry()
        for command in registry.commands:
            document = describe_command(registry, command.command_id)
            for request in document['examples']:
                with self.subTest(command=command.command_id):
                    with tempfile.TemporaryDirectory() as tmp:
                        from support.inspection import command_example_inputs, command_example_context
                        from support.analyzer_cli import assert_example_outcome
                        with command_example_inputs(Path(tmp), command) as bound_request:
                            result = execute_request(bound_request, registry=registry, cwd=Path(tmp),
                                context_builder=command_example_context(command)).result
                    assert_example_outcome(command, result)
                    self.assertEqual(result.command, command.command_id)
                    input_only = command.command_id in ('migrate.plan', 'migrate.apply', 'migrate.verify', 'merge.apply')
                    if command.command_id in (*NATIVE_WRITERS, 'import.plan', 'proposal.review.start', 'proposal.review', 'proposal.apply', 'analyzer.request'):
                        # These handlers return their operation
                        # result; the outer envelope only binds the selected root.
                        self.assertEqual(dict(result.project), {
                            'project_root': str(Path(bound_request.get('options', {}).get('--project', tmp))),
                            'project_id': None, 'model_root_sha256': None})
                    elif command.requires_project and not input_only:
                        self.assertEqual(result.project['project_root'], str(Path(tmp)))
                        self.assertEqual(result.project['project_id'], 'sample')
                    elif input_only:
                        self.assertEqual(dict(result.project), {
                            'project_root': bound_request['options']['--project'],
                            'project_id': None, 'model_root_sha256': None})
                    else:
                        self.assertIsNone(result.project)

    def test_cli_and_structured_description_are_same_contract(self):
        cli = dispatch_result(['command', 'describe', 'version', '--format', 'json'])
        data = execute_request({'command_id': 'command.describe',
            'arguments': {'command': 'version'}, 'options': {'--format': 'json'}}).result
        self.assertEqual(cli.exit_code, 0)
        self.assertEqual(cli.as_dict(), data.as_dict())
        self.assertEqual(cli.result['stdout']['json_envelope_version'], '2.1.0')

    def test_unknown_commands_are_not_success_placeholders(self):
        for target in ('init.unavailable', 'retire', 'schema.unavailable', 'work.unavailable', 'not-registered'):
            self.assertEqual(dispatch_result(['command', 'describe', target]).exit_code, 2)

    def test_missing_extra_and_unknown_input_is_rejected(self):
        for argv in (['command', 'describe'], ['command', 'describe', 'version', 'extra'],
                     ['command', 'describe', 'version', '--unknown'],
                     ['command', 'describe', 'version', '--format', 'sarif']):
            self.assertEqual(dispatch_result(argv).exit_code, 2)

    def test_describing_writer_cannot_execute_or_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'produced'
            def handler(invocation):
                target.write_bytes(b'actual effect')
                return CommandResult(invocation.command.command_id, result={'created': True})
            command = described_fixture(handler)
            registry = CommandRegistry((*builtin_registry().commands, command))
            result = dispatch_result(['command', 'describe', command.command_id], registry=registry)
            self.assertEqual(result.exit_code, 0)
            self.assertFalse(target.exists())
            document = result.as_dict()['result']
            self.assertEqual(document['write_effects']['scope'], 'external_output')
            self.assertEqual(execute_request(document['examples'][0], registry=registry).result.exit_code, 0)
            self.assertEqual(target.read_bytes(), b'actual effect')

    def test_request_schema_constraints_match_rejections_before_effects(self):
        calls = []; command = described_fixture(lambda i: calls.append(i) or 0)
        registry = CommandRegistry((command,))
        document = describe_command(registry, command.command_id)
        schema = document['request_schema']
        self.assertEqual(set(schema['required']), {'command_id', 'options', 'arguments'})
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(schema['properties']['options']['required'], ['--mode'])
        self.assertEqual(schema['properties']['options']['properties']['--select']['type'], 'array')
        self.assertEqual(document['mutually_exclusive'], [['--left', '--right']])
        for options in ({}, {'--mode': 'invalid'}, {'--mode': 'a', '--left': True, '--right': True},
                        {'--mode': 'a', '--select': 'x'}):
            self.assertEqual(execute_request({'command_id': command.command_id,
                'arguments': {'name': 'sample'}, 'options': options}, registry=registry).result.exit_code, 2)
        self.assertEqual(calls, [])

    def test_invalid_examples_are_rejected_at_registration_without_execution(self):
        calls = []; command = described_fixture(lambda i: calls.append(i) or 0)
        bad = replace(command, protocol=CommandProtocol('fixture-result-v1', {'command_id': command.command_id}))
        with self.assertRaises(CommandUsageError):
            CommandRegistry((bad,))
        self.assertEqual(calls, [])

    def test_argument_mapping_is_frozen_and_preserved_in_invocation_api(self):
        arguments = {'command': 'version'}
        request = CommandRequest('command.describe', arguments=arguments)
        arguments['command'] = 'unavailable'
        with self.assertRaises(TypeError):
            request.arguments['command'] = 'help'
        registry = builtin_registry(); invocation = registry.bind_request(request)
        self.assertEqual(registry.execute_result(invocation).result['command_id'], 'version')
        self.assertEqual(request.as_dict()['arguments'], {'command': 'version'})

    def test_infix_options_and_optional_positionals_share_binding(self):
        seen = []; command = described_fixture(lambda i: seen.append(dict(i.arguments)) or 0)
        registry = CommandRegistry((command,))
        cli = dispatch_result(['fixture', '--mode=a', 'action', 'sample', '--select=x', 'detail'], registry=registry)
        data = execute_request({'command_id': command.command_id,
            'arguments': {'name': 'sample', 'detail': 'detail'},
            'options': {'--mode': 'a', '--select': ['x']}}, registry=registry).result
        self.assertEqual([cli.exit_code, data.exit_code], [0, 0])
        self.assertEqual(seen, [{'name': 'sample', 'detail': 'detail'}] * 2)

    def test_invalid_positional_contracts_are_rejected(self):
        command = described_fixture(lambda i: 0)
        for positions in ((PositionalSpec('name'), PositionalSpec('name')),
                          (PositionalSpec('optional', required=False), PositionalSpec('required')),
                          ('name',)):
            with self.assertRaises(CommandUsageError):
                replace(command, positionals=positions)
        for kwargs in ({'name': 'bad-name'}, {'name': 'x', 'required': 1},
                       {'name': 'x', 'choices': ('a', 'a')}):
            with self.assertRaises(CommandUsageError):
                PositionalSpec(**kwargs)

    def test_invalid_structured_arguments_do_not_execute_handler(self):
        calls = []; command = described_fixture(lambda i: calls.append(i) or 0)
        registry = CommandRegistry((command,))
        for arguments in (None, [], {'unknown': 'x'}, {'name': ''}, {'name': True},
                          {'name': 1}, {'name': ['x']}, {'name': '\ud800'},
                          {'name': 'x\0y'}, {'detail': 'gap'}):
            self.assertEqual(execute_request({'command_id': command.command_id,
                'arguments': arguments, 'options': {'--mode': 'a'}}, registry=registry).result.exit_code, 2)
        self.assertEqual(calls, [])

    def test_real_cli_delivers_parsable_description_in_fresh_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_cli(['command', 'describe', 'command.describe', '--format', 'json'], tmp, capture=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)['result']
            self.assertEqual(payload['command_id'], 'command.describe')
            self.assertEqual(payload['parameters'][0]['name'], 'command')
            self.assertEqual(execute_request(payload['examples'][0]).result.exit_code, 0)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_project_metadata_is_not_read_or_repaired(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); config = root / 'specroad.json'; config.write_bytes(b'broken metadata')
            result = dispatch_result(['command', 'describe', 'version'], cwd=root)
            self.assertEqual(result.exit_code, 0)
            self.assertIsNone(result.project)
            self.assertEqual(config.read_bytes(), b'broken metadata')
            self.assertEqual(list(root.iterdir()), [config])

    def test_description_has_no_mutable_shared_state(self):
        registry = builtin_registry()
        document = describe_command(registry, 'version')
        document['options'].clear(); document['examples'][0]['options']['--format'] = 'invalid'
        fresh = describe_command(registry, 'version')
        self.assertEqual({option['flag'] for option in fresh['options']}, {'--format', '--quiet', '--no-color', '--force', '--force-reason', '--force-owner'})
        self.assertEqual(execute_request(fresh['examples'][0], registry=registry).result.exit_code, 0)


class DescriptionRobustnessTests(unittest.TestCase):
    def test_id_spelling_and_alias_describe_identical_canonical_data(self):
        registry = builtin_registry()
        documents = [describe_command(registry, name) for name in ('help', '--help', '-h')]
        self.assertEqual(documents[0], documents[1]); self.assertEqual(documents[1], documents[2])
        self.assertEqual(describe_command(registry, 'command describe'),
                         describe_command(registry, 'command.describe'))
        result = dispatch_result(['command', 'describe', '--format=json', '--', '-h'])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.result['command_id'], 'help')

    def test_quoted_spelling_is_data_not_an_executable_command_line(self):
        for target in ('version --format json', 'version; touch output', 'version\n--help', ' version', 'version '):
            self.assertEqual(dispatch_result(['command', 'describe', target]).exit_code, 2)

    def test_ambiguous_alias_cannot_select_arbitrary_description(self):
        base = builtin_registry().resolve('version')
        other = replace(base, command_id='fixture', words=('other',), aliases=(('version-id',),),
            protocol=CommandProtocol('fixture-v1', {'command_id': 'fixture'}))
        shadow = replace(base, command_id='version_id', words=('version-id-two',), aliases=(('fixture',),),
            protocol=CommandProtocol('fixture-v1', {'command_id': 'version_id'}))
        registry = CommandRegistry((other, shadow))
        with self.assertRaises(CommandUsageError):
            describe_command(registry, 'fixture')

    def test_all_current_handlers_explicitly_declare_no_continuation(self):
        registry = builtin_registry()
        for command in registry.commands:
            with self.subTest(command=command.command_id):
                document = describe_command(registry, command.command_id)
                work = document['work']
                continuation = command.command_id in ('work.resume', 'migrate.plan', 'migrate.verify', 'merge.plan', 'proposal.check', 'analyzer.request', 'analyzer.run',
                    'plan.context', 'plan.progress', 'plan.coverage', 'plan.impact')
                self.assertEqual(work['continuation_supported'], continuation)
                self.assertEqual(document['stdout']['continuation']['supported'], continuation)
                self.assertEqual(work['external_side_effects'], ['external_work_directory'] if continuation else [])
                self.assertEqual(work['checkpoint_algorithms'], ['work-manifest-segments-v1'] if continuation else [])
                self.assertEqual(document['write_effects']['external_work'], work['external_side_effects'])
                self.assertEqual(document['lock_kind'],
                                 'bootstrap' if command.command_id in ('init', 'bundle.extract') else
                                 'writer' if command.command_id in (*NATIVE_WRITERS, 'migrate.apply', 'merge.apply', 'proposal.review.start', 'proposal.review', 'proposal.apply') else 'none')
                self.assertEqual(8 in document['exit_codes'], continuation)
                self.assertEqual(document['budget_policy_version'],
                                 'runtime-budget-v2' if command.command_id in (
                                     'validate', 'bundle.extract', 'plan.create', 'plan.update', 'plan.remove',
                                     'plan.entry.add', 'plan.entry.update', 'plan.entry.move', 'plan.entry.remove',
                                     'plan.entry.check', 'plan.entry.uncheck', 'plan.rebind',
                                     'environment.check', 'plan.context', 'plan.progress', 'plan.coverage', 'plan.impact', 'artifact.show', 'query', 'trace', 'why', 'impact', 'diff',
                                     'configuration.evaluate', 'roadmap.explain', 'export', 'bundle.verify',
                                     'render', 'view.render', 'diagram', 'work.resume',
                                     'migrate.plan', 'migrate.apply', 'migrate.verify', 'merge.plan', 'proposal.check',
                                     'analyzer.request', 'analyzer.run') else None)
                self.assertIsNone(document['stdout']['continuation']['sarif_fallback'])

    def test_minimum_step_limits_are_explicitly_unmeasured(self):
        document = describe_command(builtin_registry(), 'command.describe')
        minimum = document['work']['minimum_step']
        self.assertEqual(minimum['required_inputs'], ['command_registry'])
        self.assertEqual(minimum['limits_status'], 'unmeasured')
        self.assertIsNone(minimum['limits']['memory_bytes'])
        self.assertIsNone(minimum['limits']['cpu_seconds'])
        self.assertEqual(minimum['blocked_exit_code'], 5)

    def test_metadata_cannot_activate_a_missing_work_engine(self):
        from specroad.cli.contracts import WorkContract
        for kwargs in ({'continuation_supported': True}, {'continuation_supported': 0},
                       {'checkpoint_algorithms': ('sha256',)}, {'external_side_effects': ('work_root',)},
                       {'required_inputs': ('same', 'same')}):
            with self.assertRaises(CommandUsageError):
                WorkContract(**kwargs)

    def test_current_handlers_reject_work_and_write_options_before_effects(self):
        registry = builtin_registry()
        for command in registry.commands:
            document = describe_command(registry, command.command_id)
            accepted = {option['flag'] for option in document['options']}
            rejected = ('--work-dir', '--resume', '--request-id', '--dry-run', '--actor-id')
            if command.command_id in ('environment.check', 'work.resume') or command.requires_project:
                self.assertIn('--project', accepted)
            elif command.command_id in ('analyzer.run', 'analyzer.import', 'analyzer.show', 'analyzer.evaluate'):
                # Fully carrying files are projectless; explicit roots bind the
                # separately described read-only project-preflight variant.
                self.assertIn('--project', accepted)
                self.assertFalse(document['requires_project'])
                self.assertEqual(document['preflight_profile'], 'input_read')
                self.assertEqual(len(document['variants']), 1)
                variant = document['variants'][0]
                self.assertEqual(variant['preflight_profile'], 'project_read')
                self.assertEqual(variant['work']['continuation_supported'], command.command_id == 'analyzer.run')
                self.assertEqual(variant['operating_effects'], [])
                bound = registry.bind_request(CommandRequest.from_mapping(variant['example']))
                self.assertIs(bound.command, registry.variants(command)[0])
                # These are registry properties, not variant-description fields.
                self.assertTrue(bound.command.requires_project)
                self.assertEqual(bound.command.protocol.lock_kind, 'none')
                rejected += ('--actor-type', '--as-proposal')
            else:
                rejected += ('--project',)
            # bundle.create declares
            # Work only for its explicit outbound variant; ordinary project
            # bundles still reject that option before any effect.
            if command.command_id in ('migrate.plan', 'migrate.apply'):
                self.assertTrue({'--work-dir', '--request-id', '--actor-id'} <= accepted)
                rejected = ('--resume', '--dry-run', '--as-proposal')
            elif command.command_id == 'migrate.verify':
                self.assertIn('--work-dir', accepted)
                rejected = ('--resume', '--request-id', '--dry-run', '--actor-id', '--as-proposal')
            elif command.command_id == 'merge.plan':
                self.assertIn('--work-dir', accepted)
                self.assertTrue(document['work']['continuation_supported'])
                self.assertEqual(document['command_class'], 'plan_output')
                self.assertEqual(document['preflight_profile'], 'input_read')
                self.assertEqual(document['lock_kind'], 'none')
                self.assertFalse(document['requires_project'])
                rejected = ('--resume', '--dry-run', '--as-proposal')
            elif command.command_id == 'proposal.check':
                self.assertIn('--work-dir', accepted)
                self.assertTrue(document['work']['continuation_supported'])
                self.assertEqual(document['command_class'], 'read_only')
                self.assertEqual(document['lock_kind'], 'none')
                rejected = ('--resume', '--request-id', '--dry-run', '--actor-id', '--as-proposal')
            elif command.command_id in ('analyzer.request','analyzer.run'):
                self.assertIn('--work-dir', accepted)
                self.assertTrue(document['work']['continuation_supported'])
                self.assertEqual(document['command_class'], 'generated_output')
                self.assertEqual(document['lock_kind'], 'none')
                rejected = ('--resume','--request-id','--dry-run','--actor-id','--actor-type','--as-proposal')
            elif command.command_id in ('plan.context', 'plan.progress', 'plan.coverage', 'plan.impact'):
                self.assertIn('--work-dir', accepted)
                self.assertTrue(document['work']['continuation_supported'])
                self.assertEqual(document['command_class'], 'read_only')
                self.assertEqual(document['preflight_profile'], 'project_read')
                self.assertEqual(document['lock_kind'], 'none')
                self.assertTrue(document['requires_project'])
                rejected = ('--resume','--request-id','--dry-run','--actor-id','--actor-type','--as-proposal')
            elif command.command_id == 'merge.apply':
                self.assertIn('--dry-run', accepted)
                self.assertEqual(document['lock_kind'], 'writer')
                self.assertFalse(document['work']['continuation_supported'])
                rejected = ('--work-dir', '--resume', '--request-id', '--actor-id', '--as-proposal')
            elif command.command_id in ('proposal.review.start', 'proposal.review', 'proposal.apply'):
                required = {option['flag'] for option in document['options'] if option['required']}
                self.assertTrue({'--expected-revision', '--actor-type', '--actor-id'} <= required)
                self.assertTrue({'--request-id', '--dry-run'} <= accepted)
                if command.command_id == 'proposal.review':
                    self.assertIn('--decision', required)
                    self.assertIn('--comment', accepted)
                    self.assertNotIn('--comment', required)
                self.assertEqual(document['command_class'], 'normative_write')
                self.assertEqual(document['preflight_profile'], 'project_write')
                self.assertEqual(document['lock_kind'], 'writer')
                self.assertTrue(document['requires_project'])
                self.assertEqual(document['write_effects']['scope'], 'normative_transaction')
                self.assertFalse(document['work']['continuation_supported'])
                rejected = ('--work-dir', '--resume', '--as-proposal')
            elif command.command_id in ('proposal.create', 'proposal.change.add', 'proposal.change.add-batch',
                    'proposal.change.update', 'proposal.change.remove', 'proposal.change.move', 'import.apply'):
                required = {option['flag'] for option in document['options'] if option['required']}
                self.assertTrue({'--actor-type', '--actor-id'} <= required)
                self.assertTrue({'--request-id', '--dry-run', '--fail-on-change'} <= accepted)
                self.assertNotIn('--expected-model-root-sha256', accepted)
                if command.command_id.startswith('proposal.change.'):
                    self.assertIn('--expected-revision', required)
                elif command.command_id == 'import.apply':
                    self.assertTrue({'--plan', '--metadata', '--expected-plan-sha256'} <= required)
                else:
                    self.assertTrue({'--title', '--rationale'} <= required)
                self.assertEqual(document['command_class'], 'normative_write')
                self.assertEqual(document['preflight_profile'], 'project_write')
                self.assertEqual(document['lock_kind'], 'writer')
                self.assertEqual(document['write_effects']['scope'], 'normative_transaction')
                self.assertEqual('--as-proposal' in accepted, command.command_id == 'import.apply')
                rejected = ('--work-dir', '--resume')
            elif command.command_id == 'import.plan':
                self.assertIn('--metadata', accepted)
                self.assertEqual(document['command_class'], 'plan_output')
                self.assertEqual(document['preflight_profile'], 'project_read')
                self.assertEqual(document['lock_kind'], 'none')
                rejected += ('--actor-type', '--as-proposal')
            elif command.command_id in NATIVE_WRITERS:
                required = {option['flag'] for option in document['options'] if option['required']}
                if command.command_id == 'format':
                    # --check has no actor. Publication still requires both,
                    # rejected by the parser before project access.
                    self.assertTrue({'--actor-type', '--actor-id', '--check'} <= accepted)
                    self.assertFalse({'--actor-type', '--actor-id'} & required)
                    for options in ({}, {'--actor-type': 'human'}, {'--actor-id': 'author'}):
                        self.assertEqual(execute_request({'command_id': 'format', 'options': options}).result.exit_code, 2)
                else:
                    self.assertTrue({'--actor-type', '--actor-id'} <= required)
                self.assertTrue({'--request-id', '--dry-run', '--expected-model-root-sha256'} <= accepted)
                self.assertEqual(document['command_class'], 'normative_write')
                self.assertEqual(document['preflight_profile'], 'project_write')
                self.assertEqual(document['lock_kind'], 'writer')
                self.assertEqual(document['write_effects']['scope'], 'normative_transaction')
                self.assertEqual('--as-proposal' in accepted, command.command_id != 'change.apply')
                rejected = ('--work-dir', '--resume')
            elif command.command_id == 'merge.resolve':
                # Explicit actor/time values audit the plan; they grant no write authority.
                required = {option['flag'] for option in document['options'] if option['required']}
                self.assertTrue({'--actor-type', '--actor-id', '--resolved-at'} <= required)
                self.assertEqual(document['command_class'], 'plan_output')
                self.assertEqual(document['preflight_profile'], 'input_read')
                self.assertEqual(document['lock_kind'], 'none')
                self.assertFalse(document['requires_project'])
                self.assertEqual(document['write_effects'], {
                    'scope': 'external_output', 'required_write_paths': [], 'external_work': []})
                rejected = ('--work-dir', '--resume', '--request-id', '--dry-run', '--project', '--as-proposal')
            for flag in rejected:
                if command.command_id == 'bundle.create' and flag == '--work-dir':
                    self.assertIn(flag, accepted)
                    self.assertFalse(document['work']['continuation_supported'])
                    self.assertTrue(document['variants'][0]['work']['continuation_supported'])
                    self.assertEqual(document['variants'][0]['command_class'], 'transport_operational')
                else:
                    self.assertNotIn(flag, accepted)
                example = document['examples'][0]
                example['options'][flag] = 'unavailable'
                self.assertEqual(execute_request(example).result.exit_code, 2)
                del example['options'][flag]

    def test_mutating_a_contract_document_cannot_change_the_active_registry(self):
        registry = builtin_registry(); document = describe_command(registry, 'version')
        document['work']['checkpoint_algorithms'].append('fake')
        document['work']['continuation_supported'] = True
        self.assertEqual(describe_command(registry, 'version')['work']['checkpoint_algorithms'], [])
        self.assertEqual(dispatch_result(['version', '--work-dir', 'fake'], registry=registry).exit_code, 2)

    def test_description_observes_no_project_reads_processes_network_or_stdin(self):
        from support import run_core
        body = '''
import os
root = os.getcwd(); effects = []
def observe(event, args):
    if event in {'subprocess.Popen', 'os.system', 'os.posix_spawn', 'socket.connect', 'socket.getaddrinfo', 'builtins.input'}:
        effects.append(event); raise AssertionError('forbidden bootstrap effect')
    if event in {'open', 'os.scandir', 'os.listdir'} and args and isinstance(args[0], (str, bytes)):
        path = os.path.abspath(os.fsdecode(args[0]))
        if path == root or path.startswith(root + os.sep):
            effects.append(event); raise AssertionError('forbidden project access')
sys.addaudithook(observe)
from specroad.cli.application import dispatch_result
for target in ('version', 'help', 'command.describe'):
    result = dispatch_result(['command', 'describe', target, '--format=json'])
    assert result.exit_code == 0 and result.project is None
assert not effects
assert 'specroad.cli.project_selection' not in sys.modules
assert 'specroad.cli.presentation' not in sys.modules
assert 'py3langid' not in sys.modules
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root / 'specroad.json').write_bytes(b'broken')
            result = run_core(body, root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / 'specroad.json').read_bytes(), b'broken')

    def test_unknown_argument_names_and_extra_options_have_no_stdin_fallback(self):
        for request in ({'command_id': 'command.describe', 'arguments': {'COMMAND': 'version'}},
                        {'command_id': 'command.describe', 'arguments': {'command': 'version', 'input': '-'}},
                        {'command_id': 'command.describe', 'arguments': {'command': 'version'}, 'stdin': '-'}):
            self.assertEqual(execute_request(request).result.exit_code, 2)

    def test_described_exitcodes_cover_real_usage_and_runtime_failures(self):
        from specroad.cli.invocation_context import InvocationContextBuilder
        from specroad.runtime import UnsupportedRuntimeError
        def unsupported():
            raise UnsupportedRuntimeError('fixture')
        registry = builtin_registry()
        for command in registry.commands:
            document = describe_command(registry, command.command_id)
            response = execute_request(document['examples'][0],
                context_builder=InvocationContextBuilder(runtime_check=unsupported)).result
            self.assertEqual(response.exit_code, 5)
            self.assertIn(response.exit_code, document['exit_codes'])
            self.assertIn(response.diagnostics[0].code, document['diagnostic_codes'])

    def test_text_values_keep_unicode_spaces_and_literal_separator(self):
        calls = []; command = described_fixture(lambda i: calls.append(dict(i.arguments)) or 0)
        registry = CommandRegistry((command,))
        for text in ('Größe 😀', 'a=b', '--literal', '-h', 'line\nbreak'):
            result = dispatch_result(['fixture', 'action', '--mode=a', '--', text], registry=registry)
            self.assertEqual(result.exit_code, 0)
            self.assertEqual(calls[-1], {'name': text})
        self.assertEqual(dispatch_result(['--', 'fixture', 'action', '--mode=a', 'x'], registry=registry).exit_code, 2)

    def test_missing_protocol_is_not_fabricated_from_handler_name(self):
        command = replace(described_fixture(lambda i: 0), protocol=None)
        registry = CommandRegistry((*builtin_registry().commands, command))
        self.assertEqual(dispatch_result(['command', 'describe', command.command_id], registry=registry).exit_code, 2)

    def test_stored_invocation_arguments_rebind_and_do_not_inject_registry(self):
        from specroad.cli.contracts import Invocation
        registry = builtin_registry(); command = registry.resolve('command.describe')
        invocation = Invocation(command, {}, arguments={'command': 'version'}, registry=object())
        self.assertEqual(registry.execute_result(invocation).result['command_id'], 'version')
        bad = replace(invocation, arguments={'command': 'unavailable'})
        self.assertEqual(registry.execute_result(bad).exit_code, 2)
