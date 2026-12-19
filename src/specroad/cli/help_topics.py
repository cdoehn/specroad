"""Passive help addressing using the same immutable spellings as command dispatch."""

from ._arguments import bind_options
from .contracts import CommandUsageError, Invocation


def topics(commands):
    """Include group prefixes and aliases, including executable parents."""
    entries = {}
    for command in commands:
        if command.command_id == "help":
            continue
        for route in (command.words, *command.aliases):
            for end in range(1, len(route)):
                entries.setdefault(route[:end], None)
            entries[route] = command
    return entries


def canonical_path(entries, path):
    if not path:
        return ()
    if path not in entries:
        raise CommandUsageError("Unknown help path")
    command = entries[path]
    return command.words if command is not None else path


def parse_help(registry, command, argv):
    """Read only the bootstrap switches. The common binder validates their values."""
    options = {option.flag: option for option in command.options}
    path = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token in ("-h", "--help"):
            ordered = []
            route = (*path, token)
            values, _ = bind_options(argv, route, command.options, ordered=ordered)
            canonical = canonical_path(topics(registry.commands), tuple(path))
            return Invocation(command, values, arguments={"path": canonical} if canonical else {},
                              option_order=tuple(ordered), raw_arguments=argv)
        if token == "--":
            break
        if token == "--version" and not path:
            path.append(token)
        elif token.startswith("-"):
            flag, equals, _ = token.partition("=")
            option = options.get(flag)
            if option is None:
                break
            if option.takes_value and not equals:
                index += 1
        else:
            path.append(token)
        index += 1
    return None
