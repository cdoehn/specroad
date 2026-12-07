"""Bootstrap dispatch and machine contracts; human help design is reviewed on the built distribution."""

from io import StringIO
from shlex import split

import pytest

from specroad.cli import main
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.contracts import CommandUsageError
from specroad.cli.requests import CommandRequest
from specroad.cli.self_description import describe_command
from support.read_only import no_write_attempts


class HelpTerminal(StringIO):
    def isatty(self):
        return True


@pytest.fixture(scope="module")
def registry():
    return builtin_registry()


def test_catalog_paths_aliases_and_children_share_one_bootstrap_contract(registry, tmp_path, monkeypatch):
    # All public help invocations reuse one real registry and an empty working directory.
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr("specroad.cli.application.builtin_registry", lambda: registry)
    commands = {cmd.words: cmd for cmd in registry.commands if cmd.command_id != "help"}
    paths = {(): ()}
    for words, command in commands.items():
        for spelling in (words, *command.aliases):
            for end in range(1, len(spelling)):
                paths.setdefault(spelling[:end], spelling[:end])
            paths[spelling] = words
    help_command = registry.resolve("help")
    pages = {}
    with no_write_attempts():
        for path, canonical in paths.items():
            for marker in ("-h", "--help"):
                invocation = registry.parse(("--format=json", *path, marker))
                assert invocation.command is help_command
                assert tuple(invocation.arguments.get("path", ())) == canonical
            for flags in ([], ["--no-color"]):
                assert main([*path, "--help", *flags], stdout=HelpTerminal(), stderr=HelpTerminal()) == 0
            if canonical in pages:
                continue
            actual = execute((*canonical, "--help", "--format", "json"), registry=registry, cwd=tmp_path).result
            assert actual.command == "help" and actual.exit_code == 0
            assert actual.project is None and actual.complete
            page = actual.as_dict()["result"]
            topic = page["topic"]
            assert tuple(topic["path"]) == canonical
            command = commands.get(canonical)
            assert topic["kind"] == ("command" if command else "group" if canonical else "root")
            assert topic["command_id"] == (command.command_id if command else None)
            assert {tuple(row["words"]): tuple(row["canonical"]) for row in topic["children"]} == {
                key: value for key, value in paths.items() if key and key[:-1] == canonical}
            assert page["usage"] and page["scope"] and page["examples"]
            for row in topic["children"]:
                assert row["purpose"]
            for example in page["examples"]:
                name, *argv = split(example)
                assert name == "specroad"
                parsed = registry.parse(argv)
                if command:
                    assert parsed.command.command_id == command.command_id
            pages[canonical] = page
    assert set(pages) == set(paths.values()) and not list(tmp_path.iterdir())


def test_leaf_parameters_variants_effects_and_exits_follow_the_actual_registry(registry):
    from specroad.cli.help_pages import help_page
    for command in registry.commands:
        if command.command_id == "help":
            continue
        description = describe_command(registry, command.command_id)
        page = help_page(registry, command.words)
        topic = page["topic"]
        assert {tuple(a) for a in topic["aliases"]} == set(command.aliases)
        for actual, expected in ((page["options"], description["options"]),
                                 (topic["parameters"], description["parameters"])):
            assert len(actual) == len(expected)
            for record, declaration in zip(actual, expected):
                assert record["description"]
                assert all(record[k] == v for k, v in declaration.items())
        operation = topic["operation"]
        assert operation["effect_scope"] == description["write_effects"]["scope"]
        assert operation["preflight"] == description["preflight_profile"]
        assert (operation["requires_project"], operation["requires_git"]) == (command.requires_project, command.requires_git)
        assert operation["formats"] == description["stdout"]["formats"]
        assert operation["result_schema"] == description["stdout"]["result_schema"]
        assert set(map(int, page["exit_codes"])) == set(description["exit_codes"])
        assert operation["prerequisites"] and operation["effects"] and operation["output"]
        assert len(topic["variants"]) == len(registry.variants(command))
        assert [v["when"] for v in topic["variants"]] == [v["when"] for v in description.get("variants", [])]
        for variant, declared in zip(topic["variants"], registry.variants(command)):
            invocation = registry.parse(split(variant["example"])[1:])
            assert invocation.command is declared
            assert variant["result_schema"] == declared.protocol.result_schema
            assert variant["effect_scope"] == declared.effect_scope.value
            assert set(variant["required_options"]) == {opt.flag for opt in declared.options if opt.required}


def test_help_never_consumes_data_or_masks_unknown_input(registry, tmp_path):
    for argv in (["plan", "absent", "-h"], ["plan", "entry", "--help", "add"],
                 ["plan", "entry", "add", "-h", "--unregistered"], ["--help", "plan"],
                 ["plan", "--", "--help"], ["plan", "-h", "--format", "sarif"]):
        with pytest.raises(CommandUsageError):
            registry.parse(argv)
    assert registry.parse(["command", "describe", "--", "-h"]).arguments["command"] == "-h"
    writer = registry.parse(["proposal", "create", "--title", "-h", "--actor-id", "author",
                             "--actor-type", "human", "--rationale", "Example"])
    assert writer.command.command_id == "proposal.create" and writer.options["--title"] == "-h"
    structured = CommandRequest("help", {"--format": "json"}, {"path": ["document", "render"]})
    copy = execute_request(structured, registry=registry, cwd=tmp_path).result
    canonical = execute(("render", "--help", "--format", "json"), registry=registry, cwd=tmp_path).result
    assert copy.exit_code == canonical.exit_code == 0
    assert copy.as_dict()["result"] == canonical.as_dict()["result"]
    bad = execute_request(CommandRequest("help", arguments={"path": ["unknown"]}), registry=registry, cwd=tmp_path)
    assert bad.result.exit_code == 2 and not list(tmp_path.iterdir())

    # The unqualified move is a usage error. Its help still exposes every
    # required input before the CLI attempts to open a project or write a plan.
    arguments = ("plan", "entry", "move")
    with no_write_attempts():
        rejected = execute(arguments, registry=registry, cwd=tmp_path).result
        addressed = execute((*arguments, "-h", "--format=json"), registry=registry, cwd=tmp_path).result
    assert rejected.exit_code == 2
    assert addressed.exit_code == 0 and addressed.command == "help" and addressed.project is None
    page = addressed.as_dict()["result"]
    assert page["topic"]["command_id"] == "plan.entry.move"
    contract = describe_command(registry, "plan.entry.move")
    required_options = {row["flag"] for row in contract["options"] if row["required"]}
    assert {"--parent", "--position", "--target-plan"} <= required_options
    assert {row["flag"] for row in page["options"] if row["required"]} == required_options
    assert [row["name"] for row in page["topic"]["parameters"] if row["required"]] == ["target"]
