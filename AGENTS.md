# Working on SpecRoad

Read [development rules](docs/development/README.md) and the scoped instructions
for [documentation](docs/AGENTS.md), [plans](docs/development/implementation/AGENTS.md)
or [tests](tests/AGENTS.md) before editing those areas.

## Find the authoritative source

- Use the [operator manual](README.md) for CLI syntax, examples and supported behavior.
- Use the [product specification](docs/specification/SpecRoad_Specification.md) for requirements and data contracts.
- Use the [1.2.1 plan](docs/development/implementation/Release_1.2.1.md) for scope and acceptance.
- Read [package metadata](src/specroad/_metadata.py) for the application version.
  Specification revisions, the initial target release and project schemas have independent versions.
- For earlier records use the [archive](docs/development/archive/README.md) and [filename map](docs/development/archive/Path_Map.md).
  Preserve original evidence bytes, identifiers and hashes.

## Start with the task

| Task | Entry point | Follow through to |
| --- | --- | --- |
| A CLI command or option | [Command registry](src/specroad/cli/commands.py) | [Invocation context](src/specroad/cli/invocation_context.py) and the command handler |
| Validate a project | [Document commands](src/specroad/cli/document_commands.py) | [Validation](src/specroad/validation/) and [parallel validation cases](tests/test_validation_jobs.py) |
| Inspect release evidence | [Verification reads](src/specroad/cli/verification_reads.py) | [Project verification](src/specroad/verification/) and [readiness cases](tests/test_release_readiness.py) |
| Review relationships | [Acceptance readers](src/specroad/cli/acceptance_readers.py) | [Review set cases](tests/test_relation_review_sets.py) |
| Test SpecRoad itself | [Development workflow](.github/workflows/development.yml) | [Selection](tools/development_gate.py) and [verification inputs](verification/) |

For focused JSON lookups by command, option anchor, requirement, test case or test topic,
see [on-demand navigation](docs/development/README.md#on-demand-navigation).

## Keep the change reviewable

Follow the [phase rules](docs/development/Plan_Workflow.md) and [current test policy](docs/development/Testing.md).
Keep fixtures small and preserve every affected case. Retain the numbered test register
prefix. Use one independent SpecRoad invocation per physical project root, even for reads.
Use separate copies for parallel experiments. Keep local settings and credentials private.
