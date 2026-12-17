"""Executable CLI data contracts projected from the active trusted registry."""

from .contracts import CommandUsageError
from .results import FORMAT_VERSION
from .parameters import exclusive_pairs
from .request_schema import request_schema
from .agent_contract import authorization_contract

DESCRIPTION_VERSION = "1.0.0"


def published_contract(registry, command_id):
    command = registry.resolve_selector(command_id)
    if command.protocol is None:
        raise CommandUsageError("Command has no published machine contract")
    protocol = command.protocol
    # Binding is validation only. Describing a writer must never execute it.
    registry.bind_request(protocol.example)
    return command, protocol


def command_surface(command):
    """Identity, spelling and class shared by all registry projections."""
    return {"command_id": command.command_id,
            "words": list(command.words), "aliases": [list(route) for route in sorted(command.aliases)],
            "command_class": command.command_class.value,
            "preflight_profile": command.preflight_profile.value}


def output_formats(command):
    return next((list(opt.choices) for opt in command.options if opt.flag == "--format"), ["pretty"])


def command_parameters(command):
    return [{"name": arg.name, "kind": "positional",
             "datatype": "string_array" if arg.repeatable else "string",
             "required": arg.required, "choices": list(arg.choices),
             **({"repeatable": True} if arg.repeatable else {})} for arg in command.positionals]


def command_options(command):
    return [{"flag": opt.flag, "datatype": "string" if opt.takes_value else "boolean",
             "repeatable": opt.repeatable, "required": opt.required,
             "choices": list(opt.choices), "excludes": sorted(opt.excludes)}
            for opt in sorted(command.options, key=lambda item: item.flag)]


def command_exit_codes(command):
    return sorted(set(command.protocol.handler_exit_codes) | {2, 4, 5})


def variant_condition(variant):
    name = variant.command_id
    if name == 'plan.context':
        return {'required': ['--step']}
    if name == 'validate':
        return {'anyOf': [{'--cache': 'read-write'}, {'required': ['--status-file']}]}
    if name == 'render':
        return {'required': ['--plan', '--output']}
    if name.startswith("analyzer."):
        required = {"required": ["--project"]}
        if name == "analyzer.run":
            return {"anyOf": [required, {"not": {"required": ["--request"]}}]}
        return required
    if name == "format":
        return {"--check": True}
    condition = {"--profile": ["ai-runtime"]}
    if name == "bundle.create":
        condition["--direction"] = variant.protocol.example.options["--direction"]
    return condition


def describe_command(registry, command_id):
    command, protocol = published_contract(registry, command_id)
    formats = output_formats(command)
    result = {
        "format_version": DESCRIPTION_VERSION,
        **command_surface(command),
        "budget_policy_version": command.budget_policy_version,
        "lock_kind": protocol.lock_kind,
        "authorization": authorization_contract(protocol),
        "work": protocol.work.as_dict(),
        "parameters": command_parameters(command),
        "options": command_options(command),
        "mutually_exclusive": [list(pair) for pair in exclusive_pairs(command.options)],
        "stdin": {"mode": "unused", "explicit_markers": []},
        "stdout": {"formats": formats, "default_format": "pretty", "json_envelope_version": FORMAT_VERSION,
                   "result_schema": protocol.result_schema,
                   "continuation": {"supported": protocol.work.continuation_supported,
                                    "sarif_fallback": None}},
        "diagnostic_codes": sorted(set(protocol.diagnostic_codes) | {"CORE_USAGE", "CORE_INTERNAL", "CORE_ENVIRONMENT"}),
        "exit_codes": command_exit_codes(command),
        "write_effects": {"scope": command.effect_scope.value, "required_write_paths": list(command.requires_write_paths),
                          "external_work": list(protocol.work.external_side_effects)},
        "requires_project": command.requires_project, "requires_git": command.requires_git,
        "request_schema": request_schema(command),
        "examples": [protocol.example.as_dict()],
    }
    variants = registry.variants(command)
    if variants and command.command_id.startswith('analyzer.'):
        variant = variants[0]
        result['variants'] = [{**command_surface(variant), 'when': variant_condition(variant),
            'required_options': sorted(o.flag for o in variant.options if o.required),
            'effect_scope': variant.effect_scope.value, 'requires_git': variant.requires_git,
            'budget_policy_version': variant.budget_policy_version, 'work': variant.protocol.work.as_dict(),
            'operating_effects': [], 'result_schema': variant.protocol.result_schema,
            'required_write_paths': list(variant.requires_write_paths),
            'request_schema': request_schema(variant), 'authorization': authorization_contract(variant.protocol),
            'example': variant.protocol.example.as_dict()}]
    elif variants:
        result['variants'] = [{**command_surface(v), 'when': variant_condition(v),
            'required_options': sorted(o.flag for o in v.options if o.required),
            'effect_scope': v.effect_scope.value, 'requires_git': v.requires_git,
            'budget_policy_version': v.budget_policy_version, 'work': v.protocol.work.as_dict(),
            'operating_effects': ['external_result_reference'] if v.command_id == 'plan.context'
                else ['external_validation_cache', 'private_user_cache_digest', 'external_validation_status']
                if v.command_id == 'validate' else [] if v.command_id == 'format' else ['external_private_runtime', 'patchharbor_registry_and_repository_locks',
                                  'external_reference_and_diagnostics', 'external_create_only_handoff']
                if v.command_id == 'bundle.create' and v.requires_git else ['explicit_external_private_workspace',
                    'standalone_runtime_private_copy', 'passive_reference_file']
                    + (['new_sandbox_root', 'native_project_extraction'] if v.command_id == 'bundle.extract' else []),
            'result_schema': v.protocol.result_schema, 'required_write_paths': list(v.requires_write_paths),
            'request_schema': request_schema(v), 'authorization': authorization_contract(v.protocol),
            'example': v.protocol.example.as_dict()} for v in variants]
    return result


def require_common_output(command):
    """Fail closed for an incomplete builtin surface, without running its handler."""
    from .results import ResultContractError
    if command.protocol is None or not {'pretty', 'json'} <= set(output_formats(command)):
        raise ResultContractError('Public commands require a common result and both presenters')
