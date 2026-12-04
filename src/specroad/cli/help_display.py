"""Terminal view of the same semantic help document delivered as JSON."""

from shlex import join


def _parameter(writer, stream, name, row):
    traits = ["required" if row["required"] else "optional"]
    if row.get("repeatable"):
        traits.append("repeatable")
    if row["choices"]:
        traits.append("one of " + ", ".join(row["choices"]))
    elif row["datatype"] != "boolean":
        traits.append("text")
    if row.get("excludes"):
        traits.append("excludes " + ", ".join(row["excludes"]))
    writer.line(stream, name + " (" + ", ".join(traits) + ")", style="phase")
    writer.line(stream, row["description"], prefix="  ")


def _operation(writer, stream, operation):
    for line in (*operation["prerequisites"], *operation["effects"], operation["output"]):
        writer.line(stream, line)
    writer.line(stream, "Formats: " + ", ".join(operation["formats"]) + ". Result: " + operation["result_schema"] + ".")
    for code, meaning in operation["exit_codes"].items():
        writer.line(stream, code + "  " + meaning)


def render_help(writer, stream, page):
    def heading(title):
        writer.line(stream)
        writer.line(stream, title, style="title")

    topic = page["topic"]
    writer.line(stream, page["scope"])
    heading("Usage")
    writer.literal(stream, page["usage"])
    if topic["aliases"]:
        writer.line(stream, "Aliases: " + ", ".join(join(a) for a in topic["aliases"]))
    if topic["children"]:
        heading("Commands")
        for child in topic["children"]:
            name = child["words"][-1]
            if child["words"] != child["canonical"]:
                name += " (" + join(child["canonical"]) + ")"
            writer.line(stream, name, style="phase")
            writer.line(stream, child["purpose"], prefix="  ")
    if topic["parameters"]:
        heading("Arguments")
        for row in topic["parameters"]:
            _parameter(writer, stream, row["name"], row)
    heading("Options")
    for row in page["options"]:
        _parameter(writer, stream, row["flag"], row)
    heading("Prerequisites, effects and results")
    _operation(writer, stream, topic["operation"])
    for variant in topic["variants"]:
        heading(variant["selector"])
        if variant["required_options"]:
            writer.line(stream, "Required: " + ", ".join(variant["required_options"]))
        _operation(writer, stream, variant)
    if topic["notes"]:
        heading("Working with this command" if topic["kind"] == "command" else "Getting started")
        for note in topic["notes"]:
            writer.line(stream, note)
    heading("Examples")
    for example in page["examples"]:
        writer.literal(stream, example)
