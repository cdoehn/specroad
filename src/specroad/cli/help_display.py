"""Human help lines shared by color and plain terminals."""

from dataclasses import dataclass
from itertools import groupby
import re
from shlex import join
from textwrap import TextWrapper


@dataclass(frozen=True)
class HelpLine:
    text: str = ""
    role: str = "body"
    prefix: str = ""
    continuation: str | None = None


def _parameter(name, row):
    traits = ["required" if row["required"] else "optional"]
    if row.get("repeatable"):
        traits.append("repeatable")
    if row["choices"]:
        traits.append("one of " + ", ".join(row["choices"]))
    elif row["datatype"] != "boolean":
        traits.append("text")
    if row.get("excludes"):
        traits.append("excludes " + ", ".join(row["excludes"]))
    return HelpLine(name + " (" + ", ".join(traits) + ")", "parameter")


def _operation(operation):
    for line in (*operation["prerequisites"], *operation["effects"], operation["output"]):
        yield HelpLine(line)
    yield HelpLine("Formats: " + ", ".join(operation["formats"]) + ". Result: " + operation["result_schema"] + ".")
    for code, meaning in operation["exit_codes"].items():
        yield HelpLine(meaning, "exit", code + "  ", " " * (len(code) + 2))


def _command_lines(children):
    def name_key(child):
        return child["words"][-1].lstrip("-")
    for letter, group in groupby(sorted(children, key=name_key), key=lambda child: name_key(child)[0].upper()):
        entries = list(group)
        yield HelpLine(letter, "letter")
        for index, child in enumerate(entries):
            name = child["words"][-1]
            if child["words"] != child["canonical"]:
                name += " (" + join(child["canonical"]) + ")"
            last = index == len(entries) - 1
            branch = "└─ " if last else "├─ "
            stem = "   " if last else "│  "
            yield HelpLine(name, "command", branch, stem)
            yield HelpLine(child["purpose"], prefix=stem + "  ")


def help_lines(page):
    topic = page["topic"]
    yield HelpLine(page["scope"])
    yield HelpLine("Usage", "heading")
    yield HelpLine(page["usage"], "shell")
    if topic["aliases"]:
        yield HelpLine("Aliases: " + ", ".join(join(a) for a in topic["aliases"]), "syntax")
    if topic["children"]:
        yield HelpLine("Commands", "heading")
        yield from _command_lines(topic["children"])
    if topic["parameters"]:
        yield HelpLine("Arguments", "heading")
        for row in topic["parameters"]:
            yield _parameter(row["name"], row)
            yield HelpLine(row["description"], prefix="  ")
    yield HelpLine("Options", "heading")
    for row in page["options"]:
        yield _parameter(row["flag"], row)
        yield HelpLine(row["description"], prefix="  ")
    yield HelpLine("Prerequisites, effects and results", "heading")
    yield from _operation(topic["operation"])
    for variant in topic["variants"]:
        yield HelpLine(variant["selector"], "heading")
        if variant["required_options"]:
            yield HelpLine("Required: " + ", ".join(variant["required_options"]), "syntax")
        yield from _operation(variant)
    if topic["notes"]:
        yield HelpLine("Working with this command" if topic["kind"] == "command" else "Getting started", "heading")
        for note in topic["notes"]:
            yield HelpLine(note, "syntax")
    yield HelpLine("Examples", "heading")
    for example in page["examples"]:
        yield HelpLine(example, "shell")


_SYNTAX = re.compile(r"--?[A-Za-z0-9][A-Za-z0-9-]*|\b(?:specroad(?:\.pyz)?|python3|pretty|json)\b")
_ASCII_TREE = str.maketrans({"├": "+", "└": "\x60", "│": "|", "─": "-"})


def _styled_text(row, text, first):
    if row.role in ("shell", "syntax"):
        end = 0
        for match in _SYNTAX.finditer(text):
            yield text[end:match.start()], None
            token = match.group()
            yield token, "help_option" if token.startswith("-") else "help_literal"
            end = match.end()
        yield text[end:], None
    elif row.role in ("command", "parameter"):
        if first:
            name, gap, rest = text.partition(" ")
            yield name, "help_option" if name.startswith("-") else "help_command"
            yield gap + rest, "help_note"
        else:
            yield text, "help_note"
    else:
        yield text, None


def render_help(writer, stream, page):
    width = writer.policy.width
    unicode = writer.policy.unicode
    previous = None
    for row in help_lines(page):
        if row.role == "heading":
            writer.line(stream)
            length = min(42, width - len(row.text) - 2)
            rule = "  " + ("─" if unicode else "-") * length if length > 2 else ""
            writer.styled_line(stream, ((row.text, "help_heading"), (rule, "help_rule")))
        elif row.role == "letter":
            if previous != "heading":
                writer.line(stream)
            writer.styled_line(stream, ((row.text, "help_heading"),))
        elif row.role == "shell":
            # Keep each shell invocation on a single copyable logical line.
            writer.styled_line(stream, _styled_text(row, row.text, True))
        else:
            first = row.prefix
            rest = first if row.continuation is None else row.continuation
            wrap = TextWrapper(width=width, initial_indent=first, subsequent_indent=rest,
                               break_long_words=False, break_on_hyphens=False)
            for index, line in enumerate(wrap.wrap(row.text) or [first]):
                prefix = first if index == 0 else rest
                content = line[len(prefix):]
                marker = prefix if unicode else prefix.translate(_ASCII_TREE)
                style = "help_literal" if row.role == "exit" else "help_rule"
                writer.styled_line(stream, ((marker, style), *_styled_text(row, content, index == 0)))
        previous = row.role
