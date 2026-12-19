"""Build the shared human and machine help document without dispatching its subject."""

from shlex import join

from .help_content import PURPOSE
from .help_guides import EXAMPLES, NOTES, READERS, READ_GUIDANCE
from .help_parameters import ARGUMENTS, option_note
from .help_topics import canonical_path, topics
from .self_description import command_exit_codes, command_options, command_parameters, output_formats, variant_condition

EXIT = {
    0: "Completed. Inspect the result for an explicit partial or forced scope.",
    1: "A completed check found a policy failure.",
    2: "Invalid request or unsupported invocation.",
    3: "Model or input data failed validation.",
    4: "Internal failure.",
    5: "Environment, I/O or result delivery failed.",
    6: "Project in use, or a state, revision or transaction conflict.",
    7: "Security boundary or authorization failure.",
    8: "Continuation required. Keep the checkpoint and follow its next action.",
}
EFFECTS = {
    "none": "Reads the selected inputs.",
    "external_output": "Creates the declared output outside the normative project data.",
    "normative_transaction": "Publishes normative project changes through the native writer.",
    "local_operational": "Acts on local operational state.",
    "new_root": "Creates a new root at the selected destination.",
    "external_work": "Operates on an explicit external Work directory or package.",
    "transport_output": "Publishes a transport package and its bound handoff data.",
}
PREFLIGHT = {
    "bootstrap": "Uses the active distribution. No project is required.",
    "project_metadata": "Requires access to the selected project's metadata.",
    "project_read": "Requires readable project data.",
    "project_write": "Requires the current project, its native writer checks and the applicable authority.",
    "input_read": "Requires readable explicit inputs.",
    "root_creation": "Requires a suitable destination and access to its parent directory.",
}


def _purpose(path, command):
    key = command.command_id if command is not None else ".".join(path)
    return PURPOSE.get(key, "Inspect the registered " + " ".join(path) + " interface.")


def _example(command):
    request = command.protocol.example.as_dict()
    options = dict(request["options"])
    if command.command_id == "artifact.create":
        options["--input"] = "goal.json"
    if "--dry-run" in {opt.flag for opt in command.options}:
        options.setdefault("--dry-run", True)
    words = ["specroad", *command.words]
    for flag, value in options.items():
        for item in value if isinstance(value, list) else [value]:
            words.append(flag)
            if item is not True:
                words.append(item)
    positions = []
    for arg in command.positionals:
        value = request["arguments"].get(arg.name)
        if value is not None:
            positions.extend(value if isinstance(value, list) else [value])
    if any(value.startswith("-") for value in positions):
        words.append("--")
    return join([*words, *positions])


def _operation(command):
    protocol = command.protocol
    preconditions = [PREFLIGHT[command.preflight_profile.value]]
    if command.requires_git:
        preconditions.append("The bound Git repository and required objects must be available.")
    if protocol and protocol.work.required_inputs:
        inputs = ", ".join(item.replace("_", " ") for item in protocol.work.required_inputs)
        preconditions.append("Inputs: " + inputs + ".")
    effects = [EFFECTS[command.effect_scope.value]]
    if command.requires_write_paths:
        effects.append("Write access: " + ", ".join(command.requires_write_paths) + ".")
    if protocol and protocol.work.external_side_effects:
        effects.append("External effects: " + ", ".join(protocol.work.external_side_effects) + ".")
    return {"preflight": command.preflight_profile.value, "requires_project": command.requires_project,
            "requires_git": command.requires_git, "effect_scope": command.effect_scope.value,
            "prerequisites": preconditions, "effects": effects, "formats": output_formats(command),
            "output": "Command result on stdout, diagnostics or progress on stderr as applicable.",
            "result_schema": protocol.result_schema if protocol else "unpublished",
            "exit_codes": {str(code): EXIT[code] for code in (command_exit_codes(command) if protocol else ())}}


def _usage(path, command, options, parameters):
    if command is None:
        return join(["specroad", *path]) + " <command> [options]"
    if command.command_id == "help":
        return "specroad [command ...] (--help | -h) [options]"
    words = ["specroad", *path]
    for opt in options:
        if opt["required"]:
            words.append(opt["flag"])
            if opt["datatype"] != "boolean":
                words.append("<" + opt["flag"][2:] + ">")
    for arg in parameters:
        label = "<" + arg["name"] + ">" + ("..." if arg.get("repeatable") else "")
        words.append(label if arg["required"] else "[" + label + "]")
    return " ".join([*words, "[options]"])


def _variant_label(command):
    name = command.command_id
    if name == 'plan.context':
        return '--step'
    if name == 'validate':
        return '--status-file or --cache read-write with --cache-dir'
    if name == 'render':
        return '--plan with --output'
    if name == "format":
        return "--check"
    if name.startswith("analyzer."):
        return "--project or a direct --analyzer request" if name == "analyzer.run" else "--project"
    if name == "bundle.create":
        return "--profile ai-runtime --direction " + command.protocol.example.options["--direction"]
    return "--profile ai-runtime"


def help_page(registry, path=()):
    entries = topics(registry.commands)
    path = canonical_path(entries, tuple(path))
    subject = entries.get(path)
    help_command = registry.resolve("help")
    contract = subject or help_command
    kind = "command" if subject else "group" if path else "root"
    key = subject.command_id if subject else ".".join(path) if path else "help"
    purpose = PURPOSE["help"] if not path else _purpose(path, subject)
    options = [{**row, "values": row["choices"], "description": option_note(contract.command_id, row["flag"])}
               for row in command_options(contract)]
    parameters = [{**row, "description": ARGUMENTS.get(row["name"], "Explicit command input.")}
                  for row in command_parameters(subject)] if subject else []
    if key == 'code-ref.capture':
        parameters[0]['description'] = 'Regular file relative to --code-root, or to the project when omitted.'
    children = [{"words": list(route), "canonical": list(child.words if child else route),
                 "purpose": _purpose(route, child)}
                for route, child in sorted(entries.items())
                if route[:-1] == path]
    operation = _operation(contract)
    examples = list(EXAMPLES.get(key, ()))
    variants = []
    if subject and subject.protocol:
        examples.append(_example(subject))
        for variant in registry.variants(subject):
            variants.append({"selector": _variant_label(variant), "when": variant_condition(variant), **_operation(variant),
                             "required_options": [opt.flag for opt in variant.options if opt.required],
                             "example": _example(variant)})
            examples.append(variants[-1]["example"])
    elif subject:
        examples.append(join(["specroad", *path, "--help"]))
    elif path and children:
        examples.append(join(["specroad", *children[0]["words"], "--help"]))
    binding_notes = list(NOTES.get(path[0], ())) if len(path) > 1 else []
    binding_notes.extend(NOTES.get(key, ()))
    if (key in ("help", "init", "bundle.extract", "merge.resolve", "merge.plan", "work.resume")
            or (subject and key != "lock.status" and (subject.requires_project
                or any(opt.flag == "--project" for opt in subject.options)))):
        binding_notes.append(
            "One command per project copy, including reads and previews. A busy project refuses another "
            "command immediately, even with --force. Check specroad lock status and retry after the first exits. "
            "Internal workers share the command. Use separate worktrees for parallel work. "
            "External edits can be lost without warning.")
    if key in READERS:
        binding_notes.append(READ_GUIDANCE)
    if subject:
        binding_notes.append("Use paths, identities, revisions and hashes from your actual inputs in the examples.")
        if subject.effect_scope.value == "normative_transaction":
            binding_notes.append("Large writes confined to spec/ may stage and atomically exchange that entire directory. "
                                 "Allow room for a second copy and reopen files afterwards.")
            binding_notes.append("Before publishing, keep a complete backup and the original request. After a lost "
                                 "response, check the receipt before retrying. An actor label alone grants no authority.")
    descendants = {entry.command_id for route, entry in entries.items() if entry and route[:len(path)] == path}
    return {"usage": _usage(path, subject or (help_command if not path else None), options, parameters),
            "scope": purpose, "options": options, "examples": list(dict.fromkeys(examples)),
            "commands": [{"command_id": cmd.command_id, "words": list(cmd.words),
                          "aliases": [list(alias) for alias in cmd.aliases]} for cmd in registry.commands
                         if not path or cmd.command_id in descendants],
            "exit_codes": operation["exit_codes"],
            "topic": {"kind": kind, "path": list(path), "command_id": subject.command_id if subject else None,
                      "aliases": [list(r) for r in contract.aliases] if subject or not path else [],
                      "children": children, "parameters": parameters, "operation": operation,
                      "variants": variants, "notes": binding_notes}}
