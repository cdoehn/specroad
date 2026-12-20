"""Registered readers backed by the native document and validation kernels."""
from dataclasses import replace

from .._plan_formats import PLAN_FORMATS
from .registry import CommandClass, CommandSpec, EffectScope, OptionSpec, PreflightProfile
from .contracts import CommandProtocol, PositionalSpec, WorkContract
from .options import global_options


def _document_read(invocation):
    from ..documents.project_read import document_read_command
    return document_read_command(invocation)


def _validate(invocation):
    from ..bundles.partial_validation import validate_command
    return validate_command(invocation)


def validation_output_contract(command):
    # Both external outputs share one variant, including their combination.
    return replace(command, command_class=CommandClass.GENERATED_OUTPUT,
                   effect_scope=EffectScope.EXTERNAL_OUTPUT,
                   protocol=replace(command.protocol, example={'command_id': 'validate', 'options': {
                       '--cache': 'read-write', '--cache-dir': '../validation-cache'}}))


def plan_output_contract(command):
    required = {'--plan', '--output'}
    return replace(command, command_class=CommandClass.GENERATED_OUTPUT,
        effect_scope=EffectScope.EXTERNAL_OUTPUT,
        options=tuple(replace(o, required=True) if o.flag in required else o for o in command.options),
        protocol=replace(command.protocol, example={'command_id': 'render', 'options': {
            '--plan': 'SR-IPLAN-' + '0' * 26, '--output': 'plan.html'}}))


def read_commands():
    common = (OptionSpec('--project', takes_value=True),
        OptionSpec('--format', takes_value=True, choices=('pretty', 'json')),
        OptionSpec('--no-color'), OptionSpec('--quiet'))
    rows = (
        ('render', ('render',), (('document', 'render'),), (PositionalSpec('id', required=False),),
         (OptionSpec('--view', takes_value=True, choices=('specification', 'traceability', 'roadmap', 'verification')),
          OptionSpec('--document', takes_value=True), OptionSpec('--no-branding'),
          OptionSpec('--plan', takes_value=True, excludes=('--view', '--document')),
          OptionSpec('--output', takes_value=True), OptionSpec('--output-root', takes_value=True),
          OptionSpec('--output-format', takes_value=True, choices=PLAN_FORMATS)),
         {'arguments': {'id': 'SR-DOC-' + '0' * 26}}),
        ('view.render', ('view', 'render'), (), (PositionalSpec('id'),),
         (OptionSpec('--configuration', takes_value=True),
          OptionSpec('--output-format', takes_value=True, choices=('markdown', 'html', 'json', 'csv'))),
         {'arguments': {'id': 'SR-VIEW-' + '0' * 26}}),
        ('diagram', ('diagram',), (), (PositionalSpec('kind', choices=('trace', 'architecture', 'release')), PositionalSpec('id')),
         (OptionSpec('--direction', takes_value=True, required=True, choices=('incoming', 'outgoing', 'both')),
          *(OptionSpec('--' + name, takes_value=True, required=True) for name in ('max-depth', 'max-nodes', 'max-edges')),
          OptionSpec('--output-format', takes_value=True, choices=('mermaid', 'dot'))),
         {'arguments': {'kind': 'trace', 'id': 'SR-REQ-' + '0' * 26}, 'options': {
             '--direction': 'both', '--max-depth': '3', '--max-nodes': '100', '--max-edges': '200'}}),
        ('validate', ('validate',), (), (PositionalSpec('id', required=False),
         PositionalSpec('additional_ids', required=False, repeatable=True)),
         (OptionSpec('--configuration', takes_value=True), OptionSpec('--jobs', takes_value=True, positive_decimal=True),
          OptionSpec('--cache', takes_value=True, choices=('off', 'read', 'read-write')),
          OptionSpec('--cache-dir', takes_value=True),
          OptionSpec('--progress', takes_value=True, choices=('auto', 'off', 'always')),
          OptionSpec('--status-file', takes_value=True),
          OptionSpec('--partial'), OptionSpec('--changed-only', excludes=('--partial',)),
          OptionSpec('--against', takes_value=True, excludes=('--partial',)), *global_options('--fail-on', '--strict')),
         {'options': {'--partial': True}}),
    )
    return tuple(CommandSpec(command_id=name, words=words, aliases=aliases,
        command_class=CommandClass.READ_ONLY, preflight_profile=PreflightProfile.PROJECT_READ,
        effect_scope=EffectScope.NONE, requires_project=True, configuration_schema_required=True,
        handler=_validate if name == 'validate' else _document_read,
        positionals=args, options=(*options, *(OptionSpec('--format', takes_value=True,
            choices=('pretty', 'json', 'sarif')) if name == 'validate' and option.flag == '--format'
            else option for option in common)), protocol=CommandProtocol(
            'model-validation-v1' if name == 'validate' else 'document-read-v1',
            {'command_id': name, **example}, handler_exit_codes=(0, 1, 2, 3, 4, 5, 6, 7),
            diagnostic_codes=('CORE_MODEL', 'CORE_ENVIRONMENT', 'CORE_SECURITY', 'CORE_CONFLICT',
                'MODEL_VALIDATION', 'VALIDATION_UNAVAILABLE', 'SRV001', 'SRV002'),
            work=WorkContract('native_model_read', ('project_configuration', 'verified_model_inputs'))))
        for name, words, aliases, args, options, example in rows)
