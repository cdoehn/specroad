"""Closed JSON request projection of the same parameter contracts used to bind.

Uses the JSON Schema 2020-12 validation vocabulary; no schema fetch or execution.
"""

from .parameters import exclusive_pairs


def _option_schema(option):
    value = option.value_contract.as_schema()
    return {"type": "array", "minItems": 1, "items": value} if option.repeatable else value


def request_schema(command):
    """The closed structured Python request accepted by this exact CommandSpec."""
    options = {"type": "object", "additionalProperties": False,
               "properties": {opt.flag: _option_schema(opt) for opt in command.options},
               "required": [opt.flag for opt in command.options if opt.required]}
    exclusions = [list(pair) for pair in exclusive_pairs(command.options)]
    if exclusions:
        options["allOf"] = [{"not": {"required": pair}} for pair in exclusions]
    if '--cache-dir' in options['properties']:
        # Use the catalog's supported vocabulary. A directory needs an
        # explicit mode, and only the writing mode requires a directory.
        options['dependentRequired'] = {'--cache-dir': ['--cache']}
        options['anyOf'] = [
            {'required': ['--cache-dir']},
            {'properties': {'--cache': {'not': {'const': 'read-write'}}}},
        ]
    if '--no-branding' in options['properties']:
        options['properties']['--no-branding']['description'] = (
            'Omit the SpecRoad mark and credit in HTML documents and plans and in PDF and DOCX plans. '
            'Source identity and generation metadata are retained.')
    if '--code-root' in options['properties']:
        options['properties']['--code-root']['description'] = (
            'Read code references from this checkout for this invocation only. '
            'Resolve a relative directory against the caller working directory, independently of --project. '
            'Cannot override a host code provider.')
    if command.command_id == 'release.readiness' and '--explain' in options['properties']:
        options['properties']['--explain']['description'] = (
            'Add a read-only release-obligations-v1 work list for the active gates. '
            'Trace findings, review membership and external dependencies. '
            'Missing scope or product inputs make the work list provisional.')
    if '--external-runs' in options['properties']:
        options['properties']['--external-runs']['description'] = (
            'Select external-runs-v1 with a re-readable file. Requires trusted host authorization '
            'of the exact target, complete original file and producer. Each effective run needs its own '
            'evidence. Check assignments, superseded and reasons. Omit for stored evidence only.')
    if '--preview-profile' in options['properties']:
        options['properties']['--preview-profile']['description'] = (
            'Compare one additional release review policy on the same inputs. '
            'The stored policy alone determines readiness and the exit code.')
    if '--source-map' in options['properties']:
        options['properties']['--source-map']['description'] = (
            'File containing a specroad-source-map-v1 object or - for standard input. '
            'The original path in the map is relative to the project root.')
        for left, right in (('--source-map', '--input'), ('--source-map', '--proposal-input'),
                            ('--input', '--proposal-input')):
            conflict = {'required': sorted({'--source-map', left, right}),
                        'properties': {left: {'const': '-'}, right: {'const': '-'}}}
            options.setdefault('allOf', []).append({'not': conflict})
    arguments = {"type": "object", "additionalProperties": False,
                 "properties": {arg.name: _option_schema(arg) for arg in command.positionals},
                 "required": [arg.name for arg in command.positionals if arg.required]}
    if len(command.positionals) > 1:
        arguments["dependentRequired"] = {arg.name: [prev.name for prev in command.positionals[:index]]
             for index, arg in enumerate(command.positionals) if index}
    required = ["command_id"]
    plan_selection = command.command_id == 'plan.context' and '--step' in options['properties']
    if plan_selection:
        # The registry also enforces every pair in the shared exclusions above.
        options['anyOf'] = [{'required': ['--input']}, {'required': ['--step']}]
    external_validation = (command.command_id == 'validate'
                           and command.effect_scope.value == 'external_output')
    if external_validation:
        options.setdefault('allOf', []).append({'anyOf': [
            {'required': ['--status-file']},
            {'required': ['--cache'], 'properties': {'--cache': {'const': 'read-write'}}},
        ]})
    if options["required"] or plan_selection or external_validation:
        required.append("options")
    if arguments["required"]:
        required.append("arguments")
    schema = {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "urn:specroad:schema:1.0.0:request:" + command.command_id,
            "x-specroad-validation-scope": "request_fields_only", "type": "object",
            "additionalProperties": False, "required": required,
            "properties": {"command_id": {"const": command.command_id},
                           "options": options, "arguments": arguments, "force": {"type": "boolean"},
                           "force_reason": {"type": "string", "minLength": 1}}}
    schema['properties']['operational_binding'] = {'type': 'object', 'additionalProperties': False,
        'required': ['owners'], 'properties': {'owners': {'type': 'array', 'items': {
            'type': 'object', 'additionalProperties': False, 'required': ['path', 'sha256'],
            'properties': {'path': {'enum': ['.specroad/locks/project.json', 'work-lock.json', 'bootstrap-root.owner', 'bootstrap-container.owner']},
                'sha256': {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}}}}}}
    schema["description"] = "Structured request for " + command.command_id + "; binding never executes example requests."
    if command.protocol is not None:
        schema["examples"] = [command.protocol.example.as_dict()]
    # These describe the existing bootstrap option policy, not inserted values.
    for flag, default in (("--format", "pretty"),):
        field = options["properties"].get(flag)
        if field is not None and (flag != "--format" or "pretty" in field.get("enum", ())):
            field["default"] = default
    return schema
