<h1 align="center" id="specroad">
  <img src=".github/branding/specroad.svg" width="540" alt="SpecRoad">
</h1>

<p align="center">
  <a href="https://github.com/cdoehn/specroad/actions/workflows/behavior.yml?query=branch%3Adev"><img alt="Full regression (manual, dev)" src="https://github.com/cdoehn/specroad/actions/workflows/behavior.yml/badge.svg?branch=dev&amp;event=workflow_dispatch"></a>
  <a href="LICENSE"><img alt="SpecRoad project license: MIT" src="https://img.shields.io/badge/project%20license-MIT-2E7D32"></a>
  <a href="#install"><img alt="CPython 3.10 to 3.14" src="https://img.shields.io/badge/CPython-3.10%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="#quickstart"><img alt="Linux x86_64" src="https://img.shields.io/static/v1?label=platform&amp;message=Linux%20x86_64&amp;color=555555&amp;logo=linux&amp;logoColor=white"></a>
</p>

SpecRoad is a local, Git-native workbench for specifying a product and tracking how its requirements are implemented and verified. **It is designed for an AI agent to operate through the command line.** Give a shell-capable agent such as OpenAI Codex or Claude Code a project directory and a task. The agent can discover commands, read the specification, trace a requirement to its evidence and prepare a change for review. A person can run exactly the same commands in a terminal. [OpenAI Codex](https://developers.openai.com/codex/cli/) · [Claude Code](https://code.claude.com/docs/en/overview)

A SpecRoad project contains typed records, structured documents, relationships, implementation plans and verification evidence. Stable IDs let you follow the same requirement through a rename, a revision or a Git comparison. The CLI can show which requirements a plan covers, which prerequisites block an entry and which evidence became stale after a change. It can also render documents and plans, exchange projects or proposals, and report release readiness. The operator decides what to accept and publish.

**Run one command at a time per project copy.** SpecRoad reserves the project even for reads, previews and dry runs. A second command fails immediately. Use [`specroad lock status`](#cmd-lock-status) to check which command is running. Internal workers such as `--jobs 6` belong to one command. Use separate checkouts or worktrees for independent work in parallel.

Pause editor saves, Git operations and sync tools on that copy. The lock only coordinates cooperating SpecRoad calls. **Concurrent external changes can be lost without warning.**

**New to SpecRoad?** [Install it and inspect a new project](#quickstart). **Integrating an agent?** [Discover the command contract and read JSON results](#automation). **Looking up syntax?** [Browse commands by task](#command-reference).

<a id="chatbot-start"></a>
## Use SpecRoad in a chatbot

1. [Download specroad-chatbot.zip](https://github.com/cdoehn/specroad/releases/latest/download/specroad-chatbot.zip). Choose a chat with file uploads and a Linux Python workspace. SpecRoad v0.2.1 is the first release with this ZIP. For v0.2.0, use the two individual [release downloads](https://github.com/cdoehn/specroad/releases/tag/v0.2.0).
2. Attach **the ZIP itself** to the chat. It supplies both tools. To open an existing project, also follow the [project round trip](#chatbot-round-trip).
3. Copy and send this prompt.

```text
Extract the attached specroad-chatbot.zip into a fresh folder in your Python workspace and read START-HERE.md. From that folder, run `python3 specroad.pyz version` and use the guide to open the included PatchHarbor help. Tell me which SpecRoad version you actually ran. Then ask whether I want to create a new specification or work on an existing project. If this chat cannot run Python files, tell me that directly.
```

<a id="contents" name="contents"></a>
## Table of contents

1. **[Quickstart](#quickstart)**
   - [Install SpecRoad](#install) · [Create a project](#first-project) · [Give an agent its first task](#first-agent-task)
2. **[Tutorial · from requirement to evidence](#tutorial)**
   - [Draft a requirement](#tutorial-draft) · [Inspect and revise it](#tutorial-revise)
   - [Trace dependencies and evidence](#tutorial-trace) · [Follow and export a plan](#tutorial-plan)
3. **[Operator’s guide](#operator-guide)**
   - [Project files and identity](#project-files) · [Record kinds](#record-kinds) · [Selection and validation](#selection-validation) · [Writing and approvals](#changes-approvals)
   - [Plans, documents and evidence](#plans-evidence) · [Language analysis](#language-analysis) · [Exchange and recovery](#exchange-recovery) · [Edit in a chatbot and return to Git](#chatbot-round-trip)
4. **[Automation contract](#automation)**
   - [Discover the interface](#discover-interface) · [Read machine output](#machine-output) · [Exit codes](#exit-codes) · [Budgets and checkpoints](#checkpoints)
5. **[Command reference](#command-reference)**
   - **Set up and edit** · [Discovery and setup](#family-discovery) · [Artifacts, relations and lifecycle](#family-authoring)
   - **Read and plan** · [Search and validation](#family-inspection) · [Documents and diagrams](#family-documents) · [Implementation plans](#family-plans)
   - **Verify and approve** · [Evidence, baselines and releases](#family-verification) · [Changes, proposals and review](#family-changes) · [Separate code checkout](#code-root) · [Replace a source helper](#code-root-migration)
   - **Transfer and run** · [Bundles, export and import](#family-exchange) · [Merge and migration](#family-integration) · [Analyzers and resumable Work](#family-runtime)
6. **[Option and input-field reference](#option-reference)**
   - [Options by task](#option-groups) · [Typed artifact fields](#artifact-fields) · [Required fields by artifact kind](#artifact-kinds)
7. **[Installation details and troubleshooting](#operations)**
   - [Ubuntu packages and APT](#ubuntu-packages) · [Release downloads](#release-downloads) · [Upgrade to 1.2.2](#upgrade-122) · [Offline and system-wide installation, upgrade and removal](#install-management) · [Troubleshooting](#troubleshooting) · [Offline help, licensing and contributor resources](#project-documents)

<a id="quickstart" name="quickstart"></a>
## 1. Quickstart

**On Ubuntu 22.04, 24.04 or 26.04 LTS (amd64)**, use the [complete Debian package](#ubuntu-packages) for a system-wide installation with the analyzer and PatchHarbor. The personal installation follows below.

<a id="install" name="install"></a>
### Install for your own account

On Linux x86-64, check `python3 --version` for CPython 3.10–3.14. The portable CLI needs only this interpreter. For a managed installation, use uv or pipx. To build from source, open the checkout for the same branch or tag as this README. [Get SpecRoad](https://github.com/cdoehn/specroad) · [Install uv](https://docs.astral.sh/uv/getting-started/installation/)

**Run the portable CLI.** Download `specroad.pyz` and `SHA256SUMS` from the same release. From their directory run `sha256sum --check --ignore-missing SHA256SUMS`, then `python3 specroad.pyz --help`. For project exchange, the same release provides the standalone `patchharbor-2.0.6.pyz`. [GitHub Releases](https://github.com/cdoehn/specroad/releases) · [Choose release downloads](#release-downloads)

**From a source checkout with uv**, run the following in the directory containing `pyproject.toml`. The first command builds and installs the checkout into a personal tool environment. The second prints its version and build identity.

```sh
uv tool install .
specroad version
```

If your shell cannot find the executable, run `uv tool update-shell`, open a fresh terminal and try `specroad version` again. If you have the project’s checked wheel instead, install that file directly with `uv tool install /path/to/specroad-version-py3-none-any.whl`, substituting its real name. For a managed offline installation with uv or pipx, use the [wheelhouse instructions](#install-management). The portable zipapp can be used without installation as `python3 /path/to/specroad.pyz --help`. [uv tool environments](https://docs.astral.sh/uv/concepts/tools/)

<a id="first-project" name="first-project"></a>
### Create a project and read your first result

Pick a fresh name in a directory you can write to. Keep the example project separate from the SpecRoad source checkout.

```sh
specroad init reading-list
cd reading-list
specroad project inspect
specroad query --type document
specroad validate --format json
```

`init` creates `specroad.json` with the latest stable project schema supported by your build, a primary specification document and the project's resources. The current schema, `0.3.0`, supports native implementation plans from the start.

`query` lists matching records and their IDs. The last command above returns the full validation result with diagnostics. Read `status` and `summary.complete` before using it. You can read a project locally before putting it under Git. Git comparisons require a repository and a real comparison revision.

**See a result immediately.** Run `specroad project inspect --format json`. Read the project schema from `result.semantic.schema_version` and copy a document ID from the `result.semantic.primary_documents` list. Use it as `DOC_ID` below. These reads work with the specification seeded by `init`, before you author requirements or configure a publishing host.

```sh
DOC_ID='paste-the-primary-document-id-here'
specroad show "$DOC_ID" --format json
specroad render "$DOC_ID"
```

<a id="first-agent-task" name="first-agent-task"></a>
### Give an agent a read-only task

Open your coding agent in the new project directory. A first prompt can be this specific:

> Use SpecRoad to identify the project and its primary specification. Run the read-only commands with JSON output. Report the document ID, any validation diagnostics, and whether the result is complete. Ask me before changing project files.

The agent can discover the installed interface with `specroad --help --format json` and narrow it with `specroad plan --help --format json`. It need not infer options from terminal colors or make up an artifact ID. For actions that require a human decision, supply the real review through the authorized workflow.

<a id="tutorial" name="tutorial"></a>
## 2. Tutorial · from requirement to evidence

The example is a reading-list application that must open a saved list offline. Work from the `reading-list` project created above. The first draft uses an input file so the same text can be inspected by a person, a shell command or an agent.

<a id="tutorial-draft" name="tutorial-draft"></a>
### Draft a requirement

Save this as `offline-requirement.json` in your working directory. It is an authoring input. SpecRoad allocates the stored record’s ID, revision and audit fields.

```json
{
  "title": "Open a saved list offline",
  "language": "en",
  "requirement_kind": "functional",
  "normative_force": "must",
  "statement": "The reader opens a previously saved reading list without a network connection.",
  "priority": "mandatory",
  "criticality": "normal",
  "implementation_status": "not_started",
  "verification_plan_status": "not_planned",
  "relations": [],
  "extensions": {}
}
```

As the human author, preview the change first:

```sh
specroad artifact create requirement --input offline-requirement.json --actor-type human --actor-id editor --dry-run --format json
```

Read `result.outcome.audit`. The preview should identify a create operation and `write_state` of `not_committed`. On a host configured to authorize your write, submit the reviewed input with a stable request ID:

```sh
specroad artifact create requirement --input offline-requirement.json --actor-type human --actor-id editor --request-id reading-list-offline-01 --format json
```

After a successful publication, copy the ID from `result.outcome.audit.created_ids` of the **published** result. An ID allocated during a preview is provisional. If the host refuses the write, follow its authorization process. Changing the actor label cannot authorize it. An agent operating as AI should prepare a proposal and identify its real provenance. The read-only parts of this tutorial can also be followed using an existing requirement.

<a id="tutorial-revise" name="tutorial-revise"></a>
### Find the record again and preview a revision

```sh
specroad query --type requirement --select /title --format json
```

Set `REQ_ID` to the ID you just obtained. Use the actual revision shown by `show` in place of `1` if the record has changed.

```sh
REQ_ID='paste-the-published-requirement-id-here'
specroad show "$REQ_ID" --format json
specroad artifact update "$REQ_ID" --expected-revision 1 --set '/title="Read a saved list offline"' --actor-type human --actor-id editor --dry-run --format json
```

`--set` takes a JSON Pointer and a JSON value in one shell argument. The single quotes keep the JSON string quotes intact. If the record changed between commands, read it again and decide whether the proposed edit still applies.

<a id="tutorial-trace" name="tutorial-trace"></a>
### Trace dependencies and check the claim

```sh
specroad trace "$REQ_ID" --direction both --depth 2 --format json
specroad impact "$REQ_ID" --format json
specroad relation status "$REQ_ID" --format json
specroad coverage --format json
```

A new requirement may have no links. `trace` answers “what is connected?” and `impact` answers “what could this change affect?” A zero-edge result can be correct. Once a test or verification artifact exists, use a legal relation type for that pair, inspect it with `relation status`, and record or import the actual run as evidence. To plan verification against an existing contract, find its ID and preview a `verified_by` edge. Replace `VER_ID` with the ID of the contract that actually checks this requirement.

```sh
specroad query --type verification --format json
VER_ID='paste-the-verification-contract-id-here'
specroad relation add "$REQ_ID" --type verified_by --target "$VER_ID" --actor-type human --actor-id editor --dry-run --format json
```

Review the endpoints, then publish the same request through the authorized host to make the link visible to `trace`. This records the intended check. To record its outcome, run the check against the intended product revision and retain the original result. A host or adapter can prepare `offline-run.json` containing `verification_id` and the complete native evidence `record`, with `configuration_id` when the contract requires it. The record identifies the real producer, outcome, subjects and run context. Use the actual result even when the check failed.

```sh
specroad evidence record --input offline-run.json --actor-type human --actor-id editor --dry-run --format json
```

After reviewing the preview, an authorized publication makes the observation available to `coverage`. Run `specroad coverage --format json` again and inspect its subject and evidence status. If the example project has no verification contract or real run yet, stop after the trace and keep the result unverified. For data from an external test runner, see the [evidence import reference](#cmd-evidence-import).

<a id="tutorial-plan" name="tutorial-plan"></a>
### Follow a plan and share it

To create the first plan in your new `reading-list` project, save the [example plan input](#cmd-plan-create) as `fields.json` and preview it with a dry run.

```sh
specroad plan create --input fields.json --actor-type human --actor-id editor --dry-run --format json
```

On a host authorized to write, publish the reviewed plan using the same input file.

```sh
specroad plan create --input fields.json --actor-type human --actor-id editor --request-id reading-list-plan-01 --format json
```

Copy the stable plan ID from `result.outcome.audit.created_ids` of the published result. If you already have plans, the first command below lists them.

```sh
specroad query --type implementation_plan --format json
PLAN_ID='paste-the-plan-id-here'
specroad plan progress "$PLAN_ID" --summary --format json
specroad plan coverage "$PLAN_ID" --format json
specroad render --plan "$PLAN_ID" --output reading-list-plan.html
```

On success, open `generated/reading-list-plan.html` in a browser if the project uses the default generated directory. The summary gives the required-leaf counts and blockers. The full progress report includes the additional entry and prerequisite information. Use [entry creation](#cmd-plan-entry-add) to add the first unit of work, and coverage to find requirements with current contributions. A checked box alone does not establish that the requirement passed a test.

**Existing projects.** The [0.2.2 release](https://github.com/cdoehn/specroad/releases/tag/v0.2.2-deb.2) created projects with schema `0.2.0`. If `project inspect` reports `0.2.0`, use the [migration commands](#cmd-migrate-plan) to plan, apply and verify the upgrade to `0.3.0` before creating a native plan. Running `init` again preserves the original project format.

<a id="operator-guide" name="operator-guide"></a>
## 3. Operator’s guide

<a id="project-files" name="project-files"></a>
### Project files, identity and sources of truth

| Item | What to keep or inspect |
|---|---|
| `specroad.json` | Project identity, schema version, ID prefix, managed paths, profiles, policies and generated path. Use `config show` to see effective settings and their origins. |
| `spec/` | Native artifact records. Refer to an artifact by stable ID. A title, path or display number can change. |
| `spec/implementation-plans/` | A plan’s UTF-8 Markdown contains its outline, checkboxes and structured `specroad-plan-v1` / `specroad-entry-v1` metadata. This is the editable source for its JSON projections and exports. |
| `profiles/`, `rules/`, `mappings/`, `attachments/` and `archive/` | Project-controlled resources. Keep referenced bytes, versions and hashes with the project when making a complete copy. |
| `.specroad/` | Operational state, including locks, transactions and receipts. These can be needed to establish what a writer actually did. |
| `generated/` | Default destination for derived outputs. A rendered HTML or PDF plan is a view of the native Markdown. |

Use `--project PATH` to make the selected root explicit wherever the command accepts it. Otherwise project commands discover the root from the working directory. Installed software version, project schema version, result envelope version and an artifact’s revision answer different questions. Preserve the actual values your command returned.

<a id="record-kinds" name="record-kinds"></a>
### Which kind of record should I use?

| Question | Native records | What they tell the reader |
| --- | --- | --- |
| Why does this work matter? | `goal`, `need`, `source` | A goal names the outcome. A need describes the stakeholder problem. A source preserves where the assertion or constraint came from. |
| What must the product do? | `capability`, `requirement`, `scenario`, `term` | A capability groups behavior. A requirement carries an identifiable, normative statement. A scenario illustrates use in context. A term defines vocabulary shared across statements. |
| What is the design or decision? | `component`, `interface`, `decision`, `code_ref` | Describe the responsible element, its boundary, the choice and its rationale, or a reference to implementation code. A code reference can become stale as the source changes. |
| What is uncertain or unresolved? | `risk`, `assumption`, `issue` | Track a possible adverse outcome, a premise to validate, or a concrete problem that needs a decision. Record an owner and supporting links when applicable. |
| How do we organize delivery? | `release`, `milestone`, `task`, `implementation_plan`, `plan_entry` | A release defines a delivery scope. Milestones and tasks express intended work. A native plan orders entries, records checkboxes and binds the requirement context used to plan them. |
| How do we know something works? | `verification`, `test`, `evidence`, `relation_review` | Define the verification, identify a repeatable test, record an actual observation and review a particular relation with its bound arguments. Follow the source and build behind each claim. |
| How do we present it? | `document`, `section`, `content_block`, `view` | Documents organize sections and blocks for reading. A view selects or projects project data for a particular audience. Rendering creates a derived representation. |
| What exactly are we reviewing or comparing? | `proposal`, `baseline`, `configuration` | A proposal carries ordered edits for review. A baseline captures a specified state. A configuration chooses which records and relationships are relevant in a particular context. |

Use [the typed field reference](#artifact-fields) when creating a generic draft. Dedicated commands create or maintain evidence, relation reviews, proposals, baselines, plans and plan entries under their own rules. Follow an ID across different views even when the title changes.

<a id="selection-validation" name="selection-validation"></a>
### Selection, scopes and validation

Use `query` to select matching artifacts and fields, `show` for one record, `trace` for relation paths, `why` for justification and `impact` for downstream consequences. Repeated values of one query filter are alternatives. Filters of different kinds are combined, including SRX filters read from files. Selection and sorting happen before pagination. Use the total and the returned count to distinguish an empty page from an empty project. For a stable listing supply an order such as `--sort id:asc`. The default order uses artifact type then ID. A projected field absent from a record is reported as `{"state":"missing"}`. A stored JSON `null` has a different meaning.

SRX is SpecRoad’s declarative rule and query-expression language. `--filter FILE` reads a complete JSON program relative to the working directory. Supply a Boolean predicate for a filter. Use a static JSON Pointer such as `/title` for field access, escape a literal slash in a key as `~1` and a tilde as `~0`. Profiles can declare required and forbidden fields, allowed values, relation obligations, lint rules and severity policy. Exact identifiers and versions bind the rules that actually ran. Inspect profiles with `config show` and preserve them when transferring a project.

`validate` checks the model. `lint` evaluates applicable rules. `environment check` inspects prerequisites for an operation. A declared profile, a configuration selection and an execution resource profile have different effects. `--profile` selects project or transport policy as documented for the command, `--configuration` selects a configuration identity, and `--resource-profile` selects execution budgets. A partial selection or a changed-only comparison has an explicit boundary. Record that boundary when reporting findings. `--strict` and `--fail-on` affect a policy outcome and do not repair the underlying finding. For large projects or multiple evidence records, [`validate --jobs N`](#cmd-validate) can distribute artifact and manifest checks, plan parsing, profile rules, formal requirement checks, relation review comparisons and evidence checks across local CPU cores.

<a id="changes-approvals" name="changes-approvals"></a>
### Writes, reviews, retries and Force

1. Read the current artifact, revision and project scope. Build a typed input or change plan and use the command’s preview mode where available.
2. Identify the real actor and bind the intended input with the expected revision, model hash or byte hash that command declares. Use a stable request ID for repeatable writes where supported.
3. For proposal work, create a draft, add or revise ordered operations, validate its structure and run the prospective check. Open review and record the actual reviewer’s decision for the current revision. Apply the reviewed proposal with the required host authority.
4. Save the outcome and receipt. After a lost response, inspect the evidence for the original request before issuing a write. Reusing an ID with changed bytes is a conflict. An earlier success records that historical action, even if the project has since changed.

The standalone CLI and an embedding host have the same model rules. Commands that publish normative state require the trusted host’s registered write authority. Actor strings identify who made a request. AI, CI and human roles have different allowed operations; a reviewer entry must describe a decision that actually occurred. New projects allow explicit AI review, including self-approval. See [proposal review](#cmd-proposal-review) for the opt-out and human quorum. For AI authoring, inspect the proposal route and the model-provenance fields advertised by the selected command. When an override targets a registered operational owner, `--force-owner PATH=SHA256` binds the exact observed owner bytes. Forcing a result records the override, affected scope and diagnostics. Inspect `summary.force` and `validation_status` before treating the operation as acceptable.

<a id="plans-evidence" name="plans-evidence"></a>
### Plans, documents, verification and baselines

A plan entry has a stable identity, an owner in the outline and explicit dependencies. Moving an entry changes its location. Renumbering it does not create a dependency. A required leaf contributes to completion; optional subtrees and empty stages have separate meanings. A prerequisite can point to an entry in another plan. Use `plan impact` to find work made stale by a changed requirement and `plan rebind` only after reviewing the new requirement context.

A document owns an ordered arrangement of sections and blocks. A reference block can display another artifact while the target remains the single source for its content. Use `render` for a document, built-in view or plan, `view render` for a stored view, and `diagram` for a bounded graph. For plans, HTML is the default. Markdown preserves the original plan bytes, JSON preserves ordered projections and source hash, and CSV includes the original fields in `record_json`. PDF and DOCX require a file destination and local LibreOffice Writer. Document projections support Markdown and HTML. Stored views can also produce JSON and CSV. Diagram source supports Mermaid and DOT for the trace, architecture and release diagram kinds. An existing export destination is refused.

Plan coverage counts the explicitly selected requirements. Multiple partial contributions do not automatically add up to full implementation. A zero denominator yields a null coverage ratio. For a context request, set `format_version` to `plan-context-request-v1` and give `requirement_ids` as an array of native identities. Inspect the returned bindings before using `plan rebind` with explicit `binding_ids` and a reason.

A verification defines what should be checked. Evidence records an observation with its identity, source and context. Declared coverage, current evidence and a waiver answer different questions. Use `coverage` for the selected scope and `release readiness` for the specified release. Capture a named baseline to preserve a state for comparison. Recording a baseline or reading readiness does not tag a Git release.

<a id="language-analysis" name="language-analysis"></a>
### Language and optional analyzers

A requirement’s declared language and normative force are authored fields. `must`, `must_not`, `should` and `may` express obligation independently of priority and wording. For `should`, supply the conditional deviation information required by its field schema. Language policies check declared tags against the project registry. They can apply package rules without running a detector.

The optional language detector considers German (`de`), English (`en`), Spanish (`es`), Hindi (`hi`), Indonesian (`id`), Japanese (`ja`), Portuguese (`pt`), Russian (`ru`) and Chinese (`zh`). `undetermined` is the “language not recognized” outcome, including insufficient text or insufficient separation between candidates. `unavailable` and `failed` describe execution conditions. Use `analyzer list` and `analyzer describe` to discover the installed engine, then keep the request and original report together. A prediction does not change the declared language or prove a translation.

<a id="exchange-recovery" name="exchange-recovery"></a>
### Exchanges, comparisons and interrupted writes

A complete project bundle and a scoped bundle have different inventories. Record the full SHA-256 from the producer and verify the original archive before extraction. Respect the scope, closure and any external boundary references. `export` produces interchange data according to a named mapping. `import plan` previews the mapping of incoming data; inspect losses before using `import apply`. `bundle create` also supports an AI-runtime handoff using separately trusted SpecRoad and PatchHarbor runtimes. A returned proposal enters the normal review process. An outbound handoff requires the independently bound release zipapps and a registered Git repository. The return binds the original reference package and includes a specific proposal. A return outcome of `no_changes` produces no patch. A received draft still needs its own review and publication.

For a complete editing session against a fixed Git revision, follow the [chatbot round trip](#chatbot-round-trip).

For three-way integration, retain base, ours and theirs, including revisions for Git sources. Inspect conflicts and record explicit resolutions before applying a bound merge plan. For a migration, retain the original backup, plan, exact hash and verification report. Following an interrupted normative write, preserve the affected project and its receipts. Choose a known, complete Git revision in a separate checkout and validate it with its referenced resources. `work restore` opens an exported Work checkpoint; it cannot resolve an interrupted project transaction.

<a id="automation" name="automation"></a>
## 4. Automation contract

<a id="discover-interface" name="discover-interface"></a>
### Discover what the installed build accepts

```sh
specroad version --format json
specroad capabilities --format json
specroad command describe "artifact create" --format json
specroad schema list --format json
specroad schema show json-envelope-v2 --format json
specroad plan entry --help --format json
```

Use the canonical command ID in a structured request and the registered word sequence in a shell. For example, `artifact.show` is the ID and `specroad show` is a shell alias. `command describe` publishes the positional and named arguments, exclusions, accepted formats, conditional variants, request schema and examples. A request object has `command_id`, `arguments` and `options`. For instance, `{"command_id":"version","arguments":{},"options":{"--format":"json"}}` expresses the version request to the structured interface. The shell takes command tokens. Only feed stdin to commands that explicitly define an input marker.

A minimal agent can query the command contract without opening a project. This Python example leaves stderr visible, checks the process status and reads the option names from the JSON payload:

```python
import json
import subprocess

reply = subprocess.run(
    ["specroad", "command", "describe", "artifact.update", "--format", "json"],
    stdout=subprocess.PIPE,
    check=True,
)
envelope = json.loads(reply.stdout)
contract = envelope["result"]
print(contract["command_id"])
for option in contract["options"]:
    print(option["flag"], option["datatype"], option["required"])
```

For a policy check such as `validate`, capture the exit status without `check=True` so the application can read a completed negative result (exit 1). For exit 8, handle the declared continuation. A missing executable or malformed JSON is a transport or invocation problem and should be reported separately.

<a id="machine-output" name="machine-output"></a>
### Parse one result and keep the evidence

Pretty output is the default; `--no-color` uses the same layout. Request `--format json` for the complete machine envelope. The outer envelope includes `command`, `status`, `project`, `summary`, `diagnostics`, `result` and `result_ref`. Capture stdout separately from progress or other stderr messages. Read the process exit code as well as `summary.complete`, `summary.validation_status` and any partial scope or Force decision. A complete negative finding is a meaningful outcome. If delivery uses a file reference, preserve the reference and verify the reported length and digest before consuming the complete payload. With a broken output pipe, reacquire a complete read result before parsing it.

For commands that advertise SARIF, `--format sarif` selects the diagnostics representation. `--format` controls the CLI reply; `--output-format` on rendering commands controls the document or diagram. In particular, `specroad render --plan "$PLAN_ID" --output report.pdf --format json` creates a PDF and returns a JSON file receipt.

<a id="exit-codes" name="exit-codes"></a>
### Exit codes and next actions

| Exit | Meaning | Operator action |
|---:|---|---|
| 0 | The requested operation completed. | Inspect scope, result and any Force information before claiming success. |
| 1 | A completed policy check failed. | Read the findings and configured severity threshold. |
| 2 | Invalid invocation or incompatible option combination. | Inspect the exact command and variant with machine help. |
| 3 | Invalid model or input. | Inspect the diagnostic code, artifact or pointer and correct the relevant input. |
| 4 | Internal failure. | Preserve build, request and diagnostics for investigation. |
| 5 | Environment, I/O or result delivery failed. | Check paths, dependencies and output delivery. Inspect receipts before retrying a write. |
| 6 | The project is in use or a state, revision or transaction conflict occurred. | For `project_in_use`, check [lock status](#cmd-lock-status) and wait for the other command to finish. Recheck the relevant state before retrying. |
| 7 | A security or authorization boundary refused the operation. | Use the proper authority and location for the action. |
| 8 | Work needs continuation. | Retain the checkpoint and inspect the next action. |

<a id="checkpoints" name="checkpoints"></a>
### Budgets, checkpoints and external results

Budgeted commands can work in steps. CPU and elapsed-time options are measured in milliseconds; memory and scratch limits use MiB. A smaller per-step target can yield more checkpoints. It does not reduce the requested query or graph scope. When a run returns exit 8, preserve its external Work directory, sealed inputs and build binding. Inspect `work status`; use `work resume` when its prerequisites are available. A resumed command can return 8 again. `work prompt` provides inert handoff text for another operator or agent. `work export` and `work restore` transfer a sealed checkpoint across workspaces. Treat completed external result files, their sizes and hashes as part of the deliverable.

<a id="command-reference" name="command-reference"></a>
## 5. Command reference

Choose a task below. Each family starts with a linked index of its commands. The examples illustrate argument order. Replace sample IDs, revisions, actors, paths, input files and hashes with real values for your project. Examples that include `--dry-run` stop at a preview. An option name links to its full definition in chapter 6.

- [Discovery and project setup](#family-discovery) — Start with the installed interface, local environment and project inventory.
- [Artifacts, relations and lifecycle](#family-authoring) — Create or revise the normative records and their edges. Inspect the proposed effect before publication.
- [Search, traceability and validation](#family-inspection) — Choose a population, follow its dependencies and check its present state.
- [Documents, views and diagrams](#family-documents) — Build the document tree and publish a readable or graphical projection.
- [Implementation plans](#family-plans) — Maintain the plan and its entry tree, then read progress, context, coverage and impact.
- [Evidence, baselines and release readiness](#family-verification) — Record observations, capture a baseline and assess the intended release.
- [Changes, proposals and review](#family-changes) — Prepare operations and move a particular proposal revision through review and publication.
- [Bundles, export and import](#family-exchange) — Choose native transport when preserving a project or runtime, and interchange when another tool needs mapped data.
- [Merge and migration](#family-integration) — Reconcile independent revisions or explicitly change the project data format.
- [Analyzers and resumable Work](#family-runtime) — Run and inspect optional analysis, or continue an explicitly checkpointed operation.

<a id="family-discovery" name="family-discovery"></a>
### 5.1 Discovery and project setup

Start with the installed interface, local environment and project inventory.

- [`--help`](#cmd-help)
- [`version`](#cmd-version) or [`--version`](#alias-version)
- [`capabilities`](#cmd-capabilities)
- [**command**](#group-command) — Inspect the executable interface of this distribution.
  - [`describe`](#cmd-command-describe)
- [**schema**](#group-schema) — Inspect the local machine-readable schemas published by the build.
  - [`list`](#cmd-schema-list) · [`show`](#cmd-schema-show)
- [`init`](#cmd-init)
- [**project**](#group-project) — Inspect the identity and native inventory of a project.
  - [`inspect`](#cmd-project-inspect)
- [**environment**](#group-environment) — Inspect the prerequisites available for a command.
  - [`check`](#cmd-environment-check)
- [**config**](#group-config) — Inspect the effective project configuration.
  - [`show`](#cmd-config-show)
- [**lock**](#group-lock) — Check project use and inspect the writer lock.
  - [`status`](#cmd-lock-status)

<a id="group-command" name="group-command"></a>
#### Command group `command`

Inspect the executable interface of this distribution. Use `specroad command --help` to browse this level.

**Topics** · [`command describe`](#cmd-command-describe)

<a id="group-schema" name="group-schema"></a>
#### Command group `schema`

Inspect the local machine-readable schemas published by the build. Use `specroad schema --help` to browse this level.

**Topics** · [`schema list`](#cmd-schema-list) · [`schema show`](#cmd-schema-show)

<a id="group-project" name="group-project"></a>
#### Command group `project`

Inspect the identity and native inventory of a project. Use `specroad project --help` to browse this level.

**Topics** · [`project inspect`](#cmd-project-inspect)

<a id="group-environment" name="group-environment"></a>
#### Command group `environment`

Inspect the prerequisites available for a command. Use `specroad environment --help` to browse this level.

**Topics** · [`environment check`](#cmd-environment-check)

<a id="group-config" name="group-config"></a>
#### Command group `config`

Inspect the effective project configuration. Use `specroad config --help` to browse this level.

**Topics** · [`config show`](#cmd-config-show)

<a id="group-lock" name="group-lock"></a>
#### Command group `lock`

Check project use and inspect the writer lock. Use `specroad lock --help` to browse this level.

**Topics** · [`lock status`](#cmd-lock-status)

<a id="cmd-help" name="cmd-help"></a>
#### `specroad --help`

Start here on an unfamiliar installation. Append `--help` to any complete command or group, for example `specroad plan entry --help`. JSON help returns the same topic and its children, examples and options, which an agent can traverse by name.

**Usage** `specroad [command ...] (--help | -h) [options]`

**Examples**

```sh
specroad --help
specroad plan --help
specroad version --format json
```

**Equivalent spelling** · <a id="alias-h" name="alias-h"></a>`specroad -h`

| Positional argument | Meaning |
| --- | --- |
| `path` (optional, repeatable) | One or more words of the help topic. Omit for root help. |

**Inputs and effects.** Uses the installed command registry. Reads local self-description. Structured command ID `help`, result schema `help-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-version" name="cmd-version"></a>
#### `specroad version`

Record the version and build identity alongside an exported result or a support report. Two checkouts can report the same package version while describing different source builds.

**Usage** `specroad version [options]`

**Equivalent spelling** · <a id="alias-version" name="alias-version"></a>`specroad --version`

**Example**

```sh
specroad version --format json
```

**Inputs and effects.** Uses the active distribution. No project is required. Inputs: distribution metadata, runtime identity. Reads the selected inputs. Structured command ID `version`, result schema `version-info-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-capabilities" name="cmd-capabilities"></a>
#### `specroad capabilities`

Use the capability inventory before generating a workflow on another machine. Select a command by ID, then ask `command describe` for the request that this particular build accepts.

**Usage** `specroad capabilities [options]`

**Example**

```sh
specroad capabilities --format json
```

**Inputs and effects.** Uses the active distribution. No project is required. Inputs: command registry, distribution metadata. Reads the selected inputs. Structured command ID `capabilities`, result schema `capabilities-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-command-describe" name="cmd-command-describe"></a>
#### `specroad command describe`

Pass the registered command ID, for example `artifact.update`. The result includes the request schema, effects, accepted formats and invocation variants. Use it to construct and validate a structured request before asking a host to execute it.

**Usage** `specroad command describe <command> [options]`

**Example**

```sh
specroad command describe --format json version
```

| Positional argument | Meaning |
| --- | --- |
| `command` (required) | A canonical command ID or one quoted registered spelling. |

**Inputs and effects.** Uses the active distribution. No project is required. Inputs: command registry. Reads the selected inputs. Structured command ID `command.describe`, result schema `command-description-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-schema-list" name="cmd-schema-list"></a>
#### `specroad schema list`

Discover schema identities from the installed distribution. Save the identity you need and pass it to `schema show` when checking a generated input or result.

**Usage** `specroad schema list [options]`

**Example**

```sh
specroad schema list --format json
```

**Inputs and effects.** Uses the active distribution. No project is required. Inputs: distribution schemas. Reads the selected inputs. Structured command ID `schema.list`, result schema `schema-catalog-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-schema-show" name="cmd-schema-show"></a>
#### `specroad schema show`

Use a schema ID from `schema list`. Read required keys, types, enums and nested definitions in the returned schema. A document can satisfy its structural schema and still fail a live revision, relationship or authority check.

**Usage** `specroad schema show <schema_id> [options]`

**Example**

```sh
specroad schema show --format json json-envelope-v2
```

| Positional argument | Meaning |
| --- | --- |
| `schema_id` (required) | Published schema identity, as returned by schema list. |

**Inputs and effects.** Uses the active distribution. No project is required. Inputs: distribution schemas. Reads the selected inputs. Structured command ID `schema.show`, result schema `schema-document-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-init" name="cmd-init"></a>
#### `specroad init`

Choose a new project directory. SpecRoad selects the latest stable project schema supported by the installed build. The primary specification document and bundled profiles retain their own schema versions. Run `project inspect` inside the new root to see the project schema and native identities. To upgrade an existing project, use the [migration commands](#cmd-migrate-plan).

**Usage** `specroad init [<path>] [options]`

**Example**

```sh
specroad init --format json specroad-project
```

| Positional argument | Meaning |
| --- | --- |
| `path` (optional) | Destination directory for the new project. |

**Inputs and effects.** Requires a suitable destination and access to its parent directory. Inputs: distribution resources, target directory. Creates a new root at the selected destination. Write access: path. Structured command ID `init`, result schema `project-init-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-project-inspect" name="cmd-project-inspect"></a>
#### `specroad project inspect`

Start here when opening a checkout supplied by somebody else. Confirm the project identity and inventory before feeding IDs to a query or comparing it with another root.

**Usage** `specroad project inspect [options]`

**Example**

```sh
specroad project inspect --format json
```

**Inputs and effects.** Requires access to the selected project's metadata. Inputs: project configuration, current model, runtime metadata. Reads the selected inputs. Structured command ID `project.inspect`, result schema `project-inspect-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--profile`](#opt-profile)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

**Values in this command** · `--profile` (repeatable).

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-environment-check" name="cmd-environment-check"></a>
#### `specroad environment check`

Ask about the command you intend to run. Inspect individual checks for missing or unknown prerequisites such as a tool, input or publication capability. A successful discovery lookup alone does not grant write authority.

**Usage** `specroad environment check [options]`

**Example**

```sh
specroad environment check --format json
```

**Inputs and effects.** Requires access to the selected project's metadata. Inputs: runtime identity, distribution metadata. Reads the selected inputs. Structured command ID `environment.check`, result schema `environment-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--for-command`](#opt-for-command)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-config-show" name="cmd-config-show"></a>
#### `specroad config show`

Use this to explain why an operation selected a particular profile or limit. Record the effective value and its reported source before changing any project policy.

**Usage** `specroad config show [options]`

**Example**

```sh
specroad config show
```

**Inputs and effects.** Requires access to the selected project's metadata. Inputs: project configuration, resolved options. Reads the selected inputs. Structured command ID `config.show`, result schema `config-show-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--fail-on`](#opt-fail-on), [`--profile`](#opt-profile), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning) · `--profile` (repeatable).

[Back to Discovery and project setup](#family-discovery)

<a id="cmd-lock-status" name="cmd-lock-status"></a>
#### `specroad lock status`

Use this while another command is running. It observes the selected project without taking it over. Help, `version` and other project-free commands also remain available.

**Usage** `specroad lock status [options]`

**Example**

```sh
specroad lock status
specroad lock status --project ./my-project --format json
```

**Reading the result**

- `summary.project_use.state` is `busy` when the directory lock is occupied, `idle` when the probe succeeds, or `unknown` when the probe cannot determine the state. An observation never reserves the next turn.
- Linux may also expose `process_id`, `command`, requested `jobs` (null if omitted), `started_at` in UTC and `elapsed_seconds`. These are optional hints. A restricted `/proc` can hide them. The lock still works.
- `result` describes the existing writer record. A reader can keep the project busy with no writer record. Conversely, an interrupted write can leave a marker in an idle project. Keep the marker and follow the reported recovery instructions.

**How exclusivity works**

SpecRoad takes a nonblocking Linux lock on each live project directory, from selection through final output. No lock file is needed for a read-only project. Different paths to the same directory share a lock. A local diff reserves both copies and a merge reserves its live inputs. An existing bundle or sealed checkpoint alone needs no lock on its original project. An operation that returns to a live project must reserve it again.

A competing project command normally returns exit 6 with `CORE_CONFLICT` and `summary.preflight.reason` set to `project_in_use`. Neither `--force` nor `--force-owner` can bypass it. Existing writer and bootstrap diagnostics can give a more specific reason. An unavailable locking facility or a blocked bootstrap can return exit 5. Wait for the first command to finish and check its result before retrying. After an interrupted write, check the project and any request receipt before submitting a change again.

The operating system releases the lock when the last descriptor closes, including on process exit. Never remove an owner record or interrupt a process based on its displayed PID alone.

**Inputs and effects.** Requires access to the selected project's metadata. Inputs: runtime metadata. Reads the selected inputs. Structured command ID `lock.status`, result schema `project-lock-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

[Back to Discovery and project setup](#family-discovery)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-authoring" name="family-authoring"></a>
### 5.2 Artifacts, relations and lifecycle

Create or revise the normative records and their edges. Inspect the proposed effect before publication.

- [**artifact**](#group-artifact) — Create, read and revise typed project artifacts.
  - [`create`](#cmd-artifact-create) · [`show`](#cmd-artifact-show) · [`update`](#cmd-artifact-update)
- [**relation**](#group-relation) — Inspect, maintain and review links between project artifacts.
  - [`add`](#cmd-relation-add) · [`remove`](#cmd-relation-remove) · [`review`](#cmd-relation-review) · [`status`](#cmd-relation-status)
- [**lifecycle**](#group-lifecycle) — Change an artifact's declared lifecycle state.
  - [`transition`](#cmd-lifecycle-transition)
- [`format`](#cmd-format)

<a id="group-artifact" name="group-artifact"></a>
#### Command group `artifact`

Create, read and revise typed project artifacts. Use `specroad artifact --help` to browse this level.

**Topics** · [`artifact create`](#cmd-artifact-create) · [`artifact show`](#cmd-artifact-show) · [`artifact update`](#cmd-artifact-update)

<a id="group-relation" name="group-relation"></a>
#### Command group `relation`

Inspect, maintain and review links between project artifacts. Use `specroad relation --help` to browse this level.

**Topics** · [`relation add`](#cmd-relation-add) · [`relation remove`](#cmd-relation-remove) · [`relation review`](#cmd-relation-review) · [`relation status`](#cmd-relation-status)

<a id="group-lifecycle" name="group-lifecycle"></a>
#### Command group `lifecycle`

Change an artifact's declared lifecycle state. Use `specroad lifecycle --help` to browse this level.

**Topics** · [`lifecycle transition`](#cmd-lifecycle-transition)

<a id="cmd-artifact-create" name="cmd-artifact-create"></a>
#### `specroad artifact create`

Pick a typed record, then supply either a JSON draft or the allowed field switches. The command allocates identity and audit metadata. Read the created IDs from the published result before linking other records. The field tables below list the payload types and obligations.

**Usage** `specroad artifact create --actor-id <actor-id> --actor-type <actor-type> <artifact_type> [options]`

**Example**

```sh
specroad artifact create --actor-type human --actor-id author --input goal.json --dry-run goal
```

**Equivalent spelling** · <a id="alias-create" name="alias-create"></a>`specroad create`

| Positional argument | Meaning |
| --- | --- |
| `artifact_type` (required) | The artifact kind whose native field schema the input must satisfy. Choices: `assumption`, `capability`, `code_ref`, `component`, `configuration`, `content_block`, `decision`, `document`, `goal`, `interface`, `issue`, `milestone`, `need`, `release`, `requirement`, `risk`, `scenario`, `section`, `source`, `task`, `term`, `test`, `verification`, `view`. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `artifact.create`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--input`](#opt-input), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

Draft fields depend on the artifact kind. Use the [required fields by kind](#artifact-kinds) or open the alphabetical list below.

<details>
<summary>Show the 109 typed draft switches</summary>

- **A** · [`--acceptance-rationale`](#field-acceptance-rationale), [`--actor`](#field-actor), [`--actors`](#field-actors), [`--alternatives`](#field-alternatives), [`--anchor`](#field-anchor), [`--applicability`](#field-applicability), [`--attachments`](#field-attachments), [`--audience`](#field-audience)
- **B** · [`--block-kind`](#field-block-kind)
- **C** · [`--captured-at`](#field-captured-at), [`--columns`](#field-columns), [`--configuration-policy`](#field-configuration-policy), [`--consequences`](#field-consequences), [`--content-sha256`](#field-content-sha256), [`--context`](#field-context), [`--contract`](#field-contract), [`--contract-not-applicable`](#field-contract-not-applicable), [`--criticality`](#field-criticality)
- **D** · [`--decision`](#field-decision), [`--definition`](#field-definition), [`--description`](#field-description), [`--deviation-authority`](#field-deviation-authority), [`--deviation-conditions`](#field-deviation-conditions), [`--dimensions`](#field-dimensions), [`--display-id`](#field-display-id), [`--document-role`](#field-document-role), [`--done-criteria`](#field-done-criteria)
- **E** · [`--encoding`](#field-encoding), [`--end-line`](#field-end-line), [`--evidence-kinds`](#field-evidence-kinds), [`--evidence-slots`](#field-evidence-slots), [`--exceptions`](#field-exceptions), [`--excerpt`](#field-excerpt), [`--extensions`](#field-extensions), [`--external-identities`](#field-external-identities)
- **F** · [`--file-sha256`](#field-file-sha256), [`--filter`](#field-filter), [`--forbidden-synonyms`](#field-forbidden-synonyms), [`--formats`](#field-formats)
- **G** · [`--git-blob`](#field-git-blob), [`--git-commit`](#field-git-commit), [`--grouping`](#field-grouping)
- **I** · [`--impact`](#field-impact), [`--implementation-status`](#field-implementation-status), [`--issue-status`](#field-issue-status)
- **L** · [`--language`](#field-language), [`--language-policy-override`](#field-language-policy-override), [`--locator`](#field-locator)
- **M** · [`--main-flow`](#field-main-flow), [`--method`](#field-method)
- **N** · [`--name`](#field-name), [`--normative-force`](#field-normative-force)
- **O** · [`--object`](#field-object), [`--objective`](#field-objective), [`--oracle`](#field-oracle), [`--outcome`](#field-outcome), [`--owner`](#field-owner)
- **P** · [`--parent`](#field-parent), [`--path`](#field-path), [`--payload`](#field-payload), [`--permanent-status-reason`](#field-permanent-status-reason), [`--postconditions`](#field-postconditions), [`--preconditions`](#field-preconditions), [`--priority`](#field-priority), [`--probability`](#field-probability), [`--procedure`](#field-procedure), [`--provenance`](#field-provenance), [`--purpose`](#field-purpose)
- **R** · [`--rationale`](#field-rationale), [`--readiness-policy`](#field-readiness-policy), [`--reevaluation-condition`](#field-reevaluation-condition), [`--reference-kind`](#field-reference-kind), [`--relation-projections`](#field-relation-projections), [`--relations`](#field-relations), [`--render-policy`](#field-render-policy), [`--requirement-kind`](#field-requirement-kind), [`--resolution-criteria`](#field-resolution-criteria), [`--response`](#field-response), [`--responsibility`](#field-responsibility), [`--risk-status`](#field-risk-status)
- **S** · [`--scope`](#field-scope), [`--scope-descriptor`](#field-scope-descriptor), [`--selection`](#field-selection), [`--selection-sha256`](#field-selection-sha256), [`--sort`](#field-sort), [`--source-component`](#field-source-component), [`--source-kind`](#field-source-kind), [`--stakeholder`](#field-stakeholder), [`--start-line`](#field-start-line), [`--statement`](#field-statement), [`--subjects`](#field-subjects), [`--success-criterion`](#field-success-criterion), [`--symbol-hint`](#field-symbol-hint), [`--synonyms`](#field-synonyms)
- **T** · [`--tags`](#field-tags), [`--target-component`](#field-target-component), [`--target-date`](#field-target-date), [`--term`](#field-term), [`--test-identity`](#field-test-identity), [`--test-type`](#field-test-type), [`--text-direction`](#field-text-direction), [`--thresholds`](#field-thresholds), [`--timing`](#field-timing), [`--title`](#field-title), [`--trigger`](#field-trigger)
- **V** · [`--validation-method`](#field-validation-method), [`--validation-status`](#field-validation-status), [`--verification-plan-status`](#field-verification-plan-status), [`--verification-waiver`](#field-verification-waiver)

</details>

Example input for `goal.json`.

```json
{
  "title": "Offline setup",
  "statement": "Complete setup offline.",
  "owner": "product",
  "relations": [],
  "extensions": {}
}
```

Supply this file with --input. The authoring command allocates the identity. Field switches accept plain text for string fields and shell-quoted JSON for other field types.

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-artifact-show" name="cmd-artifact-show"></a>
#### `specroad artifact show`

Use the stable ID from creation or query to retrieve the current record. Capture its revision and any required content hash before editing. A title or display number does not identify a revision.

**Usage** `specroad artifact show <id> [options]`

**Example**

```sh
specroad artifact show --format json SR-GOAL-00000000000000000000000000
```

**Equivalent spelling** · <a id="alias-show" name="alias-show"></a>`specroad show`

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project artifacts, complete relation references. Reads the selected inputs. Structured command ID `artifact.show`, result schema `artifact-show-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-artifact-update" name="cmd-artifact-update"></a>
#### `specroad artifact update`

Address fields with JSON Pointers or provide an RFC 6902 JSON Patch using `--input`. Shell field edits preserve the order of `--set` and `--unset`. Preview both values and removals, especially when editing lists. Read the current revision again if the reported precondition changed.

**Usage** `specroad artifact update --actor-id <actor-id> --actor-type <actor-type> <target> [options]`

**Example**

```sh
specroad artifact update --actor-type human --actor-id author --set '/title="Updated"' --expected-revision 1 --dry-run SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `artifact.update`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--expected-revision`](#opt-expected-revision), [`--expected-sha256`](#opt-expected-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--input`](#opt-input), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--set`](#opt-set), [`--unset`](#opt-unset)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

**Values in this command** · `--set` (repeatable) · `--unset` (repeatable).

**Mutually exclusive** · `--input` / `--set` · `--input` / `--unset`.

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-relation-add" name="cmd-relation-add"></a>
#### `specroad relation add`

Start from the record that owns the outgoing edge. Use a legal relation kind and a target of the expected type. Inspect the resulting relation ID so a later review or removal can identify the exact edge.

**Usage** `specroad relation add --actor-id <actor-id> --actor-type <actor-type> --target <target> --type <type> <source> [options]`

**Example**

```sh
specroad relation add --actor-type human --actor-id author --type references --target SR-GOAL-00000000000000000000000000 --dry-run SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `source` (required) | Identity of the artifact that owns the relation. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `relation.add`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--target`](#opt-target), [`--type`](#opt-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--position`](#opt-position), [`--proposal-input`](#opt-proposal-input), [`--rationale`](#opt-rationale), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

**Values in this command** · `--rationale` (proposal and relation edits record the reason).

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-relation-remove" name="cmd-relation-remove"></a>
#### `specroad relation remove`

Read the relation from its source first. Bind its current digest and record the reason for removal. Check downstream coverage or impact if this was the only link supporting a requirement.

**Usage** `specroad relation remove --actor-id <actor-id> --actor-type <actor-type> --expected-sha256 <expected-sha256> --reason <reason> --relation-id <relation-id> <source> [options]`

**Example**

```sh
specroad relation remove --actor-type human --actor-id author --relation-id REL-00000000000000000000000000 --reason 'Explicit removal' --expected-sha256 0000000000000000000000000000000000000000000000000000000000000000 --dry-run SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `source` (required) | Identity of the artifact that owns the relation. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `relation.remove`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-sha256`](#opt-expected-sha256), [`--reason`](#opt-reason), [`--relation-id`](#opt-relation-id)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-relation-review" name="cmd-relation-review"></a>
#### `specroad relation review`

Review the actual relation and its bound endpoints. Supply the decision and evidence required by the intent. Check `relation status` after an endpoint changes to see whether the earlier review still applies.

**Usage** `specroad relation review --actor-id <actor-id> --actor-type <actor-type> [<source>] [options]`

**Example**

```sh
specroad relation review --input intent.json --actor-type human --actor-id author --dry-run
```

<a id="review-a-set"></a>
**Confirm several relations in one transaction.** Use this when a human
can assess related statements together. To reject a relation or resolve an
existing rejection, use the individual review above with the current source
revision or SHA-256, relation ID, decision and reason.

1. Copy the actual relation IDs from `specroad relation status --format json`.
   Inspect the exact set before deciding. The following IDs illustrate
   two chapters in a document.

```sh
specroad relation status \
  --review-set REL-00000000000000000000000001 \
  --review-set REL-00000000000000000000000002 \
  --format json > ../inspection.json
jq '.result.observation.review_set' ../inspection.json
```

2. Check the command status and diagnostics. Read the stored relations,
   rationales, selected decisions and history in `selection.relations`.
   Match each source and target by `artifact_id` in `selection.artifacts`.
   Check the statements, revisions, content and context hashes and the
   active rules. Preserve the original inspection. Leave any row with
   `requires_individual_resolution: true` out of the confirmations.
   For example, a reviewer can confirm chapter two while a rejection
   of chapter one remains in force. To resolve that rejection, use the
   individual review command above. Both decisions stay in the history.

   Read `selection.ai_findings` separately. Each stored AI observation
   appears once, with its producer, origin, time, result, run context,
   evidence ID, artifact hash and the matching relation IDs. The evidence
   is either an endpoint or names both endpoints as subjects. Matching IDs
   alone cannot establish that the finding still applies. These rows can
   include old observations. They neither count as human decisions nor
   satisfy a check in this view. For run details use `relation status
   --explain` separately with the evaluation and original input files.

3. Save a separate `../review.json`. Copy **every displayed ID** and
   the actual `selection_sha256` from the inspection. In `confirmations`,
   list only the IDs the reviewer explicitly accepts. This example leaves
   the second chapter undecided. To confirm both, add a second object
   with its own ID, decision and reason.

```json
{
  "format_version": "relation-review-set-v1",
  "displayed_ids": ["REL-00000000000000000000000001", "REL-00000000000000000000000002"],
  "selection_sha256": "<copy the 64 lowercase hex characters from review_set>",
  "confirmations": [
    {
      "relation_id": "REL-00000000000000000000000001",
      "decision": "confirmed",
      "reason": "The opening chapter defines the terms used in this document."
    }
  ]
}
```

4. Have the host authenticate the human decision for this exact view,
   selection, reviewer and request ID. Use the same values when submitting.
   The writer checks the entire view again under the project lock.

```sh
specroad relation review --input ../review.json --actor-type human \
  --actor-id reviewer --request-id review-17 --format json
```

**Host requirement.** A standalone invocation without a trusted reviewer
can inspect a set but cannot confirm it. A Python host passes
`QualificationServices(relation_reviewer=ReviewVerifier(id, version, check))`
as `restore_services` to `InvocationContextBuilder` alongside its normal
`publication_authority`. The callback `check(selection, claim)` receives
detached JSON objects. The claim contains the four input fields with both
lists sorted by relation ID, plus `reviewer` (the actor object) and
`request_id`. Verify the original human assent independently for the whole
claim and the displayed project state on every call. Return a
`ReviewVerification` binding `input_sha256` to the canonical selection and
`review_sha256` to the canonical claim. Both use JCS and SHA-256. The
`authenticated_human` and `current` results must both be true. Never grant
these from a file, an actor label or a digest alone. Even `--dry-run`
requires this verifier. Force and proposal redirection are unavailable
for sets.

Read `result.outcome.audit.operations` for the individual review IDs,
decisions, reviewers, timestamps and reasons. The first operation carries
the shared `review_set` binding. The whole request commits together.
After a confirmed write, retry an identical request with its original ID
to recover the receipt. Changing a reason, reviewer or chosen ID under
that request ID causes a conflict. For an interrupted transaction, stop
and follow the project's recovery instructions. A partially written file
cannot establish approval. If any displayed or undisplayed relation,
history, evidence or active rule changed before submission, inspect again
and obtain a fresh decision with a new request ID. Recreate any inspection
that predates the AI findings field.

Run `release readiness` with `--explain` to see which reviews, artifact
approvals, risk decisions and technical checks remain open. Confirming a
mitigation link leaves the risk open until its own decision is recorded
and authenticated. A later test run must provide its own evidence.

| Positional argument | Meaning |
| --- | --- |
| `source` (optional) | Identity of the artifact that owns the relation. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `relation.review`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--comment`](#opt-comment), [`--decision`](#opt-decision), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--expected-revision`](#opt-expected-revision), [`--expected-sha256`](#opt-expected-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--input`](#opt-input), [`--proposal-input`](#opt-proposal-input), [`--reason`](#opt-reason), [`--relation-id`](#opt-relation-id), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

**Values in this command** · `--decision` (review commands record the decision taken).

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-relation-status" name="cmd-relation-status"></a>
#### `specroad relation status`

Use this when an edge appears in a trace but its review may have expired. Inspect review state and bindings for the selected identity before relying on the edge in an approval or readiness decision.

**Usage** `specroad relation status [<id>] [options]`

**Example**

```sh
specroad relation status
specroad relation status "$REQ_ID" --explain
```

**Inspect a review set.** Repeat [`--review-set`](#opt-review-set) with one
explicit relation ID per option. Omit the positional artifact ID and
`--explain` with its evaluation options. The command reads the full
project and its historical reservations, then reports on the named edges.
The JSON field `result.observation.review_set` contains the exact view and
its digest. Keep it for [individual decisions in one transaction](#review-a-set).

<a id="relation-check-inputs"></a>

**Can I keep a check after editing a requirement?** Read the formal review
and the evidence separately. A reviewer can confirm the relation even when a
test fails. A passing run cannot confirm a relation on a reviewer's behalf.
`--explain` shows the original actor, time, record, reasons and next actions.
An ID filters incoming and outgoing rows. It never shrinks the check inventory.

**Before a run**, ask for the complete check inputs. The following example
uses `jq` and an existing directory named `measured` outside the project.

```sh
specroad relation status --explain --format json > ../scope.json
jq -ce '.result.observation.explanation.check_inputs | select(.checks | length > 0)' \
  ../scope.json > ../measured/specroad-checks-v1.json
```

Use the same `--configuration ID` throughout if the product is configured.
Stop on an unexpected diagnostic or missing inputs. The runner must actually
use the indicated check slice and verify the corresponding model values.
Include this file under that exact logical name in the evaluation manifest
along with every other consumed input, such as the build and external rules.
Preserve the descriptor, byte originals, role inventory and recorded Evidence.
An inventory for a run consuming just the index and one executable could be

```json
{"format_version":"verification-files-v1","root":"../measured","roles":{"specroad-checks-v1.json":"input","bin/product":"input"}}
```

Resolve `root` from the command's working directory. Keep the report, selection
metadata and results out of the measured files. This command runs no tests.

**After a change**, prepare the current inputs the same way in a different
directory. Supply the preserved and current evaluations, each with its own
inventory. The current descriptor must reflect the actual obligations. Never
invent a run or edit the original to make it match.

```sh
specroad relation status "$REQ_ID" --explain \
  --evaluation ../current.json --evaluation-inputs ../current-files.json \
  --original-evaluation ../original.json --original-evaluation-inputs ../original-files.json \
  --format json
```

Read `result.observation.explanation.rows[]`. Each row has `formal_review`
and `verification`. Follow `verification.checks[].changes[].path` from the
relation to the changed input. Inspect `evidence` for each original result,
including additional failures. `counts` totals the visible rows once per axis.

**Example.** A requires a positive quantity. B depends on A. C checks a
separate export. Each has one `verified_by` relation. Changing A to accept
zero affects A directly and B through its `depends_on` link. With the
original inputs available and all other measured files unchanged, C can keep
its passing observation. The three checks yield two `recheck` decisions
and one `reusable` decision. The dependency link itself is `not_applicable`
for verification. Inspect B's path to see the link and A's ID. Moving a
source section down one line without changing any measured input leaves
the comparison intact. Editing a stored relation position changes its content.

To list affected checks across the project, omit the ID filter and save
the comparison JSON as `../comparison.json`. An ID filter on A alone
can hide B's verification relation.

```sh
jq -r '.result.observation.explanation.rows[]
  | select(.verification.status == "recheck" or .verification.status == "failed")
  | [.source_id, .target_id, .verification.status, (.verification.reasons | join(","))]
  | @tsv' ../comparison.json
```

Read all four counts independently. `formal_review` tracks the formal
relation decision. Under `verification.observed`, `professional_review`
groups evidence attributed to people or AI, and `technical` groups tool,
CI and monitoring evidence. Each shows `absent` for no evidence of that
kind, `historical` for past evidence only, `failed` for a relevant failure,
`passed` for positive coverage of all expected runs, or `incomplete` for
other partial results. A passed AI review can coexist with a failed test
and a rejected formal decision. Neither observation grants approval.
Check `verification.status` separately for the next action. An invalid
input elsewhere in a measured index can block reuse even in a filtered
report. Preserve the originals and correct the current input before retrying.

| Verification status | What to do |
| --- | --- |
| `reusable` | Keep the original proof for this check. All required inputs and passing observations match. |
| `global_only` | Keep it only for the identical global state. A later report cannot supply missing historical inputs. |
| `recheck` | Resolve missing inputs or repeat the affected check. Review the reasons and missing run IDs first. |
| `failed` | Investigate the failure even if another run passed. |
| `not_applicable` | The relation has no verification obligation. Inspect the formal review separately. |

Match the subject, contract, test and check IDs before comparing runs.
For a direct `verified_by` link to a test, the test ID fills both the
contract and test fields and the check ID is `overall`. A separate
verification contract can refer to the same test under a different check
ID. Evidence for that slot cannot satisfy the direct link just because
the test ID matches.

A `reusable` observation from a different product state still belongs to
its original run. The ordinary run report lists it as `historical_other_state`
and can still report a missing run for the current state.

Only the named check index permits comparison by slice. All other measured
files must match byte for byte. Preserve evidence of what the runner actually
consumed. SpecRoad can check declared bindings but cannot authenticate an
external execution. Exit status still follows the relation policy, including
`--strict` and `--fail-on`. A zero exit code alone says nothing about a
check passing. This read leaves signatures, coverage, readiness and plan
bindings untouched.

| Positional argument | Meaning |
| --- | --- |
| `id` (optional) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: current project inputs, native integrity checks. Reads the selected inputs. Structured command ID `relation.status`, result schema `acceptance-read-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--review-set`](#opt-review-set), [`--explain`](#opt-explain), [`--configuration`](#opt-configuration), [`--evaluation`](#opt-evaluation), [`--evaluation-inputs`](#opt-evaluation-inputs), [`--original-evaluation`](#opt-original-evaluation), [`--original-evaluation-inputs`](#opt-original-evaluation-inputs), [`--fail-on`](#opt-fail-on), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-lifecycle-transition" name="cmd-lifecycle-transition"></a>
#### `specroad lifecycle transition`

Request a specific lifecycle state for the target and explain why it is appropriate. State changes can require current evidence or a human decision. Read the recorded transition and outstanding diagnostics before treating the target as ready.

**Usage** `specroad lifecycle transition --actor-id <actor-id> --actor-type <actor-type> --reason <reason> --to <to> <target> [options]`

**Example**

```sh
specroad lifecycle transition --actor-type human --actor-id author --to proposed --reason 'Explicit transition' --dry-run SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `lifecycle.transition`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--reason`](#opt-reason), [`--to`](#opt-to)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--expected-revision`](#opt-expected-revision), [`--expected-sha256`](#opt-expected-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Artifacts, relations and lifecycle](#family-authoring)

<a id="cmd-format" name="cmd-format"></a>
#### `specroad format`

Use `--check` to find representation drift. If rewriting is appropriate, preview the normalization and publish it with the normal writer controls. Formatting preserves the distinction between representation and a semantic edit.

**Usage** `specroad format [options]`

**Examples**

```sh
specroad format --actor-type human --actor-id author --dry-run
specroad format --check
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current mutable json, native writer. Publishes normative project changes through the native writer. Structured command ID `format`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--check` | Requires readable project data. Inputs: complete current mutable json. Reads the selected inputs. Result `format-check-v1`. |

**Options for this command**

- Optional · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--as-proposal`](#opt-as-proposal), [`--check`](#opt-check), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Artifacts, relations and lifecycle](#family-authoring)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-inspection" name="family-inspection"></a>
### 5.3 Search, traceability and validation

Choose a population, follow its dependencies and check its present state.

- [`query`](#cmd-query)
- [`trace`](#cmd-trace)
- [`why`](#cmd-why)
- [`impact`](#cmd-impact)
- [`diff`](#cmd-diff)
- [**configuration**](#group-configuration) — Evaluate the artifact selection of a configuration.
  - [`evaluate`](#cmd-configuration-evaluate)
- [**roadmap**](#group-roadmap) — Explain the relationship between goals, milestones and their supporting work.
  - [`explain`](#cmd-roadmap-explain)
- [`validate`](#cmd-validate)
  - [Monitor a running validation](#validation-progress)
  - [Reuse verified validation work](#validation-cache)
- [`lint`](#cmd-lint)

<a id="group-configuration" name="group-configuration"></a>
#### Command group `configuration`

Evaluate the artifact selection of a configuration. Use `specroad configuration --help` to browse this level.

**Topics** · [`configuration evaluate`](#cmd-configuration-evaluate)

<a id="group-roadmap" name="group-roadmap"></a>
#### Command group `roadmap`

Explain the relationship between goals, milestones and their supporting work. Use `specroad roadmap --help` to browse this level.

**Topics** · [`roadmap explain`](#cmd-roadmap-explain)

<a id="cmd-query" name="cmd-query"></a>
#### `specroad query`

Filter before projecting columns. Ask for `--select /title` when listing titles, retain IDs for follow-up and read the reported total before advancing the offset. Use the same filter and sort for each page.

**Usage** `specroad query [options]`

**Examples**

```sh
specroad query --project project --type requirement --owner team-a --limit 100 --format json
specroad query --project project --filter filter.json --select /title --sort title:desc
specroad query --type goal --limit 10 --format json
```

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project artifacts, explicit query and srx inputs. Reads the selected inputs. Structured command ID `query`, result schema `artifact-query-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--evaluation`](#opt-evaluation), [`--filter`](#opt-filter), [`--full-text`](#opt-full-text), [`--has-relation`](#opt-has-relation), [`--implementation-status`](#opt-implementation-status), [`--limit`](#opt-limit), [`--maturity`](#opt-maturity), [`--missing-relation`](#opt-missing-relation), [`--offset`](#opt-offset), [`--owner`](#opt-owner), [`--release`](#opt-release), [`--select`](#opt-select), [`--sort`](#opt-sort), [`--tag`](#opt-tag), [`--type`](#opt-type), [`--verification-plan-status`](#opt-verification-plan-status), [`--verification-result`](#opt-verification-result)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--filter` (query reads a working-directory-relative SRX filter file, repeatable) · `--full-text` (repeatable) · `--has-relation` (repeatable) · `--implementation-status` (query filters by recorded implementation status, repeatable) · `--maturity` (repeatable) · `--missing-relation` (repeatable) · `--owner` (query filters by owner, repeatable) · `--release` (repeatable) · `--select` (repeatable) · `--sort` (query uses repeatable ordering criteria, repeatable) · `--tag` (repeatable) · `--type` (repeatable) · `--verification-plan-status` (query filters by recorded verification planning status, repeatable) · `--verification-result` (repeatable).

Repeat one filter to select any of its values. Different filters and SRX filter files are combined with AND. Relative --filter paths start at the working directory. Paging follows selection and sorting; total counts every match.

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-trace" name="cmd-trace"></a>
#### `specroad trace`

Choose the starting ID, direction relative to that ID, and the number of edges to follow. Use depth zero for the starting level. Record explicit boundaries when citing the result in a review.

**Usage** `specroad trace --depth <depth> --direction <direction> <id> [options]`

**Examples**

```sh
specroad trace SR-REQ-00000000000000000000000001 --direction out --depth 3 --step-wall-ms 1 --metrics
specroad trace --direction both --depth 3 --format json SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project artifacts, complete relation references, explicit trace scope. Reads the selected inputs. Structured command ID `trace`, result schema `artifact-trace-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--depth`](#opt-depth), [`--direction`](#opt-direction)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--direction` (in / out / both).

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-why" name="cmd-why"></a>
#### `specroad why`

Use this to find every shortest path to reachable goals, needs and sources within the configured trace depth. Follow the returned record and relation IDs to read the original rationale.

**Usage** `specroad why <id> [options]`

**Example**

```sh
specroad why --format json SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project artifacts, complete relation references, configured trace depth. Reads the selected inputs. Structured command ID `why`, result schema `artifact-why-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-impact" name="cmd-impact"></a>
#### `specroad impact`

Start at the artifact whose content will change. Use affected IDs to choose which downstream records, reviews or evidence to revisit. Rerun after publishing the change if the graph itself changed.

**Usage** `specroad impact <id> [options]`

**Example**

```sh
specroad impact --format json SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project artifacts, complete relation review history. Reads the selected inputs. Structured command ID `impact`, result schema `artifact-impact-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-diff" name="cmd-diff"></a>
#### `specroad diff`

Choose a concrete comparison source. Look at semantic differences for each identity, including relation or membership changes, before deciding whether derived evidence remains usable. Record the Git revision or exact comparison project used.

**Usage** `specroad diff --against <against> [options]`

**Examples**

```sh
specroad diff --project project --against HEAD --format json
specroad diff --project current --against before --against-kind local --format json
specroad diff --against . --against-kind local --format json
```

**Inputs and effects.** Requires readable project data. Inputs: current comparison source, same project comparison base. Reads the selected inputs. Structured command ID `diff`, result schema `artifact-diff-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--against`](#opt-against)
- Optional · [`--against-kind`](#opt-against-kind), [`--configuration`](#opt-configuration)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--against-kind` (git / local / bundle / baseline).

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-configuration-evaluate" name="cmd-configuration-evaluate"></a>
#### `specroad configuration evaluate`

Select a configuration record by stable ID to resolve the population to which its rules apply. Inspect selection boundaries and unresolved references before using that result as a verification scope.

**Usage** `specroad configuration evaluate <configuration_id> [options]`

**Example**

```sh
specroad configuration evaluate --format json SR-CFG-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `configuration_id` (required) | Identity of the configuration whose selection should be evaluated. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project artifacts, selected configuration chain, stored strong relations. Reads the selected inputs. Structured command ID `configuration.evaluate`, result schema `configuration-evaluation-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-roadmap-explain" name="cmd-roadmap-explain"></a>
#### `specroad roadmap explain`

Use roadmap context when explaining why an item belongs on the roadmap. Inspect the supporting links and their current records before changing scheduling or scope.

**Usage** `specroad roadmap explain <id> [options]`

**Example**

```sh
specroad roadmap explain --format json SR-GOAL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, configured project inventory, complete relation references, configured trace depth. Reads the selected inputs. Structured command ID `roadmap.explain`, result schema `roadmap-explain-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-validate" name="cmd-validate"></a>
#### `specroad validate`

Run from the intended root for a project-wide result. Individual IDs, a change set or partial mode restrict the claim you can make. Read diagnostics, scope and completeness before deciding a gate has passed.

**Usage** `specroad validate [<id>] [<additional_ids>...] [--code-root DIR] [--jobs N] [--cache off|read|read-write] [--cache-dir DIR] [--progress auto|off|always] [--status-file FILE] [options]`

**Examples**

```sh
specroad validate --strict --format json
specroad validate --jobs 4 --strict --format json
specroad validate --partial
```

The first two commands check the same project. The second allows up to four local workers on a multi-core machine. For identical inputs and execution context, both produce the same validation report, including checked IDs, source hashes and diagnostic order, and return the same exit code. Neither command runs the tests described by the evidence.

If the model and code live in separate directories, use `specroad validate --project model --code-root checkout --strict --format json` from their parent directory. [Selecting the checkout](#code-root) applies to full validation, a list of IDs and change selection. The Git base for `--changed-only` still describes the model. A code-only edit outside the model may leave that selection empty. Run full validation to check every reference. `--partial` checks a partial bundle and cannot use `--code-root`.

SpecRoad can distribute six kinds of work. Each phase has its own minimum workload and uses at most the requested number of workers.

1. **Artifact checks.** With at least 512 native JSON artifacts and two available CPUs, workers can check file SHA-256 hashes, JSON syntax, profile rules for required, forbidden and allowed field values, schemas and field types, local relation fields, language declarations against project policy, and Markdown in prose and admonition blocks. Each worker receives at least 256 artifacts. For example, 600 artifacts and `--jobs 4` allow two workers for this phase. Workers also identify active requirements and prepare their normalized language tags. The main process checks the combined set for mixed languages. Historical requirements still get individual language checks.

   The same pass collects field references and prepares manifest entries, relation hashes and review contexts. The file hash covers the original bytes. The manifest hash for an artifact covers its canonical JSON. The review context covers the fields relevant to a review. For example, reformatting JSON can change the file hash without changing the other two. The main process still resolves each target and checks its type.
2. **Markdown plans.** With at least two plan files totaling 128 KiB or more, workers can parse files independently. SpecRoad compares sections and source positions with the initial read, then checks IDs and links across the complete project.
3. **SRX profile rules.** Independent rules can run concurrently over the same full graph and configuration. This requires at least two rules and an average of 256 rule and subject combinations per worker. SpecRoad limits this phase to four workers and further reduces concurrency for large graphs to limit memory use.
4. **Formal requirement checks.** With at least 32 candidates per worker, SpecRoad can distribute local checks for requirements in `in_review` or `approved`. Each proposed approval changes only that requirement in the hypothetical check. SpecRoad still verifies the applicable minimum relations, verification subjects and interface targets individually. A successful check grants no approval.
5. **Relation reviews.** With at least 2,048 eligible relations and two available CPUs, workers can compare each relation and both endpoints with the hashes in its review history. Each worker handles at least 1,024 relations between loaded native JSON artifacts. SpecRoad still checks the structure, selects the latest matching review, and handles rejections and forced changes centrally.
6. **Stored evidence.** Even on smaller projects, SpecRoad can distribute multiple evidence records after checking run identities across the whole snapshot. Each process reuses verification contract data and hashes within this invocation. Every record still gets its own subject, check, configuration and freshness comparisons.

SpecRoad balances larger batches using source sizes, review history lengths or evidence subject counts. The main process resolves references, checks the graph and project-wide language rules, and verifies that the sources are still current. When a worker reports a finding, SpecRoad reproduces it at the usual validation stage. If a batch fails or its results cannot be verified, the affected phase runs again in serial order. Partial bundles, empty selections and projects with migrated history keep their existing validation paths.

Use the default `--jobs 1` for small projects. Start with `--jobs 2` if memory is tight. Extra processes need memory and startup time. Even with one worker, SpecRoad can reuse parsed artifacts and hashes within a single run when the path and original bytes match. For formal checks, SpecRoad prepares the common graph and sorted source hashes once per matching input set. Each candidate keeps its own input hash and review requirements. By default it writes no cache files. Each new invocation reads the project again.

<a id="validation-progress" name="validation-progress"></a>
**Monitor a running validation**

**In a terminal.** Run this from your project directory. The shell saves stdout as a JSON report in a new temporary file and prints its path. Follow the current phases, active jobs and elapsed time on stderr.

```sh
report=$(mktemp) || exit 1
echo "$report"
specroad validate --jobs 6 --progress always --format json > "$report"
```

The default `--progress auto` displays updates when stderr is a terminal. Choose `always` for redirected logs or `off` to suppress updates. `--quiet` suppresses the display even with `always`. A requested status file stays active.

**From a script.** Choose a **new filename for each invocation** in an existing private directory outside the project, bound code checkout and active cache and trust directories. On POSIX, use a directory you own with mode `0700` and no symlinks. Relative paths start at the caller's working directory. The usual restrictions on external writes in partial projects apply.

This example assumes the system temporary directory is outside those inputs. It prints the monitor path before starting. You can reopen that file in another terminal once preflight has finished. The Python check requires a complete, successful report, the matching exit code and a successful final snapshot. It rejects forced and partial outcomes even with exit 0.

```sh
monitor=$(mktemp -d) || exit 1
echo "$monitor/status.json"
rc=0
specroad validate --jobs 6 --quiet --format json \
  --status-file "$monitor/status.json" > "$monitor/report.json" || rc=$?
python3 - "$monitor" "$rc" <<'PYTHON'
import json
from pathlib import Path
import sys

directory, code = Path(sys.argv[1]), int(sys.argv[2])
try:
    status = json.loads((directory / "status.json").read_bytes())
    report = json.loads((directory / "report.json").read_bytes())
    passed = (status["kind"] == "validation-progress-v1"
              and status["format_version"] == "1.0.0"
              and status["state"] == "succeeded"
              and status["exit_code"] == code == 0
              and report["command"] == "validate"
              and report["status"] == "success"
              and report["summary"]["complete"] is True)
    print(status["run_id"], status["state"], status["completed"])
except (OSError, ValueError, KeyError, TypeError) as error:
    print("Cannot verify validation output", error, file=sys.stderr)
    sys.exit(code or 1)
sys.exit(0 if passed else (code or 1))
PYTHON
```

Inspect `report.json` in the same directory for the checks and diagnostics. Keep the report and status file together for that invocation. A live reader should reopen the path for every sample because the writer replaces the file atomically. Remember the first `run_id` and reject observations for a different invocation.

An occupied name is a conflict (exit 6). An unsafe location is rejected (exit 7). Delivery errors can end the command with exit 5. Leave the file and its directory untouched until the process exits. SpecRoad stops updating a file it detects has been replaced, even if the new copy has identical contents. If the progress stream fails, the command reports a delivery failure and marks the status file as failed when it can still write safely.

| Field in the UTF-8 JSON snapshot | How to interpret it |
| --- | --- |
| `kind`, `format_version`, `run_id` | Check for `validation-progress-v1` and `1.0.0`. Match the same run ID across observations. |
| `heartbeat_unix_ns`, `elapsed_ns`, `last_progress_ns` | The heartbeat gives Unix time in nanoseconds. Both other fields count nanoseconds from the monotonic start. The last confirmed advance is `null` until work advances. Subtract it from elapsed time to measure inactivity. |
| `active_jobs`, `active` | Count of running worker tasks and a list of active phases. Each entry has `phase`, confirmed `done` and `total` (possibly `null`). Only positive totals have an integer `percent`. A phase with work remaining may include `estimated_remaining_ns` after at least three advances spanning at least one second from the start of the phase. An idle heartbeat cannot create or change the estimate. |
| `completed` | Finished phases mapped to confirmed counts. Verified cache hits and recomputed units count once. When a worker result is discarded, only the accepted retry counts. Phases can overlap and use different units, so never sum them into an overall percentage. |
| `state`, `exit_code` | A running snapshot has a `null` exit code. `succeeded` follows successful report delivery. `forced` and `partial` do not certify a pass even with exit 0. `failed` carries the error code. A caught interruption yields `interrupted` and 130. |

The parent publishes an initial snapshot, at most one periodic update per second and a final snapshot. A heartbeat can advance while a single unit is still running. A killed process may leave `running` indefinitely. Use the actual command exit and final report for decisions. The status file cannot resume work or prove acceptance.

<a id="validation-cache" name="validation-cache"></a>
**Reuse verified validation work across runs**

Run these commands from the same project directory. Choose a dedicated private directory outside the model and any code checkout. The first command requests publication after successful validation. The second can reuse work without writing. The third is the baseline for comparison.

```sh
specroad validate --strict --cache read-write --cache-dir ../validation-cache --format json
specroad validate --strict --cache read --cache-dir ../validation-cache --format json
specroad validate --strict --cache off --format json
```

SpecRoad determines the requested scope, reads the current files, checks reference targets and conflicting evidence runs, and makes a fresh validation decision on every run. A changed record or dependency can cause a miss even when the file size and timestamp match.

Evidence has two levels of reuse. If you edit a plan or a verification contract, SpecRoad can still reuse the schema and field checks for an unchanged evidence file. Its path, identity, exact bytes and role as a relation endpoint must still match. The `artifacts` and `contexts` phases count this work. The separate `evidence` phase checks the assessment against the current plan and the exact records named as subjects. A plan edit triggers fresh assessments. Changing a requirement, test or contract triggers fresh assessments for evidence that names it. A file hit alone never confirms that evidence is current.

For example, moving a reference from one requirement to another invalidates local checks for the edited source and both affected targets. This also applies when other references still point to both targets. Changing an inherited configuration, a profile, the selected code checkout, the tool build or the snapshot format can invalidate the whole snapshot. SpecRoad checks locks, external sources and authorization again, including on a warm run. If a custom host service has no supported binding, validation runs without persistent reuse.

You can combine caching with `--jobs`, explicit IDs or a valid changed-only selection. Use the same selection when comparing reports. On an extracted partial bundle, use `validate --partial`. In this scope `--cache read` recomputes the checks without using persistent entries. The read-only boundary rejects `--cache read-write`.

Only the explicit cache write mode publishes cache files. Treat `specroad-validation-v1.json` as private project data. On supported POSIX systems use a directory owned by your account with mode `0700` and no symlinks. The writer also records a digest keyed by the absolute cache path under `$XDG_STATE_HOME/specroad-validation-v1/` (default `$HOME/.local/state/specroad-validation-v1/`). Protect this independent directory and keep it outside the cache and both source trees. Never import trust files from another workspace. To discard cached work, remove the snapshot. Concurrent writers can cause a miss, so use a separate directory for each writer.

The snapshot and its 32-byte receipt share one size limit. The limit is the smallest of the profile's cache allowance (32 MiB for `constrained` or 128 MiB for `standard`), one eighth of the memory budget and the scratch budget. A snapshot above that limit is skipped. A write that would exceed it leaves the previous snapshot in place.

With an explicit mode, inspect `summary.validation_cache` in JSON. `status` describes availability, `published` confirms a successful write and `phases` reports work counts, hits, recomputations and fallback reasons for instrumented phases. A loaded snapshot may have zero hits. Missing, incompatible, untrusted or oversized data triggers fresh checks. If publication fails, check directory ownership, permissions, overlap and the resource profile. The validation result and exit code still describe the requested checks.

| Positional argument | Meaning |
| --- | --- |
| `id` (optional) | Identity of the item to inspect in the selected scope. |
| `additional_ids` (optional, repeatable) | Additional artifact identities in the explicit validation scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, verified model inputs. Reads the selected inputs. Structured command ID `validate`, result schema `model-validation-v1`.

**Output formats** · `pretty`, `json`, `sarif`. Default `pretty`.

**Options for this command**

- Optional · [`--against`](#opt-against), [`--cache`](#opt-cache), [`--cache-dir`](#opt-cache-dir), [`--changed-only`](#opt-changed-only), [`--configuration`](#opt-configuration), [`--fail-on`](#opt-fail-on), [`--jobs`](#opt-jobs), [`--partial`](#opt-partial), [`--progress`](#opt-progress), [`--status-file`](#opt-status-file), [`--strict`](#opt-strict)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--fail-on` (error / warning) · `--cache` (off / read / read-write) · `--progress` (auto / off / always).

**Mutually exclusive** · `--against` / `--partial` · `--changed-only` / `--partial`.

[Back to Search, traceability and validation](#family-inspection)

<a id="cmd-lint" name="cmd-lint"></a>
#### `specroad lint`

Use lint to find quality and policy concerns in an otherwise readable project. Select a failure threshold appropriate to the workflow and retain finding codes and artifact IDs for remediation.

**Usage** `specroad lint [<ids>...] [options]`

**Example**

```sh
specroad lint
```

| Positional argument | Meaning |
| --- | --- |
| `ids` (optional, repeatable) | Artifact identities to include in this run. |

**Inputs and effects.** Requires readable project data. Inputs: complete current sources, native rule dependencies. Reads the selected inputs. Structured command ID `lint`, result schema `native-lint-v1`.

**Output formats** · `pretty`, `json`, `sarif`. Default `pretty`.

**Options for this command**

- Optional · [`--against`](#opt-against), [`--changed-only`](#opt-changed-only), [`--fail-on`](#opt-fail-on), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Search, traceability and validation](#family-inspection)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-documents" name="family-documents"></a>
### 5.4 Documents, views and diagrams

Build the document tree and publish a readable or graphical projection.

- [**document**](#group-document) — Create and render structured documents.
  - [`create`](#cmd-document-create)
- [**section**](#group-section) — Edit a document's section hierarchy.
  - [`add`](#cmd-section-add) · [`move`](#cmd-section-move) · [`remove`](#cmd-section-remove)
- [**block**](#group-block) — Edit the content blocks of a document section.
  - [`add`](#cmd-block-add) · [`update`](#cmd-block-update) · [`remove`](#cmd-block-remove)
- [**view**](#group-view) — Define and render a named project view.
  - [`create`](#cmd-view-create) · [`render`](#cmd-view-render)
- [`render`](#cmd-render)
- [`diagram`](#cmd-diagram)

<a id="group-document" name="group-document"></a>
#### Command group `document`

Create and render structured documents. Use `specroad document --help` to browse this level.

**Topics** · [`document create`](#cmd-document-create) · [`document render`](#cmd-render)

<a id="group-section" name="group-section"></a>
#### Command group `section`

Edit a document's section hierarchy. Use `specroad section --help` to browse this level.

**Topics** · [`section add`](#cmd-section-add) · [`section move`](#cmd-section-move) · [`section remove`](#cmd-section-remove)

<a id="group-block" name="group-block"></a>
#### Command group `block`

Edit the content blocks of a document section. Use `specroad block --help` to browse this level.

**Topics** · [`block add`](#cmd-block-add) · [`block remove`](#cmd-block-remove) · [`block update`](#cmd-block-update)

<a id="group-view" name="group-view"></a>
#### Command group `view`

Define and render a named project view. Use `specroad view --help` to browse this level.

**Topics** · [`view create`](#cmd-view-create) · [`view render`](#cmd-view-render)

<a id="cmd-document-create" name="cmd-document-create"></a>
#### `specroad document create`

Supply document fields in a native authoring intent. After publication retain the document ID, then add its sections and blocks using their dedicated structural commands. Render the new document to check the reader’s order.

**Usage** `specroad document create --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad document create --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `document.create`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-section-add" name="cmd-section-add"></a>
#### `specroad section add`

Provide the owning document and placement in the intent. Add the section before attaching its blocks. Use the assigned identity in subsequent structural edits even if the display heading later changes.

**Usage** `specroad section add --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad section add --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `section.add`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-section-move" name="cmd-section-move"></a>
#### `specroad section move`

Address the existing section and its intended destination in the input. Preview the resulting order and ownership, particularly when moving a section with children or references into it.

**Usage** `specroad section move --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad section move --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `section.move`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-section-remove" name="cmd-section-remove"></a>
#### `specroad section remove`

Removal retires the section. For a branch, preview the explicit cascade of guarded child retirements or provide the destination and guarded moves for its direct children. Review incoming references and render the containing document afterward.

**Usage** `specroad section remove --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad section remove --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `section.remove`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-block-add" name="cmd-block-add"></a>
#### `specroad block add`

Choose the owning section, block kind and content in the input. Prose, references, tables and includes have distinct structures. Pick the actual block identity from the result before further editing.

**Usage** `specroad block add --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad block add --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `block.add`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-block-update" name="cmd-block-update"></a>
#### `specroad block update`

Address the current block and edit the fields appropriate to its kind. Inspect both its structure and its containing document after the change, particularly for tables or references.

**Usage** `specroad block update --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad block update --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `block.update`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-block-remove" name="cmd-block-remove"></a>
#### `specroad block remove`

Identify the exact block in its owning structure. Preview the resulting order and reference effects, then check the rendered document for surrounding content that depended on it.

**Usage** `specroad block remove --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad block remove --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `block.remove`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-view-create" name="cmd-view-create"></a>
#### `specroad view create`

Use a named view when a selection and rendering rule will be reused. Save the returned view ID and render it against current project data whenever a new output is needed.

**Usage** `specroad view create --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad view create --input intent.json --actor-type human --actor-id author --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `view.create`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-view-render" name="cmd-view-render"></a>
#### `specroad view render`

Pass a stored view ID whose selection and ordering you intend to use. Check diagnostics for missing or stale references, then retain the rendered output with the source identity used.

**Usage** `specroad view render <id> [options]`

**Example**

```sh
specroad view render SR-VIEW-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, verified model inputs. Reads the selected inputs. Structured command ID `view.render`, result schema `document-read-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--output-format`](#opt-output-format)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--output-format` (markdown / html / json / csv).

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-render" name="cmd-render"></a>
#### `specroad render`

Choose a document ID, a named built-in view or a plan ID. Documents and built-in views return Markdown or HTML inline. Plans default to HTML. With `--plan ID --output FILE`, the file extension can select Markdown, HTML, JSON, CSV, PDF or DOCX. PDF and DOCX require local LibreOffice Writer. A bare filename goes in the project's generated directory. Existing files are never replaced.

**Export credits.** HTML documents (including `--view specification`) and HTML plans have a tab icon and a small “Generated with SpecRoad” credit at the end. PDF and DOCX plans carry the same credit once at the end. The image is embedded and works offline. The project keeps its own title and authorship.

Add [`--no-branding`](#opt-no-branding) to omit both the icon and the credit for this export. The source metadata, generation notice and reference targets stay intact. The switch leaves Markdown, JSON and CSV exports and other views unchanged. File receipts and inline hashes always describe the actual bytes produced.

**Usage** `specroad render [<id>] [options]`

**Examples**

```sh
specroad render --view specification --output-format html --no-branding
specroad render SR-DOC-00000000000000000000000000
specroad render --plan SR-IPLAN-00000000000000000000000001 --output plan.html
specroad render --plan SR-IPLAN-00000000000000000000000001 --output review.pdf --no-branding
```

**Equivalent spelling** · <a id="alias-document-render" name="alias-document-render"></a>`specroad document render`

| Positional argument | Meaning |
| --- | --- |
| `id` (optional) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, verified model inputs. Reads the selected inputs. Structured command ID `render`, result schema `document-read-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--plan with --output` | Requires readable project data. Inputs: project configuration, verified model inputs. Creates the declared output outside the normative project data. Result `document-read-v1`. |

**Options for this command**

- Optional · [`--document`](#opt-document), [`--no-branding`](#opt-no-branding), [`--output`](#opt-output), [`--output-format`](#opt-output-format), [`--output-root`](#opt-output-root), [`--plan`](#opt-plan), [`--view`](#opt-view)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--output-format` (markdown / html / json / csv / pdf / docx) · `--view` (specification / traceability / roadmap / verification).

**Mutually exclusive** · `--document` / `--plan` · `--plan` / `--view`.

[Back to Documents, views and diagrams](#family-documents)

<a id="cmd-diagram" name="cmd-diagram"></a>
#### `specroad diagram`

Choose the diagram kind, starting ID, direction and all three graph limits. Inspect truncation or boundary information before treating it as a complete picture. Mermaid and DOT describe the graph for a separate renderer.

**Usage** `specroad diagram --direction <direction> --max-depth <max-depth> --max-edges <max-edges> --max-nodes <max-nodes> <kind> <id> [options]`

**Example**

```sh
specroad diagram --direction both --max-depth 3 --max-nodes 100 --max-edges 200 trace SR-REQ-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `kind` (required) | The diagram family to generate. Choices: `trace`, `architecture`, `release`. |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, verified model inputs. Reads the selected inputs. Structured command ID `diagram`, result schema `document-read-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--direction`](#opt-direction), [`--max-depth`](#opt-max-depth), [`--max-edges`](#opt-max-edges), [`--max-nodes`](#opt-max-nodes)
- Optional · [`--output-format`](#opt-output-format)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--direction` (incoming / outgoing / both) · `--output-format` (mermaid / dot).

[Back to Documents, views and diagrams](#family-documents)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-plans" name="family-plans"></a>
### 5.5 Implementation plans

Maintain the plan and its entry tree, then read progress, context, coverage and impact.

- [**plan**](#group-plan) — Maintain implementation plans, entries, prerequisites and requirement coverage.
  - [`create`](#cmd-plan-create) · [`update`](#cmd-plan-update) · [`remove`](#cmd-plan-remove) · [`rebind`](#cmd-plan-rebind) · [`progress`](#cmd-plan-progress) · [`coverage`](#cmd-plan-coverage) · [`impact`](#cmd-plan-impact) · [`context`](#cmd-plan-context)
  - [`plan entry`](#group-plan-entry) — [`add`](#cmd-plan-entry-add) · [`update`](#cmd-plan-entry-update) · [`move`](#cmd-plan-entry-move) · [`remove`](#cmd-plan-entry-remove) · [`check`](#cmd-plan-entry-check) · [`uncheck`](#cmd-plan-entry-uncheck)

<a id="group-plan" name="group-plan"></a>
#### Command group `plan`

Maintain implementation plans, entries, prerequisites and requirement coverage. Use `specroad plan --help` to browse this level.

**Topics** · [`plan context`](#cmd-plan-context) · [`plan coverage`](#cmd-plan-coverage) · [`plan create`](#cmd-plan-create) · [`plan entry`](#group-plan-entry) · [`plan impact`](#cmd-plan-impact) · [`plan progress`](#cmd-plan-progress) · [`plan rebind`](#cmd-plan-rebind) · [`plan remove`](#cmd-plan-remove) · [`plan update`](#cmd-plan-update)

<a id="group-plan-entry" name="group-plan-entry"></a>
#### Command group `plan entry`

Add, edit, move, remove, check or reopen an implementation entry. Use `specroad plan entry --help` to browse this level.

**Topics** · [`plan entry add`](#cmd-plan-entry-add) · [`plan entry check`](#cmd-plan-entry-check) · [`plan entry move`](#cmd-plan-entry-move) · [`plan entry remove`](#cmd-plan-entry-remove) · [`plan entry uncheck`](#cmd-plan-entry-uncheck) · [`plan entry update`](#cmd-plan-entry-update)

<a id="cmd-plan-create" name="cmd-plan-create"></a>
#### `specroad plan create`

Create a plan from an explicit input object in a project format that supports plans. Capture its plan ID and initial revision. Build the tree with `plan entry add` and use `plan progress` to see how its units are counted.

**Usage** `specroad plan create --actor-id <actor-id> --actor-type <actor-type> --input <input> [options]`

**Example**

```sh
specroad plan create --actor-type human --actor-id author --input fields.json --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.create`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

Example input for `fields.json`.

```json
{
  "title": "Implementation",
  "display_id": "P1",
  "language": "en",
  "scope": {
    "scope_version": "scope-v1",
    "scope_kind": "project",
    "selector": {},
    "configuration_id": null,
    "closure_profile": "core-closure-v1",
    "boundary_policy": "closed"
  }
}
```

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-update" name="cmd-plan-update"></a>
#### `specroad plan update`

Send just the plan fields you intend to revise through the edit input. Changing the plan header and changing an individual entry use different commands. Save the new revision for the next operation.

**Usage** `specroad plan update --actor-id <actor-id> --actor-type <actor-type> --input <input> <target> [options]`

**Example**

```sh
specroad plan update --actor-type human --actor-id author --input fields.json --dry-run SR-IPLAN-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.update`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

Example input for `fields.json` for a title change.

```json
{
  "title": "Revised plan"
}
```

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-remove" name="cmd-plan-remove"></a>
#### `specroad plan remove`

Inspect the plan tree and references before previewing removal. Review the dependent entries in the proposed operation and preserve an export if a readable historical copy is needed.

**Usage** `specroad plan remove --actor-id <actor-id> --actor-type <actor-type> <target> [options]`

**Example**

```sh
specroad plan remove --actor-type human --actor-id author --dry-run SR-IPLAN-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.remove`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--subtree`](#opt-subtree)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-entry-add" name="cmd-plan-entry-add"></a>
#### `specroad plan entry add`

Identify the plan or parent entry and supply the child definition. Decide which entries are required and which prerequisites must hold. Display numbers can be revised later while native entry IDs remain stable.

**Usage** `specroad plan entry add --actor-id <actor-id> --actor-type <actor-type> --input <input> <target> [options]`

**Example**

```sh
specroad plan entry add --actor-type human --actor-id author --input fields.json --dry-run SR-IPLAN-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.entry.add`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--parent`](#opt-parent), [`--plan`](#opt-plan), [`--position`](#opt-position), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--parent` (plan edits use a native parent ID).

Example input for `fields.json`.

```json
{
  "title": "Implement export",
  "display_id": "P1.1",
  "language": "en",
  "entry_kind": "commit",
  "work_kind": "implementation"
}
```

Substitute the existing parent identity.

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-entry-update" name="cmd-plan-entry-update"></a>
#### `specroad plan entry update`

Address the entry ID and change its supplied fields. Use `entry move` for tree placement or `entry check` for a completion decision. Recheck progress after changing what counts as required.

**Usage** `specroad plan entry update --actor-id <actor-id> --actor-type <actor-type> --input <input> <target> [options]`

**Example**

```sh
specroad plan entry update --actor-type human --actor-id author --input fields.json --dry-run SR-PENTRY-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.entry.update`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--plan`](#opt-plan), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

Example input for `fields.json` for a title change.

```json
{
  "title": "Verify export"
}
```

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-entry-move" name="cmd-plan-entry-move"></a>
#### `specroad plan entry move`

Provide the destination plan, parent and zero-based sibling position. Preview the resulting hierarchy and check dependent entries, especially across plans. The moved entry keeps its identity.

**Usage** `specroad plan entry move --actor-id <actor-id> --actor-type <actor-type> --parent <parent> --position <position> --target-plan <target-plan> <target> [options]`

**Example**

```sh
specroad plan entry move --actor-type human --actor-id author --parent SR-IPLAN-00000000000000000000000000 --target-plan SR-IPLAN-00000000000000000000000000 --position 0 --dry-run SR-PENTRY-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.entry.move`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--parent`](#opt-parent), [`--position`](#opt-position), [`--target-plan`](#opt-target-plan)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--plan`](#opt-plan), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--parent` (plan edits use a native parent ID).

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-entry-remove" name="cmd-plan-entry-remove"></a>
#### `specroad plan entry remove`

Choose what happens to descendants explicitly when the target is a branch. Inspect prerequisites referring to the removed entry and compare the required-leaf counts afterward.

**Usage** `specroad plan entry remove --actor-id <actor-id> --actor-type <actor-type> <target> [options]`

**Example**

```sh
specroad plan entry remove --actor-type human --actor-id author --dry-run SR-PENTRY-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.entry.remove`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--plan`](#opt-plan), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--subtree`](#opt-subtree)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-entry-check" name="cmd-plan-entry-check"></a>
#### `specroad plan entry check`

Use the current entry and its bound prerequisites to record an explicit check. Inspect blockers first and retain supporting evidence. Parent progress is computed independently of any displayed checkmark.

**Usage** `specroad plan entry check --actor-id <actor-id> --actor-type <actor-type> <target> [options]`

**Example**

```sh
specroad plan entry check --actor-type human --actor-id author --dry-run SR-PENTRY-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.entry.check`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--plan`](#opt-plan), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-entry-uncheck" name="cmd-plan-entry-uncheck"></a>
#### `specroad plan entry uncheck`

Use this to reopen an entry that was explicitly checked. Explain the changed situation in the surrounding review as appropriate, then inspect progress and any dependent entries again.

**Usage** `specroad plan entry uncheck --actor-id <actor-id> --actor-type <actor-type> <target> [options]`

**Example**

```sh
specroad plan entry uncheck --actor-type human --actor-id author --dry-run SR-PENTRY-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.entry.uncheck`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--plan`](#opt-plan), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-rebind" name="cmd-plan-rebind"></a>
#### `specroad plan rebind`

After a source revision changes, inspect its impact first. Provide the affected context and an explicit reason for accepting the new binding. Rebinding makes the reviewed revision visible to later readers.

**Usage** `specroad plan rebind --actor-id <actor-id> --actor-type <actor-type> --input <input> <target> [options]`

**Example**

```sh
specroad plan rebind --actor-type human --actor-id author --input fields.json --dry-run SR-PENTRY-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete current and historical inventory, native target gates, host authority. Publishes normative project changes through the native writer. Structured command ID `plan.rebind`, result schema `plan-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--plan`](#opt-plan), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

Supply the binding_ids to renew and a reason in the JSON file. Review the new context separately.

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-progress" name="cmd-plan-progress"></a>
#### `specroad plan progress`

Read explicit checkmarks separately from totals derived from required leaves. `--summary` is useful for a compact status report. Blockers and unchecked prerequisites matter even when many visible entries are checked.

**Usage** `specroad plan progress <target> [options]`

**Examples**

```sh
specroad plan progress SR-IPLAN-00000000000000000000000001 --summary --format json
specroad plan progress SR-PENTRY-00000000000000000000000002 --format json
specroad plan progress --format json SR-IPLAN-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires readable project data. Inputs: complete current plan inventory, bound original snapshot, full global closure. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `plan.progress`, result schema `plan-observation-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--summary`](#opt-summary)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-coverage" name="cmd-plan-coverage"></a>
#### `specroad plan coverage`

Use the plan ID to compare selected requirements with their plan coverage. Drill into the returned requirement and entry IDs to decide where a missing link or unplanned item belongs.

**Usage** `specroad plan coverage <target> [options]`

**Example**

```sh
specroad plan coverage --format json SR-IPLAN-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires readable project data. Inputs: complete current plan inventory, bound original snapshot, full global closure. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `plan.coverage`, result schema `plan-observation-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--configuration`](#opt-configuration)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-impact" name="cmd-plan-impact"></a>
#### `specroad plan impact`

Run after a requirement or other bound context changes. Inspect affected entries and tasks, including checked entries, before reopening work or requesting a specific rebind.

**Usage** `specroad plan impact <target> [options]`

**Example**

```sh
specroad plan impact --format json SR-IPLAN-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Identity of the item being acted on. |

**Inputs and effects.** Requires readable project data. Inputs: complete current plan inventory, bound original snapshot, full global closure. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `plan.impact`, result schema `plan-observation-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

[Back to Implementation plans](#family-plans)

<a id="cmd-plan-context" name="cmd-plan-context"></a>
#### `specroad plan context`

Read the material needed to work on one plan entry, or collect a planning
snapshot for a requirement selection. Both modes are read-only. Choose exactly
one of [`--step`](#opt-step) and [`--input`](#opt-input).

**Usage** `specroad plan context (--step <entry> [--plan <plan-id>] [--code-root <dir>] | --input <file> [--work-dir <dir>]) [options]`

**Work on one entry**

```sh
specroad plan context --project model --step 15.C --code-root . --format json
specroad plan context --project model --step 15.C --plan "$PLAN_ID" --format json
specroad plan context --project model --step "$ENTRY_ID" --format json
```

Use the first form when `15.C` is unique across the project. If several plans
use that number, set `PLAN_ID` to the owning plan's stable ID. For automation,
set `ENTRY_ID` to the stable entry ID from [plan progress](#cmd-plan-progress).
A stable ID takes precedence over a number. An unknown, ambiguous or
mismatched entry stops selection with exit 3. Resolve missing targets and
cyclic prerequisites in the model before requesting the context again.

In `plan-step-context-v1`, start with `context.progress` and the prerequisites.
Check inherited blockers and `open_reviews` before starting work. Look up the
IDs in `groups` in `nodes` to read the original requirements, decisions,
tasks, risks, code references, tests and evidence. Follow `criteria` to the
corresponding acceptance and completion fields. Each artifact appears once.
Follow its `paths` back to the entry to explain each link, skipping an ID
already visited on the same path. A coverage claim can live in another
plan. Match both `plan_id` and `claim_id` and read its original text in
`plan_carriers`. Other steps in that file can be outside the selected work.

**Interpret gaps and blockers**

| Observation | What to do |
|---|---|
| `progress.readiness.contradiction` is true | Inspect `blockers` even if the entry is checked. Neither the checkbox nor Git grants approval. |
| `missing_links` contains `code_ref` | No code reference was linked to this work. Check the assignments. |
| `code_references` reports `unknown` | Supply [`--code-root`](#opt-code-root) to check the linked paths against a specific checkout. |
| A reference is `missing`, `stale` or `relocated` | Inspect the path, reason and possible new position with [code-ref check](#cmd-code-ref-check). The stored reference stays unchanged. |
| `page.node_ids` is empty | Check `page.total` and the requested offset. Read `context.nodes` for all selected artifacts. |

Compare `model_sha256` and the source hashes before reusing a result. The
model hash covers the model files. Checking the same model against a changed
checkout can change `context_sha256`. If the project or a bound file changes
during the read, discard the attempt and repeat against a stable snapshot.

**Collect a selection from a file**

```sh
specroad plan context --input selection.json --format json
```

The file mode returns `plan-context-v1` and supports resumable work with
[`--work-dir`](#opt-work-dir). Step mode runs synchronously. Both modes use
`plan.context` for structured requests.

**Read the complete result**

[`--offset`](#opt-offset) and [`--limit`](#opt-limit) take nonnegative integers
(defaults 0 and 100). They control only the additional preview. Even with
`--limit 0`, results over 262,144 canonical bytes go to a private directory
under `TMPDIR` or `/tmp`. Choose a writable location outside the project and
checkout. Keep the referenced file until its consumers have finished.

This Python example reads the envelope directly from your local invocation.
Use a real project and step. Only follow paths supplied by a trusted process.

```python
import hashlib
import json
from pathlib import Path
import subprocess

command = ["specroad", "plan", "context", "--project", "model",
           "--step", "15.C", "--format", "json"]
envelope = json.loads(subprocess.check_output(command))
ref = envelope["result_ref"]
if ref is None:
    payload = envelope["result"]
else:
    raw = Path(ref["path"]).read_bytes()
    if len(raw) != ref["size"] or hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError("The context file has changed")
    payload = json.loads(raw)
if payload["format_version"] != "plan-step-context-v1":
    raise ValueError("Unexpected context format")
print(payload["context"]["progress"]["readiness"])
```

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Selection · [`--step`](#opt-step) or [`--input`](#opt-input)
- Step only · [`--plan`](#opt-plan), [`--code-root`](#opt-code-root)
- Preview · [`--limit`](#opt-limit), [`--offset`](#opt-offset)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

For `--input`, request sources explicitly in `selection.json`.

```json
{
  "format_version": "plan-context-request-v1",
  "requirement_ids": [
    "REQ_ID"
  ]
}
```

Substitute a real requirement identity.

[Back to Implementation plans](#family-plans)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-verification" name="family-verification"></a>
### 5.6 Evidence, baselines and release readiness

Record observations, capture a baseline and assess the intended release.

- [**evidence**](#group-evidence) — Record verification observations and their origin.
  - [`record`](#cmd-evidence-record) · [`import`](#cmd-evidence-import)
- [`coverage`](#cmd-coverage)
- [**baseline**](#group-baseline) — Capture and compare bound project states.
  - [`create`](#cmd-baseline-create) · [`show`](#cmd-baseline-show) · [`verify`](#cmd-baseline-verify) · [`compare`](#cmd-baseline-compare)
- [**release**](#group-release) — Inspect a release's verification and readiness findings.
  - [`readiness`](#cmd-release-readiness) · [Compare release review profiles](#release-review-profiles)

<a id="group-evidence" name="group-evidence"></a>
#### Command group `evidence`

Record verification observations and their origin. Use `specroad evidence --help` to browse this level.

**Topics** · [`evidence import`](#cmd-evidence-import) · [`evidence record`](#cmd-evidence-record)

<a id="group-baseline" name="group-baseline"></a>
#### Command group `baseline`

Capture and compare bound project states. Use `specroad baseline --help` to browse this level.

**Topics** · [`baseline compare`](#cmd-baseline-compare) · [`baseline create`](#cmd-baseline-create) · [`baseline show`](#cmd-baseline-show) · [`baseline verify`](#cmd-baseline-verify)

<a id="group-release" name="group-release"></a>
#### Command group `release`

Inspect a release's verification and readiness findings. Use `specroad release --help` to browse this level.

**Topics** · [`release readiness`](#cmd-release-readiness)

<a id="cmd-evidence-record" name="cmd-evidence-record"></a>
#### `specroad evidence record`

Bind a real observation to the appropriate verification identity. With the positional verification ID the input may contain the observation directly. When input and flags both specify a value they must agree. Include the observed outcome and provenance in the input. Preserve the original material so a later reader can verify what the observation covers.

**Usage** `specroad evidence record --actor-id <actor-id> --actor-type <actor-type> --input <input> [<verification_id>] [options]`

**Example**

```sh
specroad evidence record --input intent.json --actor-type human --actor-id author --dry-run
```

| Positional argument | Meaning |
| --- | --- |
| `verification_id` (optional) | Identity of the verification to which the evidence belongs. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `evidence.record`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--configuration`](#opt-configuration), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--run-context`](#opt-run-context)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Evidence, baselines and release readiness](#family-verification)

<a id="cmd-evidence-import" name="cmd-evidence-import"></a>
#### `specroad evidence import`

Use the registered import format and source when ingesting an existing test report. Bind the input bytes and verification metadata. Inspect unmatched or ambiguous cases before using the resulting evidence.

**Usage** `specroad evidence import --actor-id <actor-id> --actor-type <actor-type> --input <input> [<import_format>] [<source_path>] [options]`

**Example**

```sh
specroad evidence import --input intent.json --actor-type human --actor-id author --dry-run
```

| Positional argument | Meaning |
| --- | --- |
| `import_format` (optional) | Format of the supplied import source. Choices: `generic`, `junit`, `sarif`. |
| `source_path` (optional) | Path to the original verification result. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `evidence.import`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--configuration`](#opt-configuration), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--run-context`](#opt-run-context)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Evidence, baselines and release readiness](#family-verification)

<a id="cmd-coverage" name="cmd-coverage"></a>
#### `specroad coverage`

Select the intended project, release or configuration scope. Inspect uncovered subjects and edges as well as overall counts. Follow the underlying verification and evidence records to establish currency.

**Usage** `specroad coverage [options]`

**Example**

```sh
specroad coverage
```

**Inputs and effects.** Requires readable project data. Inputs: independent scope, original product bytes, explicit role bindings. Reads the selected inputs. Structured command ID `coverage`, result schema `verification-coverage-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--evaluation`](#opt-evaluation), [`--evaluation-inputs`](#opt-evaluation-inputs), [`--fail-on`](#opt-fail-on), [`--release`](#opt-release), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Evidence, baselines and release readiness](#family-verification)

<a id="cmd-baseline-create" name="cmd-baseline-create"></a>
#### `specroad baseline create`

Capture the declared project scope at a named point. Preserve the baseline ID and manifest so a later verification or comparison refers to exactly that population.

**Usage** `specroad baseline create --actor-id <actor-id> --actor-type <actor-type> [<name>] [options]`

**Example**

```sh
specroad baseline create --input intent.json --actor-type human --actor-id author --dry-run
```

| Positional argument | Meaning |
| --- | --- |
| `name` (optional) | Name to assign to the captured baseline. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: complete history inventory, explicit specialist input, full target qualification, native writer. Publishes normative project changes through the native writer. Structured command ID `baseline.create`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--configuration`](#opt-configuration), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--input`](#opt-input), [`--proposal-input`](#opt-proposal-input), [`--release`](#opt-release), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Evidence, baselines and release readiness](#family-verification)

<a id="cmd-baseline-show" name="cmd-baseline-show"></a>
#### `specroad baseline show`

Read the captured inventory and scope before comparing it with another baseline. Keep the identity of this baseline distinct from the current state of the working directory.

**Usage** `specroad baseline show <id> [options]`

**Example**

```sh
specroad baseline show SR-BASE-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: current project inputs, native integrity checks. Reads the selected inputs. Structured command ID `baseline.show`, result schema `acceptance-read-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

[Back to Evidence, baselines and release readiness](#family-verification)

<a id="cmd-baseline-verify" name="cmd-baseline-verify"></a>
#### `specroad baseline verify`

Use a stored baseline ID to check its integrity bindings. Investigate missing or mismatched content before using it as a comparison reference or as evidence for release readiness.

**Usage** `specroad baseline verify <id> [options]`

**Example**

```sh
specroad baseline verify SR-BASE-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: current project inputs, native integrity checks. Reads the selected inputs. Structured command ID `baseline.verify`, result schema `acceptance-read-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

[Back to Evidence, baselines and release readiness](#family-verification)

<a id="cmd-baseline-compare" name="cmd-baseline-compare"></a>
#### `specroad baseline compare`

Supply the two baseline IDs in the intended order. Review added, removed and changed membership or content in their captured scopes. Check the original manifests when explaining differences.

**Usage** `specroad baseline compare <id> <other> [options]`

**Example**

```sh
specroad baseline compare SR-BASE-00000000000000000000000000 SR-BASE-00000000000000000000000001
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |
| `other` (required) | Identity of the second baseline in the comparison. |

**Inputs and effects.** Requires readable project data. Inputs: current project inputs, native integrity checks. Reads the selected inputs. Structured command ID `baseline.compare`, result schema `acceptance-read-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--fail-on-change`](#opt-fail-on-change)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

[Back to Evidence, baselines and release readiness](#family-verification)

<a id="cmd-release-readiness" name="cmd-release-readiness"></a>
#### `specroad release readiness`

Evaluate a particular release record with its bound verification context. Review failures, unknowns, waivers and stale evidence individually. The report informs the release decision and creates no Git tag.

SpecRoad checks the entire evidence inventory before matching runs to a
product state and check. Each check identifies the historical and
unbound evidence it excludes by group. A missing test ID matches only
another null test ID. A later pass cannot hide an observed failure.
For long histories, redirect JSON to a file with enough free space. A
blocked release can produce a full report with exit code 3. Check the
exit code and the complete report before using the result.

**Usage** `specroad release readiness <id> [options]`

**Example**

```sh
specroad release readiness SR-REL-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable project data. Inputs: independent scope, original product bytes, explicit role bindings. Reads the selected inputs. Structured command ID `release.readiness`, result schema `release-readiness-v2`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--evaluation`](#opt-evaluation), [`--evaluation-inputs`](#opt-evaluation-inputs), [`--external-runs`](#opt-external-runs), [`--explain`](#opt-explain), [`--preview-profile`](#opt-preview-profile)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

**Find out what still blocks a release**

```sh
specroad release readiness "$RELEASE_ID" --explain
specroad release readiness "$RELEASE_ID" --explain --format json > readiness.json
```

Set `RELEASE_ID` to an existing release ID. A blocked assessment can still
produce a useful report. Read it even when the command exits with code 3.
The terminal shows counts and up to three open items per group. For every
item, read `result.explanation` in JSON or call
`assess_release_readiness(context, explain=True)` with the same inputs.
The structured request accepts `"--explain": true` in `options`.

Check `format_version` inside the explanation for `release-obligations-v1`
and compare its `input_sha256` with the enclosing report. Start with
`provisional_reasons`. A missing evaluation, incomplete scope or unbound
evaluation inputs can leave the list incomplete. Supply the missing inputs
and repeat the assessment before relying on the list.

| Group in `groups` | What to inspect |
| --- | --- |
| `approvals` | Outstanding artifact approvals, current maturity and the role needed to resolve each finding. |
| `relations` | The source in `subject_id`, link type, target and review. A historical decision with `selected: false` gives context only. A rejection needs resolution even if other links have no review yet. |
| `risks` | Impact, mitigation IDs, related check IDs, any recorded rationale for accepting residual risk and the verification of the review. Missing rationale or review remains visible. |
| `checks` | Required checks, including keys without an active run. The ID hashes the subject, contract, check and optional test. Inspect `runs` for evidence producers, results and freshness. |
| `other` | Further findings by gate and subject, including issues, implementation, coverage and review policy. A gate can summarize an issue already visible in a detailed group. |

Use `open_count` and `by_status` within each group. Filter `items` by
`open`, then read `reasons`, `required_actor` and `next_action`. To see why
a subject is in scope, find its artifact row in `scope_paths` by `kind`
and `id`. Follow each parent's `kind` and `identity` to the corresponding
row until the parent is null. Reverse the sequence to read from the seed.
An `incoming_seed` step follows a membership link towards its source.
For a relation, finish with the reported source, type and target.

If a path reaches an earlier release, its own incoming assignments do
not automatically join the current scope. An `external_dependency` of
`true` means a `depends_on` target lies outside the release seeds. That
target can still be required. When scope resolution fails, inspect
`scope_error.reason` and `scope_error.diagnostic` for the failing link,
configuration or input. There is no partial path to follow. If paths
exist but applicability is unresolved, check the `scope` rows in `other`.

A current relation can still be open. Check `review_in_scope` before
requesting another vote. A value of `false` places the displayed review
outside the scope. A null value means the review or scope is unavailable.
A rejection with `selected: false` belongs to an earlier context. For
profile blockers, match `profile_reviews[].review_id` against
`profile_decision.reviews` to see who reviewed the active policy and why
a claim such as an expired exception did not satisfy it.

To audit a row, find the gate in `result.gates` by `gate_id` and read each
zero-based `finding_indices` entry from its `findings` array. Use the
`approval` gate for `approvals`, the matching gate for `relations` or
`risks`, and the row's `gate_id` for `other`. Two stale files can share a
reason and still have separate findings. For a check, inspect
`runs[].evidence[].reasons` for each file and use its subject to find
the `verification` and `coverage` rows in `other`. A conflicting explicit
evaluation stops the command with exit 6 before it can return a list.

The active gates still determine `ready` and the exit code, including
when you also request `--preview-profile`. The list grants no approval,
changes no records and never selects a profile. Omit `--explain` for the
usual compact report.

<a id="external-release-runs"></a>
**Check external runs without editing the project**

Use this when a trusted CI host has run the selected checks on the exact
product and you want to keep test revisions and reviewed relations stable.
By default, only Evidence stored in the model participates. The option
`--external-runs FILE` requests `external-runs-v1` for one invocation.
Omit it on the next call to return to the stored inventory. No migration
or change to the review profile is required.

```sh
specroad release readiness "$release" --evaluation-inputs ../files.json \
  --external-runs ../runs.json --explain --format json
```

**Host prerequisite.** This example needs a host that has registered the
`external_runs` service described below. An ordinary installation has no
such authority. It reports `external_run_authority_unavailable` for an
otherwise valid submission. A project cannot register its own verifier by
adding a file. Use the normal [evidence import](#cmd-evidence-import)
when you want to persist records.

1. Supply the original product inputs with roles in `verification-files-v1`.
   Use the stored evaluation where available. With only an explicit
   `--evaluation`, the result stays provisional. A conflict with the
   stored selection stops the command with exit 6.
2. On the trusted host, derive the request from the same
   `ReleaseReadinessContext`. Each slot identifies one required subject,
   contract, nullable test ID, check and namespaced run. Obtain an original
   native Evidence record for each effective run from the authorized
   producer. Keep all observations, including failures.
3. Save the complete file outside the project. Have the host authorize
   the target, original file bytes, producer and time window independently.
   Use the file unchanged. Even a newline changes the file hash. Standard
   input is unavailable for this option because the command rereads the file.
4. Check `result.external_runs` and all eight gates. A verified assignment
   can coexist with an open risk, a missing review or a failed check on
   another run. Exit 3 can include the complete explanation.

**Producer and host API.** Import the following functions from
`specroad.planning.external_runs`. The local JSON schema is available
from `external_run_file_schema()`. For a prepared context `ctx`, this
example serializes a complete producer inventory. `originals` maps each
active slot hash to its native Evidence dictionaries. Use the slot keys
from the request to dispatch the checks before collecting these records.

```python
from specroad.model.canonical import canonical_json_bytes
from specroad.planning.external_runs import external_run_request

request = external_run_request(ctx)
payload = canonical_json_bytes({
    "format_version": "external-runs-v1",
    "target_sha256": request["target_sha256"],
    "observations": [
        {"slot_sha256": slot, "evidence": record}
        for slot in sorted(originals)
        for record in originals[slot]
    ],
})
```

Each record needs its own unused project ID, exact subject revisions and
full and verification-context hashes, configuration hash and policy, run
context, outcome, producer, tool, environment and production time. Use
exactly the distinct subject, contract and test IDs of that slot. Leave
relations and extensions empty and omit attachments, applicability and
unbound reasons. The report retains individual record hashes. No file
adds a project artifact or creates a `produces` edge.

For example, one test run can cover two requirements. If the request lists
two slots for that run, submit a separate record for each slot. Both records
carry the same run ID and refer to the same test. Each binds its own
requirement and has its own evidence ID. A test that also serves as its
own contract appears once in each record's subject list. Existing
`produces` relations still require their usual reviews.

The host must look up a **live, independently authenticated** grant for
the request in its protected release inventory. The callback receives
the target, its hash and the slots. The target also binds the effective
relation review rules in `relation_rules_sha256`. Generate the request
again for each new selection. Return an `ExternalRunGrant` with
`authority_id`, `grant_id`, `target_sha256`, `file_sha256`,
`producer_type` (`ci`, `tool` or `monitoring`), `producer_id`, UTC
`valid_from` and `expires_at`, and the current `revoked` flag. The file
hash must come from the complete trusted original. Computing it from a
claimant's upload defeats the check. The grant must cover production and
evaluation time. Its expiry is exclusive. Return no grant if uncertain.

Use the same trusted lookup with either entry point. In this example
`lookup_grant` is the host service, `gates` are the usual project gates,
and `host_services` contains the host's other qualification services.

```python
from dataclasses import replace
from specroad.cli.application import execute
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.planning import assess_release_readiness

assessment = assess_release_readiness(
    ctx, gates=gates, external_runs=payload, run_authority=lookup_grant,
    explain=True,
)
builder = InvocationContextBuilder(
    restore_services=replace(host_services, external_runs=lookup_grant),
)
response = execute([
    "release", "readiness", release_id, "--evaluation-inputs", files_path,
    "--external-runs", runs_path, "--explain", "--format", "json",
], cwd=project_root, context_builder=builder)
```

**Reading the decision.** A rejected file contributes no observations.
Read `reasons` and correct the binding or obtain fresh authorization.
For an admitted set, inspect `assignments[]` by `slot_sha256`, `key`
and `run_id`. Each row includes the external evidence IDs, producer,
time, hashes, freshness and individual results. `machine_verified` means
that this active run passed with its authorized evidence. A missing
external observation or a failure makes the set `blocked`. Stored
failures, replacements and existing relation reviews remain effective.
Only the external section reports authentication. The native aggregation
alone cannot attest to an external execution. The check grants no human
approval, permission to write or authority to seal a release baseline.

**Repeat a run or replace a failure**

For an independent run, select its own namespaced run ID, regenerate
the request and obtain the new original observations and host grant.
Changing a slot hash cannot turn an old observation into the new one.
A stored pass cannot fill a gap in the submitted set. Changing the
stored release selection can affect reviews of the release itself.
An explicit selection without a stored one remains provisional.

A later pass alone leaves earlier failures active. Use the evaluation's
human replacement decision to bind the complete set of predecessor
records and all replacement runs. Inspect these fields together.

| Field in `result.external_runs` | How to interpret it |
|---|---|
| `assignments` | Check each effective run and its evidence. A valid slot can pass while a separate active failure blocks the set. |
| `superseded` | Submitted predecessors of effective replacements remain visible with the complete old set hash and terminal run IDs. They never count as new passes. |
| `reasons` | A changed old set or a missing terminal observation leaves the replacement unresolved. Check the original records and ask the decision maker to review any change. |
| `relation_rules_sha256` | Identifies the review rules for this assessment. A rejected file has no comparison value. |

**Compare the human reviews.** Run both assessments with
`--explain --format json`. Match entries in
`result.explanation.groups.relations.items` by `id`. A matching
`review.review_binding_sha256` in both reports identifies the same
confirmed decision, statement, endpoint contexts and rules. If either
value is absent or different, inspect the current review and the required
action again. In particular, a change to the test contract can reopen a
`verified_by` review while an unrelated decision remains current.
SpecRoad always recomputes review status from the project. A comparison
hash cannot serve as a review or authorize a release.

**Read the compact release report**

Check `result.format_version` for `release-readiness-v2`. This is the
only readiness result format. The outer CLI envelope has its own version.
Use `specroad schema show release-readiness-v2 --format json` to inspect
the fields. Update readers that previously required v1 and keep the original
bytes of older reports. Hashes now bind the compact representation, including
the group references. A file checksum still covers the actual file bytes.

When redirecting JSON, write to a temporary file in the destination directory
and wait for the command to finish. Exit 3 can carry a complete report that
explains why the release is blocked. Check the envelope, command, report
version and gate results before renaming the file. On a write or flush
failure (exit 5), discard the output even if the JSON parses successfully.

In `result.gates` find `gate_id == "coverage"`. Look in `evidence_bindings`
for the `observation` with `format_version == "verification-coverage-v1"`.
If scope resolution failed, the observation may be absent. Read the gate
findings before interpreting the result. A missing observation cannot prove
coverage. The standalone coverage command retains its own output contract.

The observation's `aggregation.replacement_assessment.assessment` uses
`verification-run-assessment-v2`. Its `exclusion_groups` holds two sorted
lists, `historical_other_state` for another product or state and `unbound`
for evidence without run context. Each check refers to the nonempty groups
in that order. Its `excluded_evidence` contains only the remaining, check-specific
rows. Each row keeps the evidence ID, both hashes, disposition, all reasons
and any missing subject IDs. Do not count a shared row as a new run.

For a single check, merge the referenced lists with its individual rows.
This example consumes a validated observation and returns an iterator in
the original evidence order. It never expands the lists for other checks.

```python
from heapq import merge

def exclusions(observation, check_index):
    assessment = observation["aggregation"]["replacement_assessment"]["assessment"]
    check = assessment["checks"][check_index]
    groups = assessment["exclusion_groups"]
    return merge(
        check["excluded_evidence"],
        *(groups[name] for name in check["exclusion_group_ids"]),
        key=lambda row: row["evidence_id"].encode("utf-8"),
    )
```

<a id="release-review-profiles" name="release-review-profiles"></a>
##### Compare release review profiles

A release can have an additional review of the release as a whole. Each
profile keeps all eight native gates for scope, approval, implementation,
verification, coverage, risks, issues and relations. An AI approval of a
proposal gives no credit toward a required human signature.

Run these examples from the project root. Replace the example ID with
your release ID. Use the same `verification-files-v1` inventory for each
call. For example, put the following in `../files.json` if `../measured/bin/app`
is the only input in the stored evaluation. Resolve `root` from the working
directory. List all paths and their real roles for your own build.

```json
{"format_version":"verification-files-v1","root":"../measured","roles":{"bin/app":"input"}}
```

```sh
release=SR-REL-00000000000000000000000000
specroad release readiness "$release" --evaluation-inputs ../files.json --preview-profile solo --format json
specroad release readiness "$release" --evaluation-inputs ../files.json --preview-profile ai-assisted --format json
specroad release readiness "$release" --evaluation-inputs ../files.json --preview-profile regulated --format json
```

| Example | Extra evidence needed for `release_review` | What to check |
| --- | --- | --- |
| `solo` | A human authorized for `self_review` confirms the release. | An independent review can still be open. |
| `ai-assisted` | An AI explicitly assigned `ai_review` confirms the release. | The AI review never supplies a human confirmation. |
| `regulated` | A human authorized for `independent_review` confirms it independently. | A self-review, AI review or exception cannot satisfy this obligation. |

**Read the result.** Each invocation evaluates the active policy and one
candidate on the same original inputs and clock. Compare
`result.profile_preview.active` with `candidate` inside the same object.
Look at the rule and policy hashes, release and build, gate statuses and
`evidence_ids` first. `technical_passed` summarizes scope, implementation,
verification, coverage and the native evidence freshness check. A stored
review profile also needs a bound build. Even when the technical checks
pass, an approval or another gate can still block the release. Inspect `reviews` for the original IDs, actor roles,
reasons and verification status. `confirmed` groups accepted IDs by role.
`review_open` and `independent_confirmation_open` describe the extra review.
`allowing_reasons` and `blocking_reasons` explain `eligible`. For the native
findings and their subjects, follow `result.gates`.

Only `result.ready` is the active outcome. Exit 0 means ready, 3 means the
checks did not establish readiness, 2 signals invalid usage and 6 can indicate
a conflicting evaluation. A reported candidate never changes this exit code.
A stored evaluation has precedence. An external `--evaluation FILE` alone
is provisional and cannot establish the build for profile approval.
Without a stored profile, the active profile is `null`. The preview then
reports missing version and authority instead of guessing either one.

**Select a profile or change it back.** Save the complete previous
`readiness_policy` first. For a versioned `1.0.0` or `1.1.0` policy, retain
`blocker_decisions`, the existing `verification_evaluation` and any
`planning_coverage`. Use an authorized [artifact update](#cmd-artifact-update)
to prepare the following two field changes together. For example, on an
editable revision 4 with the target version `2.3.0`, review this dry run.

```sh
specroad artifact update "$release" --expected-revision 4 --actor-type human --actor-id maintainer \
  --set '/readiness_policy/format_version="1.2.0"' \
  --set '/readiness_policy/review_profile={"profile":"solo","version":"1.0.0","release_version":"2.3.0"}' \
  --dry-run --format json
```

Use your own authorized identity and the actual revision. Check the change,
then submit it through your normal guarded writer or proposal process.
For a switch, replace the entire `review_profile` object. For rollback,
restore the reviewed previous policy with a fresh revision guard. Recheck
the release, including any affected native reviews. Changing a policy,
version or build invalidates earlier bindings. A release with
`readiness_policy.format_version` set to `1.2.0` always returns
`profile_decision`, even without a preview.

**Host authority.** A stored selection needs a current human `activation`
for that exact profile and target. The standalone reader has no default
signing authority. Without a trusted host it shows missing proofs and
keeps the release blocked. Changing `--actor-type` or passing `--force`
cannot authenticate a review. An embedding supplies
`QualificationServices.release_profiles(target)` through
`InvocationContextBuilder.restore_services`. Return the original
`ProfileReview` values and a `ReviewVerifier`. Its callback receives the
bound request and one claim. Verify the signer's identity, current status
and authority for that exact role, including assignment or independence,
before returning `ProfileVerification` with the request and review hashes.
The target digest covers the project, model, scope, configuration, policy,
rule set, release version and evaluated build. Never sign a value just
because the request supplies it.

**Troubleshoot a blocked review.** Match `reviews[].review_id` to the host's
originals. For `target_changed`, check the project, build, rules and version,
then request a new review on the current target. For `role_not_authorized` or
`review_not_current`, have the host check the assignment and revocation
history. A missing, failed or mismatched verifier supplies no proof. An
unavailable inventory or duplicate ID stops the assessment. Fix the source
and rerun it. When a rule changes, start a new assessment instead of reusing
a saved Work input. Baseline admission rechecks current authority.

**Time-limited exception.** Only `solo` and `ai-assisted` accept a human
`exception` for the extra `release_review` on the bound target. It needs a
reason, authority for the specific profile and an exclusive UTC deadline.
For example, an exception for `2.3.0` ending at `2027-01-01T00:00:00Z`
cannot cover `2.3.1` or that deadline itself. Check `exception_ids` and
the open review separately. A dispensation cannot override a current
rejection or any native gate. No report publishes a release.

[Back to Evidence, baselines and release readiness](#family-verification)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-changes" name="family-changes"></a>
### 5.7 Changes, proposals and review

Prepare operations and move a particular proposal revision through review and publication.

- [**change**](#group-change) — Apply a previously described set of changes.
  - [`apply`](#cmd-change-apply) · [`batch`](#cmd-change-batch)
- [**code-ref**](#group-code-ref) — [`capture`](#cmd-code-ref-capture) · [`check`](#cmd-code-ref-check) · [`refresh`](#cmd-code-ref-refresh)
- [**proposal**](#group-proposal) — Prepare, validate, review and apply a proposed change.
  - [`create`](#cmd-proposal-create) · [`show`](#cmd-proposal-show) · [`validate`](#cmd-proposal-validate) · [`check`](#cmd-proposal-check) · [`review`](#cmd-proposal-review) · [`apply`](#cmd-proposal-apply)
  - [`proposal change`](#group-proposal-change) — [`add`](#cmd-proposal-change-add) · [`add-batch`](#cmd-proposal-change-add-batch) · [`update`](#cmd-proposal-change-update) · [`remove`](#cmd-proposal-change-remove) · [`move`](#cmd-proposal-change-move)
  - [`proposal review`](#group-proposal-review) — [`start`](#cmd-proposal-review-start)

<a id="group-change" name="group-change"></a>
#### Command group `change`

Apply a previously described set of changes. Use `specroad change --help` to browse this level.

**Topics** · [`change apply`](#cmd-change-apply) · [`change batch`](#cmd-change-batch) · [Section imports](#source-sections)

<a id="group-code-ref" name="group-code-ref"></a>
#### Command group `code-ref`

Use a code reference to say where a requirement is implemented or which source a test examines. The commands read a regular file or a blob from a locally available Git commit. All three accept `--project`, [`--code-root`](#opt-code-root), `--format pretty|json`, `--quiet` and `--no-color`.

<a id="code-root" name="code-root"></a>
##### Keep the model and code in separate directories

Suppose `model/specroad.json` describes a project and `checkout/src/reader.py` contains the implementation. From the directory containing both, capture a selection as an authorized human editor. Use `--dry-run` first to preview the operation. For an AI draft, use the [proposal options](#cmd-code-ref-capture) instead.

```sh
specroad code-ref capture src/reader.py --start-line 8 --end-line 14 \
  --project model --code-root checkout --actor-type human --actor-id editor \
  --summary --format json
```

Copy the ID from `result.outcome.created_artifacts[0]`. Only `src/reader.py` goes into the reference. Both directory arguments start at the working directory. An absolute checkout directory also works. The next two calls select exactly the same file.

```sh
CODE_ID='paste-the-created-id'
specroad code-ref check "$CODE_ID" --project model --code-root checkout --format json
(cd checkout && specroad code-ref check "$CODE_ID" --project ../model --code-root . --format json)
```

After the selected lines move, inspect `state`, `new_position` and `revision`. For one unique relocation of revision 1, preview the refresh, inspect it and repeat without `--dry-run` to publish. Then validate the model.

```sh
specroad code-ref refresh "$CODE_ID" --expected-revision 1 --dry-run \
  --project model --code-root checkout --actor-type human --actor-id editor --format json
specroad validate --project model --code-root checkout --strict --jobs 4 --format json
```

To pin a Git object, pass `--git-commit` with the full commit ID at capture. SpecRoad reads the blob from the repository rooted at `checkout`, even when the working file differs. Keep the commit and blob locally available. No checkout or fetch takes place.

Repeat `--code-root` for each command that qualifies the model, including `project inspect`, proposal checks, review and apply, `change apply` with a saved plan, and `release readiness`. The host can already supply a code reader. In that case omit the option. Without either input, `code-ref` uses the project, while full validation can report `VALIDATION_UNAVAILABLE` for a missing provider. Selecting a source grants no write permission. Only the model writer can publish authorized changes. The path of a `--source-map` original stays relative to the project.

If a file is absent in the chosen checkout, `check` reports `missing` even if the project contains a matching name. Use a regular file inside the selected directory. A link or a nested project boundary can invalidate the read.

When using `--code-root`, keep both directories in place until the command exits. If the file, the stored reference or the project configuration changes during `code-ref check`, repeat the check before using a digest. A conflict at the final comparison returns exit 6. Replacing a directory can trigger a safety failure (exit 7), even with identical contents. If inputs change during review or publication, inspect the current project and any transaction receipt before preparing a fresh change. Never confirm an old digest against a new file.

<a id="code-root-migration" name="code-root-migration"></a>
##### Replace a source helper with the native CLI

If a wrapper mounts source files under the model or a Python launcher supplies a checkout, you can now pass both directories directly. Keep the existing IDs, revisions and repository-relative paths. For example, when `specroad/specroad.json` and `src/reader.py` are in the same repository, run these read-only commands from the repository root. Set `CODE_ID` to an existing reference to `src/reader.py`.

```sh
specroad code-ref check "$CODE_ID" --project specroad --code-root . --format json
specroad validate --project specroad --code-root . --strict --jobs 6 --format json
```

1. Use the same source revision and model bytes for both runs. Compare the old check with `result.path`, `result.file_sha256`, `result.state`, `result.reason`, `result.diagnostics` and `result.new_position`. For a pinned reference also compare `result.git_commit`. A successful check can report `stale` or `missing`.
2. Compare the full validation report under `result`, the diagnostics and the process exit code. The project root in the outer envelope identifies the model copy and can differ. A single current reference does not establish that the project passes.
3. Switch capture, refresh and subsequent review or publication commands to the same pair of options. If the results differ, check the selected Git objects and file bytes before editing the model. Leave any separate sandbox or authorization controls in place. The option only selects the source directory.

<a id="cmd-code-ref-capture" name="cmd-code-ref-capture"></a>
#### `specroad code-ref capture`

**Usage** `specroad code-ref capture <path> --actor-id <actor-id> --actor-type <actor-type> [options]`

| Positional argument | Meaning |
| --- | --- |
| `path` (required) | Regular source file relative to the selected checkout or, by default, the project root. |

**Inputs and effects.** Requires a writable project and an authorized writer for publication. Review the plan with `--dry-run` first. See the [shared write options](#linked-write-options) for proposals, retries and compact results. Structured command ID `code-ref.capture`, result schema `native-authoring-command-v1`. Output formats are `pretty` (default) and `json`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--end-line`](#opt-end-line), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--git-commit`](#opt-git-commit), [`--link`](#opt-link), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--start-line`](#opt-start-line), [`--summary`](#opt-summary)
- Output, project and runtime · [`--code-root`](#opt-code-root), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

Capture allocates the code-reference ID, calculates its checksums and creates all requested edges in one change. Omit the line options to bind the complete file, including binary files. For text, specify both bounds, counting from 1 through the last included line. The selector uses strict UTF-8 and normalizes CRLF and CR to LF. The file hash always covers the original bytes. Repeat `--link` once per requirement, test or verification. The relation points **from** the named artifact **to** the new reference.

```sh
specroad code-ref capture src/reader.py --start-line 8 --end-line 14 \
  --link "$REQUIREMENT_ID" --link "$TEST_ID" \
  --actor-type ai --actor-id editor --request-id reader-link-1 \
  --as-proposal --proposal-input proposal.json --summary --format json
```

The actor identifies the requester. AI authors supply a request ID and use the normal proposal workflow. Use the [proposal metadata example](#cmd-proposal-create) to prepare `proposal.json`. People with publication authority can omit the proposal flags for a direct transaction. An optional full `--git-commit` binds both the commit and blob. A subsequent checkout cannot redirect that reference.

<a id="cmd-code-ref-check" name="cmd-code-ref-check"></a>
#### `specroad code-ref check`

**Usage** `specroad code-ref check <target> [options]`

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Stable ID of a stored code reference. A check never updates it. |

**Inputs and effects.** Reads the reference and the selected file or Git blob without writing to the project. Structured command ID `code-ref.check`, result schema `code-ref-check-v1`. Output formats are `pretty` (default) and `json`.

**Options for this command**

- Optional · [`--git-commit`](#opt-git-commit)
- Output, project and runtime · [`--code-root`](#opt-code-root), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

```sh
specroad code-ref check "$CODE_ID" --code-root checkout --project model --format json
```

The JSON result reports `revision`, `path`, observed `file_sha256`, `state`, `reason`, `diagnostics` and `new_position`. Use the reported revision for refresh. `current` means the file or stored selection still matches. `relocated` identifies one exact new position. `stale` can mean changed file, lost selection or multiple possible matches. `missing` means the target is absent. These observations can all return exit 0. Read, decoding or boundary errors give a failing exit. A blob-only historical reference requires the explicit full `--git-commit`. Symbol hints alone give no currency decision.

<a id="cmd-code-ref-refresh" name="cmd-code-ref-refresh"></a>
#### `specroad code-ref refresh`

**Usage** `specroad code-ref refresh <target> --actor-id <actor-id> --actor-type <actor-type> --expected-revision <expected-revision> [options]`

| Positional argument | Meaning |
| --- | --- |
| `target` (required) | Stable ID of the code reference to update. Check it first and use the observed revision. |

**Inputs and effects.** Requires a writable project and an authorized writer for publication. Review the plan with `--dry-run` first. See the [shared write options](#linked-write-options) for proposals, retries and compact results. Structured command ID `code-ref.refresh`, result schema `native-authoring-command-v1`. Output formats are `pretty` (default) and `json`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision)
- Optional · [`--accept-file-sha256`](#opt-accept-file-sha256), [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--end-line`](#opt-end-line), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--git-commit`](#opt-git-commit), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--start-line`](#opt-start-line), [`--summary`](#opt-summary)
- Output, project and runtime · [`--code-root`](#opt-code-root), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

Refresh follows a unique relocation or records the new file hash when only surrounding text changed. It keeps the reference and edge IDs. For changed content, read the source, then pass the observed `--accept-file-sha256 HASH`. For a line reference also supply the reviewed inclusive `--start-line N --end-line M`. A changed full-file reference only needs the hash. An ambiguous automatic move, missing file, obsolete revision or mismatched confirmation stops the change. Use the same [code checkout](#code-root) as for `check`. If a commit is already pinned, `--git-commit` must agree with it. For a pinned range, review the blob contents even when the working file looks current.

```sh
specroad code-ref check "$CODE_ID" --format json
specroad code-ref refresh "$CODE_ID" --expected-revision 1 \
  --actor-type human --actor-id editor --dry-run --summary --format json
```

<a id="cmd-change-batch" name="cmd-change-batch"></a>
#### `specroad change batch`

**Usage** `specroad change batch --actor-id <actor-id> --actor-type <actor-type> --input <input> [--jobs N] [options]`

**Inputs and effects.** Requires a writable project and an authorized writer for publication. Review the plan with `--dry-run` first. See the [shared write options](#linked-write-options) for proposals, retries and compact results. Structured command ID `change.batch`, result schema `native-authoring-command-v1`. Output formats are `pretty` (default) and `json`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--input`](#opt-input)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--jobs`](#opt-jobs), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--source-map`](#opt-source-map), [`--summary`](#opt-summary)
- Output, project and runtime · [`--code-root`](#opt-code-root), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

Use [`--code-root`](#opt-code-root) when the model or the proposed target references a separate code checkout.

**Speed up a large preview.** Add [`--jobs 4`](#opt-jobs) to let up to four local workers check independent parts of the original project and the proposed target. This also works with `--source-map`. The default is one worker. Small inputs stay serial. If a worker fails or returns incomplete results, SpecRoad repeats that phase serially. See [validation](#cmd-validate) for the thresholds.

Operations still run in input order. SpecRoad checks the whole target, reopens external sources and verifies history before publication. Only the parent publishes the result. Changing the worker limit leaves the plan, request identity and retry rules intact. Batch checks use no persistent validation cache. The separate force path remains serial.

**Large writes.** Save a backup first and keep the working copy private until the command exits. For eight or more changed files confined to an existing `spec/` tree, the normal writer can build a complete private copy under `.specroad/write-state/staging/`. Allow space for a second copy of `spec/` on the same filesystem. The writer checks the original and the prepared tree, swaps both directory names atomically on Linux, then verifies the published files and receipts. Reopen files afterwards. Even unchanged files can have new inodes. Concurrent edits anywhere in the tree can be lost.

Small changes, mixed destinations, extra unmanaged files and unsupported directory exchange use the individual file writer. Both paths use the same validation, authorization, write marker and retry rules. A failed write can leave the project blocked. Preserve the affected copy for diagnosis. A dry run performs no swap.

Use one call for a group of authored records and edges. The input file or standard input (`--input -`) is an object containing an ordered, nonempty `operations` array. Use the usual [artifact type fields](#cmd-artifact-create). Here two goals and the link between them are prepared together.

```json
{"operations":[
  {"command_id":"artifact.create","as":"old","artifact_type":"goal","fields":{"title":"First goal","statement":"Read local files","owner":"team"}},
  {"command_id":"artifact.create","as":"next","artifact_type":"goal","fields":{"title":"Next goal","statement":"Read files offline","owner":"team"}},
  {"command_id":"relation.add","source":"@next","type":"supersedes","target":"@old"}
]}
```

```sh
specroad change batch --input batch.json --actor-type ai --actor-id editor \
  --request-id goals-1 --as-proposal --proposal-input proposal.json --summary --format json
```

| Row | Required fields and effect |
|---|---|
| `artifact.create` | `artifact_type`, `fields`; optional `as` defines a local name. SpecRoad allocates identity and audit metadata. |
| `artifact.update` | `target`, ordered RFC 6902 `patch`, and `expected_revision` or `expected_sha256` (both may be supplied). Controlled fields retain their standard protections. |
| `relation.add` | `source`, `type`, `target`; optional `rationale`, `position`. SpecRoad allocates the edge ID. |
| `relation.remove` | `source`, `relation_id`, `expected_sha256` of the existing edge and a `reason`. |
| `relation.replace` | All removal fields plus the new `type` and `target`; optional `rationale`, `position`. Removes the guarded edge and creates a new edge ID in the same transaction. |

Use `@name` only in `source` and `target` after the corresponding create. Names start with an ASCII letter and contain up to 64 letters, digits, underscores or hyphens. Literal text and patch values are preserved. A bad row leaves the whole project unchanged. To amend an existing proposal using fully specified proposal operations and per-operation explanations, use [proposal change add-batch](#cmd-proposal-change-add-batch).

<a id="linked-write-options" name="linked-write-options"></a>
##### Shared write options

Capture, refresh and batch accept `--actor-type`, `--actor-id`, `--request-id`, `--expected-model-root-sha256`, `--as-proposal`, `--proposal-input`, `--dry-run` and `--fail-on-change` with the [native write semantics](#cmd-artifact-update). For a retry after a lost response, repeat the original request ID with the same actor, inputs and guards. With `--summary`, normal output includes the plan digest, publication state, proposal ID when present, allocated IDs and local alias map. Omit it for the complete operation audit. IDs in a dry run are previews. Keep the IDs returned by the published direct change or stored proposal. The existing [explicit force options](#opt-force) retain their separate audit output.

<a id="source-sections" name="source-sections"></a>
##### Reimport by section with `--source-map`

Use a section map when one file feeds many artifacts. Your importer extracts the fields and declares which lines matter for each entry. SpecRoad reads those bytes, compares the proposed fields and records provenance. Moving an unchanged line can update the source inventory while leaving the requirement, its revision, its timestamps and its plan bindings intact.

**1. Identify the original.** In an initialized project, save this UTF-8 example as `sources/spec.md`.

```text
# Offline mode
[A] Readers can open local files.
[B] Writers can save local files.
Limit: 4 files.
```

Use one existing locator-only `source` artifact for this file, or create one once. Use the actual observation time. For example, on Linux run the following from the project root.

```sh
specroad artifact create source --title "Offline rules" --source-kind document \
  --locator sources/spec.md --captured-at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --actor-type human --actor-id editor --format json
```

Copy the allocated source ID from `outcome.created_artifacts` in the result. Keep independently approved sources and records with `excerpt` or `content_sha256` intact. They have their own original-byte contract. If needed, register a separate locator-only source for live imports.

**2. Map one entry.** Save the following as `sections.json`, replacing `SOURCE_ID`. The two JSON input filenames resolve from the calling directory. The original `path` names an unmanaged file or attachment under the project root and must equal the source locator. Links and paths outside the root are refused. Only one input can use `-` for standard input.

```json
{
  "format_version": "specroad-source-map-v1",
  "source_id": "SOURCE_ID",
  "path": "sources/spec.md",
  "method": {"name": "offline-rules", "version": "1"},
  "regions": {
    "scope": {"start": "# Offline mode"},
    "read": {"start": "[A] "},
    "limit": {"start": "Limit: "}
  },
  "entries": {
    "read-local": {"target": "@reader", "region": "read", "parents": ["scope"], "dependencies": ["limit"]}
  }
}
```

- Keep the entry key (`read-local`) stable within the source. Its target is an existing artifact ID or a named creation in the same batch. Map each target once. Use one map per source.
- Every region has a unique, case-sensitive line prefix `start`. Add an optional unique `end` prefix to include all lines through that line. A one-line region needs only `start`. Whitespace, encoding and line endings affect the byte digest. A stable prefix lets the text following it change.
- Declare enclosing conditions as `parents` in order and other relevant regions as `dependencies` in any order. Both lists default to empty. Declare only referenced regions. Your importer supplies the relationships and the procedure name and version. SpecRoad checks the selected bytes. It cannot infer an omitted rule from Markdown structure.

**3. Preview and publish.** Save this as `changes.json`. Mapped batches accept named creates and guarded updates, with one row per entry. Use a regular batch for links.

```json
{"operations":[{"command_id":"artifact.create","as":"reader","artifact_type":"goal",
  "fields":{"title":"Local reading","statement":"Readers can open local files.","owner":"team"}}]}
```

```sh
specroad change batch --input changes.json --source-map sections.json \
  --actor-type human --actor-id editor --dry-run --jobs 4 --format json
```

Inspect `outcome.source_map.entries`. The compact `--summary` also includes the report. Remove `--dry-run` to publish the complete batch. Use the real actor. An AI writer uses the proposal options shown above. A proposal stores the planned operations for separate review. An explicit request ID identifies a particular submission, including the input documents and original bytes. Use a fresh ID for a new comparison. A confirmed retry returns the saved transaction.

| Entry status | Next step |
|---|---|
| `content_changed` | Inspect the new record or proposed field changes. Check `changed_inputs` for accompanying provenance changes. |
| `provenance_only` | Review the initial binding or a changed region, parent, dependency or procedure with unchanged artifact fields. |
| `unchanged` | The entry needs no operation. The one-based line range is a current reading aid. |
| `needs_review` | The batch stops with exit 6. Inspect the source map in the diagnostic, resolve missing, duplicate or reversed anchors and check the target ID before retrying. |

**4. Repeat or edit.** Repeat the same unchanged input to verify a no-op. For an edit, replace `@reader` in the map with the published goal ID. Refresh its revision, update the original and provide the intended patch. For example, after changing line A, replace `GOAL_ID` and use the actual current revision.

```json
{"operations":[{"command_id":"artifact.update","target":"GOAL_ID","expected_revision":1,
  "patch":[{"op":"replace","path":"/statement","value":"Readers can open encrypted local files."}]}]}
```

An empty `patch` checks or attaches provenance alone. Existing guards still apply to unchanged rows. A named create cannot overwrite its existing target. For a first import into existing records, preview these updates separately and count initial bindings before comparing later edits. Earlier evidence stays in place. Keep `provenance` out of the input patch. A source change never automatically rebinds a plan or approves a review. The mapped route requires guarded authoring and rejects `--force`.

The source's `extensions["specroad.source-inventory"].states` holds one SHA-256 per distinct file state. In an entry's provenance, `extensions["specroad.section"].snapshot` indexes that array from zero on the named source. Retain the source history separately if you need to retrieve original bytes. An entirely unchanged import creates no new receipt or proposal.

**One-time migration of whole-file proofs.** On a copy of the exact old file and model, add `"migration": "file-sha256-v1"` at the map root. Use only explicit updates with empty patches and the current revision. Preview first. This checks one matching legacy proof per target against the original raw file digest and any recorded `path#Lfirst-Llast` range. The old proof remains readable. Inspect `outcome.source_map.migration.attach` and `already_bound` separately. Resolve any ambiguity from the old source before publishing.

Publish with a fresh request ID. If interrupted, check the write state and resolve any pending recovery before retrying the same submission with that ID. A new comparison with refreshed revisions should show zero attachments. Remove the migration field before importing edits.

Applying a saved plan or an approved proposal rechecks the mapped original against the source inventory, including after host authorization. A changed original stops publication. Prepare a new plan for the reviewed bytes. The same restriction on `--force` applies to these paths.

<a id="group-proposal" name="group-proposal"></a>
#### Command group `proposal`

Prepare, validate, review and apply a proposed change. Use `specroad proposal --help` to browse this level.

**Topics** · [`proposal apply`](#cmd-proposal-apply) · [`proposal change`](#group-proposal-change) · [`proposal check`](#cmd-proposal-check) · [`proposal create`](#cmd-proposal-create) · [`proposal review`](#cmd-proposal-review) · [`proposal show`](#cmd-proposal-show) · [`proposal validate`](#cmd-proposal-validate)

<a id="group-proposal-change" name="group-proposal-change"></a>
#### Command group `proposal change`

Edit the individual operations in a draft proposal. Use `specroad proposal change --help` to browse this level.

**Topics** · [`proposal change add`](#cmd-proposal-change-add) · [`proposal change add-batch`](#cmd-proposal-change-add-batch) · [`proposal change move`](#cmd-proposal-change-move) · [`proposal change remove`](#cmd-proposal-change-remove) · [`proposal change update`](#cmd-proposal-change-update)

<a id="group-proposal-review" name="group-proposal-review"></a>
#### Command group `proposal review`

Record the review decision on the expected proposal revision. Use `specroad proposal review --help` to browse this level.

**Topics** · [Record the review decision](#cmd-proposal-review) · [`proposal review start`](#cmd-proposal-review-start)

<a id="cmd-change-apply" name="cmd-change-apply"></a>
#### `specroad change apply`

Use the native plan file you reviewed and compare its preconditions with current project state. Preview before publication and retain the transaction result. On a conflict, inspect the changed input before planning again.

**Usage** `specroad change apply --actor-id <actor-id> --actor-type <actor-type> <plan_file> [options]`

**Example**

```sh
specroad change apply --actor-type human --actor-id author --dry-run change-plan.json
```

| Positional argument | Meaning |
| --- | --- |
| `plan_file` (required) | File containing the native change plan and its preconditions. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: unchanged plan, complete inventory, native writer. Publishes normative project changes through the native writer. Structured command ID `change.apply`, result schema `native-authoring-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type)
- Optional · [`--dry-run`](#opt-dry-run), [`--expected-model-root-sha256`](#opt-expected-model-root-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-create" name="cmd-proposal-create"></a>
#### `specroad proposal create`

State the intended change and rationale and identify the author. A draft can be inspected before any of its proposed operations are published. Retain the proposal ID and revision for edits.

**Usage** `specroad proposal create --actor-id <actor-id> --actor-type <actor-type> --rationale <rationale> --title <title> [options]`

**Example**

```sh
specroad proposal create --actor-type human --actor-id author --title 'Explicit proposal' --rationale 'Requested change' --dry-run
```

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: original contexts, native ordered plan, guarded writer. Publishes normative project changes through the native writer. Structured command ID `proposal.create`, result schema `proposal-authoring-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--rationale`](#opt-rationale), [`--title`](#opt-title)
- Optional · [`--base-scope`](#opt-base-scope), [`--dry-run`](#opt-dry-run), [`--fail-on-change`](#opt-fail-on-change), [`--model-provenance`](#opt-model-provenance), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

**Values in this command** · `--rationale` (proposal and relation edits record the reason) · `--title` (proposal create names the draft).

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-change-add" name="cmd-proposal-change-add"></a>
#### `specroad proposal change add`

Provide one prepared operation file and the current proposal revision. The recorded change gets its own identity within the proposal. Use `proposal show` to confirm its place in the sequence.

**Usage** `specroad proposal change add --actor-id <actor-id> --actor-type <actor-type> --expected-revision <expected-revision> --operation <operation> <proposal> [options]`

**Example**

```sh
specroad proposal change add --actor-type human --actor-id author --expected-revision 1 --operation operation.json --dry-run SR-PROP-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: original contexts, native ordered plan, guarded writer. Publishes normative project changes through the native writer. Structured command ID `proposal.change.add`, result schema `proposal-authoring-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision), [`--operation`](#opt-operation)
- Optional · [`--dry-run`](#opt-dry-run), [`--fail-on-change`](#opt-fail-on-change), [`--position`](#opt-position), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-change-add-batch" name="cmd-proposal-change-add-batch"></a>
#### `specroad proposal change add-batch`

**Usage** `specroad proposal change add-batch <proposal> --expected-revision <revision> --input <file> --actor-type <type> --actor-id <actor-id> [options]`

The required `proposal` argument identifies the draft to edit. Append several operations to **one proposal** in one transaction. Supply the proposal ID or managed original, its current revision and a nonempty JSON array. Each array entry has the same shape as the single-operation input to `proposal change add`. SpecRoad preserves the array order, assigns each new row a stable change ID and advances the proposal revision and content revision once. Existing rows keep their identities. An edit to previously reviewed content returns the proposal to `draft`.

```sh
# Combine two existing proposal-operation-v1 input files in order.
jq -s '.' first-operation.json second-operation.json > operations.json
specroad proposal change add-batch "$PROPOSAL" --expected-revision 1 \
  --input operations.json --actor-type ai --actor-id planner \
  --request-id plan-ops-1 --dry-run --format json
```

Set `PROPOSAL` to the ID from `proposal create` or `proposal show` and use the revision reported by `proposal show`. Each input object supplies `format_version` (`proposal-operation-v1`), `operation` (the native change operation with its target and guards) and `explanation` (`rationale`, `requirement_or_issue_ids`, `sources`, `assumptions` and `confidence`). A proposal created by AI requires numeric confidence for each row. Pipe the array to `--input -` to avoid an intermediate file.

Remove `--dry-run` to publish through the authorized host. An invalid entry leaves the draft untouched. Item-specific errors report a zero-based `operation_index` and JSON `pointer`. For example, `/1/operation` refers to the second entry. A stale revision or reuse of a request ID for different operations produces a conflict. After a lost response, retry with the **original** request ID, revision and identical ordered input. The receipt returns the original change IDs. Review and apply are separate commands.

**Structured command** `proposal.change.add-batch`. **Result** `proposal-authoring-v1`, including `changed_change_ids` in input order. Output formats are `pretty` (default) and `json`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision), [`--input`](#opt-input)
- Optional · [`--dry-run`](#opt-dry-run), [`--fail-on-change`](#opt-fail-on-change), [`--request-id`](#opt-request-id). A publishing AI or CI actor must supply a request ID.
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-change-update" name="cmd-proposal-change-update"></a>
#### `specroad proposal change update`

Use the operation’s change ID inside the identified proposal and supply the replacement operation. Bind the current proposal revision so another editor’s changes cannot be overwritten unnoticed.

**Usage** `specroad proposal change update --actor-id <actor-id> --actor-type <actor-type> --expected-revision <expected-revision> --operation <operation> <proposal> <change_id> [options]`

**Example**

```sh
specroad proposal change update --actor-type human --actor-id author --expected-revision 1 --operation operation.json --dry-run SR-PROP-00000000000000000000000000 CHG-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |
| `change_id` (required) | Identity of the change inside this proposal. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: original contexts, native ordered plan, guarded writer. Publishes normative project changes through the native writer. Structured command ID `proposal.change.update`, result schema `proposal-authoring-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision), [`--operation`](#opt-operation)
- Optional · [`--dry-run`](#opt-dry-run), [`--fail-on-change`](#opt-fail-on-change), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-change-remove" name="cmd-proposal-change-remove"></a>
#### `specroad proposal change remove`

Identify the change by its own ID and bind the proposal revision. Removing it changes the draft operation list. Recheck later operations for references to something this one would have created.

**Usage** `specroad proposal change remove --actor-id <actor-id> --actor-type <actor-type> --expected-revision <expected-revision> <proposal> <change_id> [options]`

**Example**

```sh
specroad proposal change remove --actor-type human --actor-id author --expected-revision 1 --dry-run SR-PROP-00000000000000000000000000 CHG-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |
| `change_id` (required) | Identity of the change inside this proposal. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: original contexts, native ordered plan, guarded writer. Publishes normative project changes through the native writer. Structured command ID `proposal.change.remove`, result schema `proposal-authoring-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision)
- Optional · [`--dry-run`](#opt-dry-run), [`--fail-on-change`](#opt-fail-on-change), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-change-move" name="cmd-proposal-change-move"></a>
#### `specroad proposal change move`

Set the change’s zero-based position within its proposal. Execution order matters when operations depend on earlier results. Inspect the new sequence and check it again before opening review.

**Usage** `specroad proposal change move --actor-id <actor-id> --actor-type <actor-type> --expected-revision <expected-revision> --position <position> <proposal> <change_id> [options]`

**Example**

```sh
specroad proposal change move --actor-type human --actor-id author --expected-revision 1 --position 0 --dry-run SR-PROP-00000000000000000000000000 CHG-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |
| `change_id` (required) | Identity of the change inside this proposal. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: original contexts, native ordered plan, guarded writer. Publishes normative project changes through the native writer. Structured command ID `proposal.change.move`, result schema `proposal-authoring-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision), [`--position`](#opt-position)
- Optional · [`--dry-run`](#opt-dry-run), [`--fail-on-change`](#opt-fail-on-change), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-show" name="cmd-proposal-show"></a>
#### `specroad proposal show`

Read the proposal’s current revision, operation sequence and review state together. Use the returned revision for the next guarded edit or review action.

**Usage** `specroad proposal show <proposal> [options]`

**Example**

```sh
specroad proposal show SR-PROP-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |

**Inputs and effects.** Requires readable project data. Inputs: original contexts, current host verifier. Reads the selected inputs. Structured command ID `proposal.show`, result schema `proposal-show-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-validate" name="cmd-proposal-validate"></a>
#### `specroad proposal validate`

Inspect the proposal’s formal structure and stored bindings. Follow with `proposal check` when you also need to know whether the changes fit the current project and gates.

**Usage** `specroad proposal validate <proposal> [options]`

**Example**

```sh
specroad proposal validate SR-PROP-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |

**Inputs and effects.** Requires readable project data. Inputs: proposal original, complete native basis. Reads the selected inputs. Structured command ID `proposal.validate`, result schema `proposal-validation-v1`.

**Output formats** · `pretty`, `json`, `sarif`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-check" name="cmd-proposal-check"></a>
#### `specroad proposal check`

Check the current draft against its live project context. Resolve stale references, blocked operations or missing gates before requesting a review decision on that revision.

**Usage** `specroad proposal check <proposal> [options]`

**Example**

```sh
specroad proposal check SR-PROP-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |

**Inputs and effects.** Requires readable project data. Inputs: proposal original, complete native basis. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `proposal.check`, result schema `proposal-check-v1`.

**Output formats** · `pretty`, `json`, `sarif`. Default `pretty`.

**Options for this command**

- Optional · [`--keep-workspace`](#opt-keep-workspace)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-review-start" name="cmd-proposal-review-start"></a>
#### `specroad proposal review start`

Open review only when the ordered changes and bindings are ready to inspect. Supply the expected revision. Record the subsequent decision against the revision visible to the reviewer.

**Usage** `specroad proposal review start --actor-id <actor-id> --actor-type <actor-type> --expected-revision <expected-revision> <proposal> [options]`

**Example**

```sh
specroad proposal review start --expected-revision 1 --actor-type human --actor-id author --dry-run SR-PROP-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: proposal original, complete native basis, fresh check, host authority. Publishes normative project changes through the native writer. Structured command ID `proposal.review.start`, result schema `proposal-review-start-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision)
- Optional · [`--dry-run`](#opt-dry-run), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-review" name="cmd-proposal-review"></a>
#### `specroad proposal review`

Record the reviewer's explicit `approved`, `rejected` or `withdrawn` decision against the bound proposal content. Use `proposal show` to confirm the outcome. A withdrawal needs a comment and belongs to the reviewer who made the approval. Review start, a successful check and a submitted batch each leave the approval decision open.

**Who can approve a proposal?** Set `validation_policy.proposal_reviewers` in `specroad.json`. The project keeps authorship and reviewer identity in its audit history.

| Project setting | Eligible reviewers |
| --- | --- |
| `human_or_ai` | Humans and AI. The AI that authored the proposal can approve its own draft. This is the setting for new projects. |
| `human_or_independent_ai` | Humans and AI. An AI reviewer must have a different host-verified actor identity from the proposal's creator. |
| `human_only` | Humans only. Use this to disable AI approval. Existing projects that omit the setting also use this policy. |

A proposal requires at least one current, eligible approval. `validation_policy.minimum_human_proposal_approvals` sets a separate human quorum. A new project starts at `0`. Set it to `1` or higher to require that many distinct humans even when AI review is enabled. In human-only mode the effective minimum is at least one. To opt an existing project into self-approval by AI alone, **set both keys** to `human_or_ai` and `0`. Proposal review policy applies only to proposals. Relation reviews, verification evidence and explicit human sign-offs retain their own requirements.

After `proposal review start`, read the current revision and have the reviewer assess the actual changes. An authorized host can record the author's explicit decision using its real AI identity:

```sh
specroad proposal review "$PROPOSAL" --expected-revision 3 --decision approved \
  --actor-type ai --actor-id planner --request-id review-ops-1 \
  --comment "Reviewed both operations against the requested behavior."
```

A dry run shows the projected status without granting approval. The result distinguishes effective human and AI approvals when AI review is enabled. Approval remains bound to the reviewed content, plan and base. A subsequent content edit requires review of the new revision. Historical author and reviewer evidence and the host's write authority still matter when applying it.

**Usage** `specroad proposal review --actor-id <actor-id> --actor-type <actor-type> --decision <decision> --expected-revision <expected-revision> <proposal> [options]`

**Example**

```sh
specroad proposal review --expected-revision 2 --decision approved --actor-type human --actor-id reviewer --dry-run SR-PROP-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: proposal original, complete native basis, project reviewer policy, explicit review decision, host authority. Publishes normative project changes through the native writer. Structured command ID `proposal.review`, result schema `proposal-review-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--decision`](#opt-decision), [`--expected-revision`](#opt-expected-revision)
- Optional · [`--comment`](#opt-comment), [`--dry-run`](#opt-dry-run), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

**Values in this command** · `--decision` (review commands record the decision taken, approved / rejected / withdrawn).

[Back to Changes, proposals and review](#family-changes)

<a id="cmd-proposal-apply" name="cmd-proposal-apply"></a>
#### `specroad proposal apply`

Select the reviewed revision and verify that the project’s required approvals and host authority are still current. Preview first. Retain the resulting receipt and created or changed identities after successful publication.

**Usage** `specroad proposal apply --actor-id <actor-id> --actor-type <actor-type> --expected-revision <expected-revision> <proposal> [options]`

**Example**

```sh
specroad proposal apply --expected-revision 3 --actor-type human --actor-id publisher --dry-run SR-PROP-00000000000000000000000000
```

| Positional argument | Meaning |
| --- | --- |
| `proposal` (required) | Identity of the proposal to inspect or edit. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: proposal original, complete native basis, project reviewer policy, current proposal approval, host authority. Publishes normative project changes through the native writer. Structured command ID `proposal.apply`, result schema `proposal-apply-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-revision`](#opt-expected-revision)
- Optional · [`--checked-work`](#opt-checked-work), [`--dry-run`](#opt-dry-run), [`--request-id`](#opt-request-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Changes, proposals and review](#family-changes)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-exchange" name="family-exchange"></a>
### 5.8 Bundles, export and import

Choose native transport when preserving a project or runtime, and interchange when another tool needs mapped data.

- [**bundle**](#group-bundle) — Package, verify and extract a project or a declared subset.
  - [`create`](#cmd-bundle-create) · [`verify`](#cmd-bundle-verify) · [`extract`](#cmd-bundle-extract)
- [`export`](#cmd-export)
- [**import**](#group-import) — Plan and apply an import of external project data.
  - [`plan`](#cmd-import-plan) · [`apply`](#cmd-import-apply)

<a id="chatbot-round-trip"></a>
#### Edit a project in a chatbot and return it to the same Git checkout

This walkthrough starts in a clean Git checkout registered with PatchHarbor. You keep the checkout at its exported state while the chatbot revises the specification. You will bring back the actual requirements, relationships and native Markdown implementation plan. You need Git and Bash on the host. The remote workspace needs CPython 3.10–3.14 on Linux x86-64. [Get the chatbot tools](#chatbot-start)

Use the same SpecRoad release at both ends. The trusted PatchHarbor file for
this release is `patchharbor-2.0.6.pyz` (SHA-256
`e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6`). Check it
against the release checksums independently of the project archive.

**1. Export on the original host.** Start at the directory containing `specroad.json`. The project can be the repository root or a subdirectory. Put the release ZIP and the independently obtained `SHA256SUMS` from its trusted tag in a private directory **outside** the repository. The following commands share one Bash shell.

```bash
set -euo pipefail
cd /path/to/my-project
export PROJECT="$PWD" REPO="$(git rev-parse --show-toplevel)"
git rev-parse HEAD
git status --short --untracked-files=all
# Continue with an empty status. Use a fresh directory, owned by your account.
export X="$(mktemp -d)" TOOLS
TOOLS="$X/tools"
mkdir "$TOOLS" "$X/send" "$X/receive"
cp /path/to/downloads/{specroad-chatbot.zip,SHA256SUMS} "$X/"
(cd "$X" && sha256sum --check --ignore-missing SHA256SUMS)
unzip -q "$X/specroad-chatbot.zip" -d "$TOOLS"
export PH=patchharbor-2.0.6.pyz
SR_HASH=$(awk '$2=="specroad.pyz" {print $1}' "$X/SHA256SUMS")
PH_HASH=$(awk -v name="$PH" '$2==name {print $1}' "$X/SHA256SUMS")
(cd "$TOOLS" && printf '%s  %s\n' "$SR_HASH" specroad.pyz "$PH_HASH" "$PH" | sha256sum -c -)
sr() { python3 "$TOOLS/specroad.pyz" "$@"; }
sr bundle create --project "$PROJECT" --profile ai-runtime --direction outbound \
  --specroad-pyz "$TOOLS/specroad.pyz" --specroad-pyz-sha256 "$SR_HASH" \
  --patchharbor-pyz "$TOOLS/$PH" --patchharbor-pyz-sha256 "$PH_HASH" \
  --output-root "$X/send" --output outbound.zip --format json > "$X/export.json"
export OUT_SHA="$(sha256sum "$X/send/outbound.zip" | cut -d' ' -f1)"
sha256sum "$X/specroad-chatbot.zip" "$X/send/outbound.zip"
```

The export writes a PatchHarbor **State** ZIP and the complete **`outbound.zip`**.
The latter already includes the State under the existing path
`reference/result.zip`. Send the complete outbound archive. A State records
the repository snapshot. A **Result** records an execution and cannot stand
in for that snapshot.

Retain the original `outbound.zip`. Its manifest binds the registered repository ID, base commit, working-tree fingerprint and fingerprint algorithm, the project’s location in that repository and its model root. The full archive digest identifies this particular handoff. Inspect the outbound scope before sharing a repository snapshot. Upload **specroad-chatbot.zip** and **outbound.zip**. Supply the four full digests for the starter ZIP, outbound ZIP and two PYZs separately from the uploaded files. The recipient checks them against these trusted values.

**2. Open and edit in the external chatbot.** Start with a new directory containing the two uploads. As in the quickstart, verify the starter against the supplied digest, extract it under `tools/` and verify both PYZs. In the following Bash example set `IN` to that directory’s absolute path, `PH` to the versioned filename in the starter, and `PH_HASH` and `OUT_SHA` to the full digests supplied by the operator.

```bash
cd "$IN"
tool() { python3 "$IN/tools/specroad.pyz" "$@"; }
args=(--profile ai-runtime --patchharbor-pyz "$IN/tools/$PH"
      --patchharbor-pyz-sha256 "$PH_HASH" --expected-sha256 "$OUT_SHA")
tool bundle verify "${args[@]}" --runtime-workspace "$IN/check" "$IN/outbound.zip"
tool bundle extract "${args[@]}" --runtime-workspace "$IN/open" \
  --output "$IN/session" "$IN/outbound.zip"
tool validate --project "$IN/session/project" --strict --format json
```

Use a fresh external workspace for each transport operation. The project is `session/project`; `session/reference` holds the originals. In a Python-only chat, call the same interface directly with `sys.path.insert(0, "/absolute/path/to/tools/specroad.pyz")`, `from specroad.cli import main`, then `main(["bundle", "verify", ...])` with the individual argument strings shown above. Check the returned exit code on each call.

**Prompt for the editing session**

```text
Work in session/project. Show me the stable IDs and current wording of the two requirements I select, and the implementation-plan entry that covers them. Ask what I want changed. Preview the changes, including the entry's requirement bindings. Once I confirm, use the authorized SpecRoad writer to make the edits inside this workspace. Keep existing identities. Show the resulting wording and links and run strict validation. I may request a second revision. After I accept the result, return the complete edited project as edited-project.zip with its full SHA-256. Report a missing write capability or a failing check before claiming a change was saved.
```

Use the [authoring commands](#family-authoring) and the [plan entry commands](#cmd-plan-entry-update) to inspect revisions, bind the entry to the actual requirements and reread the saved records. A Python host performing a gated write supplies its own trusted publication authority. A chat with preview-only access needs that capability before promising saved edits. After the first edit, ask for a revision in the same chat, such as “Keep the first requirement as written. Make the second one say what happens on empty input. Show me both final statements, their revisions and the entry that covers them.”

**In the chatbot workspace**, set `REQ_A`, `REQ_B` and `PLAN_ID` to the stable IDs displayed for this project. Reread the saved requirements and inspect the plan's coverage before accepting the result.

```bash
tool artifact show "$REQ_A" --project "$IN/session/project" --format json
tool artifact show "$REQ_B" --project "$IN/session/project" --format json
tool plan coverage "$PLAN_ID" --project "$IN/session/project" --format json
```

After the last revision, validate **the edited project** and create the return in the chatbot workspace.

```bash
mkdir "$IN/return"
tool validate --project "$IN/session/project" --strict --format json
tool bundle create --scope project --project "$IN/session/project" \
  --output-root "$IN/return" --output edited-project.zip
sha256sum "$IN/return/edited-project.zip"
```

Download **edited-project.zip** to the original host’s `$X/receive/` and record its digest as `EDIT_SHA`. A full project bundle carries all current model records, native plan files, normative resources, referenced attachments and archive objects, and portable completed receipts. Ordinary repository source, CI configuration, unreferenced files and Git history travel separately if you also asked the chatbot to edit them. This full return has a SpecRoad project manifest. The bound PatchHarbor proposal-return channel is described [below](#chatbot-proposal-return).

**3. Verify and integrate on the unchanged original host.** In the original shell, verify the retained outbound, the returned bytes and their project scopes. Inspect the returned project in a fresh sibling directory. Keep both archives for comparison. Supply the actual `EDIT_SHA` received from the chatbot.

```bash
cd "$PROJECT"
sr bundle verify --profile ai-runtime --runtime-workspace "$X/host-check" \
  --patchharbor-pyz "$TOOLS/$PH" --patchharbor-pyz-sha256 "$PH_HASH" \
  --expected-sha256 "$OUT_SHA" "$X/send/outbound.zip"
sr bundle verify --expected-sha256 "$EDIT_SHA" "$X/receive/edited-project.zip"
RETURNED=$(mktemp -d "$(dirname "$REPO")/specroad-return-XXXXXXXX")
sr bundle extract --expected-sha256 "$EDIT_SHA" --output "$RETURNED" "$X/receive/edited-project.zip"
sr validate --project "$RETURNED" --strict
python3 - "$X/send/outbound.zip" "$X/base.zip" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as archive, open(sys.argv[2], "xb") as out:
    out.write(archive.read("project/project.zip"))
PY
BASE_SHA=$(sha256sum "$X/base.zip" | cut -d' ' -f1)
python3 -I "$TOOLS/project-diff.py" "$X/base.zip" "$BASE_SHA" \
  "$X/receive/edited-project.zip" "$EDIT_SHA" > "$X/changes.patch"
```

The `project-diff.py` included in the starter verifies both complete archives and compares their declared payloads. The patch can add, modify and delete project files, including Markdown and binary attachments. Extraction markers, local locks, unrelated files and `.git` are outside that comparison. An empty patch means the project payloads are identical.

Before writing, confirm the live repository still matches the outbound capture. Use the same registered account and trusted PatchHarbor runtime that produced the handoff. The following host check also works for a project in a subdirectory.

```bash
check_base() {
  python3 -I - "$TOOLS/$PH" "$X/send/outbound.zip" "$REPO" "$PROJECT" <<'PY'
import json, sys, zipfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from patchharbor import api
with zipfile.ZipFile(sys.argv[2]) as z:
    manifest = json.loads(z.read("handoff.json"))
repo, project = map(Path, sys.argv[3:])
live = api.context(repo, capture_mode="safe")
fields = ("repo_id", "base_commit", "fingerprint_algorithm", "state_fingerprint")
if live.dirty or project.relative_to(repo).as_posix() != manifest["project_path"] or any(
        str(getattr(live, k)) != manifest["reference"][k] for k in fields):
    raise SystemExit("Local state differs. Keep the patch and use the advanced workflow.")
print("Matched", live.base_commit, live.state_fingerprint)
PY
}
git -C "$REPO" rev-parse HEAD
git -C "$REPO" status --short --untracked-files=all
check_base
```

Review the actual patch before approving it. For a nonempty patch, **Git** performs the local integration. Run from the repository root, prefix paths when the project is nested, and keep the checkout idle between the check and the write.

```bash
cd "$REPO"
prefix=$(git -C "$PROJECT" rev-parse --show-prefix)
apply_args=(-p1 --whitespace=nowarn)
if [[ -n "$prefix" ]]; then apply_args+=(--directory="${prefix%/}"); fi
git apply "${apply_args[@]}" --stat "$X/changes.patch"
less "$X/changes.patch"
check_base && git apply "${apply_args[@]}" --check "$X/changes.patch" &&
  git apply "${apply_args[@]}" "$X/changes.patch"
git status --short --untracked-files=all
git diff -- "$PROJECT"
sr validate --project "$PROJECT" --strict
```

Inspect new files listed by `git status` as well. For a byte-level check, export the integrated checkout again and compare both full project payloads. Run on the original host.

```bash
sr bundle create --project "$PROJECT" --scope project --output-root "$X" --output integrated.zip
python3 -I "$TOOLS/project-diff.py" "$X/receive/edited-project.zip" "$EDIT_SHA" \
  "$X/integrated.zip" "$(sha256sum "$X/integrated.zip" | cut -d' ' -f1)" > "$X/remaining.patch"
test ! -s "$X/remaining.patch"
```

The accepted changes are now in the original working tree for normal Git review and commit.

<a id="chatbot-three-way"></a>
##### Advanced · the local project also changed

Use a separate example. Start both sides from the same outbound capture. The chatbot and a local editor change the same requirement title, and the local editor also changes a second requirement. Keep the chatbot’s new title and the local edit to the second requirement. Use the retained `base.zip` from the handoff, the current `$PROJECT` and the verified `edited-project.zip` as three distinct sources. Leave these sources stationary throughout planning and resolution.

**On the local host**, obtain identity history from Git creation commits or authenticated creation receipts. The example below is for a small project whose tracked identities were all created together in a known commit, with only scalar edits on either side since export. Inspect that commit and both edit histories to establish this first. Set `CREATION_COMMIT` to its full commit hash. For projects with multiple creation events, supply each identity’s actual origin from your history provider. An ID match alone cannot establish shared ancestry.

```bash
git show --stat "$CREATION_COMMIT"
export CREATION_COMMIT
python3 -I - "$TOOLS/specroad.pyz" "$X" "$PROJECT" <<'PY'
import json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from specroad.merge import SourceRequest, load_merge_sources
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.snapshots.inventory import source_resource_rows
x, local = map(Path, sys.argv[2:])
roles = {"base": (x/"base.zip", "bundle"), "ours": (local, "local"),
         "theirs": (x/"receive/edited-project.zip", "bundle")}
inputs = {r: {"root": str(p), "kind": k, "reference": None} for r, (p, k) in roles.items()}
sources = load_merge_sources(*(SourceRequest(**v) for v in inputs.values()))
rows = []
base_ids = set()
for role in roles:
    inventory, _ = source_resource_rows(getattr(sources, role))
    ids = {key for key, (ident, _) in inventory.items() if ident["kind"] not in ("archive", "attachment")}
    if role == "base":
        base_ids = ids
    elif ids != base_ids:
        raise SystemExit("This scalar-edit example needs real creation history for the other identities.")
    for key in sorted(ids):
        ident, _ = inventory[key]
        rows.append({"role": role, "identity": ident, "origin": {"namespace": "git-creation",
                     "creation_event": os.environ["CREATION_COMMIT"] + "/" + key.decode()}})
history = {"history_format_version": "merge-history-input-v1",
           "source_bindings_sha256": sources.sha256, "observations": rows}
(x/"history.json").write_bytes(jcs(history))
(x/"inputs.json").write_bytes(jcs({"format_version": "merge-resolution-inputs-v1",
                                   "sources": inputs, "history": history}))
PY
```

**On the local host**, plan and inspect. The initial result contains the exact conflict-plan bytes in base64. Keep those bytes when a later command expects their hash. These examples use `jq` and GNU `base64`.

```bash
sides=(--base "$X/base.zip" --base-kind bundle --ours "$PROJECT"
       --theirs "$X/receive/edited-project.zip" --theirs-kind bundle)
plan=(--history "$X/history.json" --plan-id MP-00000000000000000000000001)
sr merge plan "${sides[@]}" "${plan[@]}" --format json > "$X/preparation.json"
jq -er '.result.plan_bytes_base64' "$X/preparation.json" | base64 -d > "$X/conflicts.json"
sr merge conflicts "$X/conflicts.json" --format json
```

Choose the displayed conflict ID for the overlapping title and set `CONFLICT` to it. Verify the target ID and field pointer before taking the chatbot’s value. The separate local change should remain automatic. If more conflicts appear, resolve each against the latest resolution plan and hash.

```bash
hashfile() { sha256sum "$1" | cut -d' ' -f1; }
sr merge resolve "$X/conflicts.json" --conflict "$CONFLICT" --take theirs \
  --inputs "$X/inputs.json" --expected-plan-sha256 "$(hashfile "$X/conflicts.json")" \
  --actor-type human --actor-id local-editor --resolved-at "$(date -u +%FT%TZ)" \
  --format json > "$X/decision.json"
# Write the native canonical object without jq's trailing newline.
save_result() {
  python3 -I - "$TOOLS/specroad.pyz" "$1" "$2" "$3" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from specroad.model.canonical import canonical_json_bytes
Path(sys.argv[4]).write_bytes(canonical_json_bytes(json.loads(Path(sys.argv[2]).read_bytes())["result"][sys.argv[3]]))
PY
}
save_result "$X/decision.json" plan "$X/resolved.json"
sr merge conflicts "$X/resolved.json" --format json
sr merge plan "${sides[@]}" "${plan[@]}" --resolutions "$X/resolved.json" \
  --expected-plan-sha256 "$(hashfile "$X/resolved.json")" --for-apply --project "$PROJECT" \
  --change-plan-id CP-chatbot-merge --actor-type human --actor-id local-editor \
  --planned-at "$(date -u +%FT%TZ)" --format json > "$X/publication.json"
save_result "$X/publication.json" change_plan "$X/change-plan.json"
CHANGE_SHA=$(jq -er '.result.change_plan_sha256' "$X/publication.json")
mkdir "$X/backup"
publish=(merge apply "$X/change-plan.json" "${sides[@]}" --project "$PROJECT"
         --expected-plan-sha256 "$CHANGE_SHA" --backup-root "$X/backup"
         --backup source.zip --transaction-id chatbot-merge)
sr "${publish[@]}" --dry-run --format json
```

**On the authorized local host**, invoke the same `publish` arguments without `--dry-run` through your registered writer. For a Python host, pass the argument list to `specroad.cli.main(argv, context_builder=InvocationContextBuilder(publication_authority=host_authority))` using its real `PublicationAuthority`. Obtain this trusted object from the host’s existing authentication and authorization integration. The native writer creates or verifies `backup/source.zip`, rechecks the sources and records the transaction. Finish with `sr validate --project "$PROJECT" --strict`, show both requirements and inspect the Git diff for both intended edits. [Merge command reference](#family-integration)

<a id="chatbot-proposal-return"></a>
##### Optional · return a reviewable proposal

Choose this path at the outset if you want a PatchHarbor-bound draft. Open the **original** outbound into a fresh sandbox. Prepare one explicit proposal in that copy; it may contain several operations. Apart from the new proposal, its project must match the outbound reference. Use the full-project route above for a workspace that already contains other completed edits.

**In the chatbot workspace**, set `PROPOSAL` to the absolute path of the prepared proposal and use a fresh external output directory.

```bash
mkdir "$IN/proposals"
tool bundle create --profile ai-runtime --direction return --project "$IN/session/project" \
  --reference "$IN/session/reference/outbound.zip" --expected-sha256 "$OUT_SHA" \
  --proposal "$PROPOSAL" --patchharbor-pyz "$IN/tools/$PH" --patchharbor-pyz-sha256 "$PH_HASH" \
  --output-root "$IN/proposals" --output proposal-return.zip
sha256sum "$IN/proposals/proposal-return.zip"
```

A `no_changes` outcome carries no ZIP. Otherwise download **proposal-return.zip** and communicate its SHA-256. **On the registered local Linux host**, use the receiving integration with a fresh external workspace. This Python example assumes the host has already supplied its trusted authorization callback and publication authority, and that the paths and hashes come from the operator.

```python
from specroad.transport.return_receive import ReturnReceiver

receiver = ReturnReceiver(proposal_zip, expected_sha256=proposal_sha, reference=outbound_zip,
    reference_sha256=outbound_sha, repository=repository, workspace=new_workspace,
    patchharbor_pyz=trusted_patchharbor, patchharbor_pyz_sha256=patchharbor_sha,
    authorize_transport=host_authorize_transport, authority=host_publication_authority)
receipt = receiver.receive()
```

Check `receipt["patchharbor"]["success"]` separately from the draft status.
After a guarded execution, `result_status` describes Result publication and
`attempt_persistence` reports whether PatchHarbor saved an automatic attempt.
For a repeat observation, supply the successful non-dry-run Execute Result and
its independent digest as `prior_result` and `prior_result_sha256`. Keep the
original draft receipt. Never retry a write solely because a report is missing.

The host refuses a stale bound return. Preserve the package and original reference if the checkout changed. A `proposal_received` receipt establishes a local draft. Run `proposal validate` and `proposal check`, inspect its diff, obtain the reviews and approvals required by project policy, then run `proposal apply` through the local writer. [Proposal commands](#family-changes) · [Host receiver contract](docs/development/Transport_Return.md)

<a id="group-bundle" name="group-bundle"></a>
#### Command group `bundle`

Package, verify and extract a project or a declared subset. Use `specroad bundle --help` to browse this level.

**Topics** · [`bundle create`](#cmd-bundle-create) · [`bundle extract`](#cmd-bundle-extract) · [`bundle verify`](#cmd-bundle-verify)

<a id="group-import" name="group-import"></a>
#### Command group `import`

Plan and apply an import of external project data. Use `specroad import --help` to browse this level.

**Topics** · [`import apply`](#cmd-import-apply) · [`import plan`](#cmd-import-plan)

<a id="cmd-bundle-create" name="cmd-bundle-create"></a>
#### `specroad bundle create`

Choose a complete or partial scope according to what the recipient needs. For an AI round trip, use the explicit outbound or return profile with trusted runtime identities and the reference package. Retain the archive’s full digest.

**Usage** `specroad bundle create [options]`

**Examples**

```sh
specroad bundle create --scope project --output generated/project.zip --format json
specroad bundle create --profile ai-runtime --direction outbound --project /project --patchharbor-pyz /trusted/patchharbor-2.0.6.pyz --patchharbor-pyz-sha256 e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6 --specroad-pyz /trusted/specroad.pyz --specroad-pyz-sha256 2222222222222222222222222222222222222222222222222222222222222222 --output-root /output --output outbound.zip
specroad bundle create --profile ai-runtime --direction return --project /sandbox/project --reference /sandbox/reference/outbound.zip --expected-sha256 1111111111111111111111111111111111111111111111111111111111111111 --proposal /sandbox/proposal.json --patchharbor-pyz /trusted/patchharbor-2.0.6.pyz --patchharbor-pyz-sha256 e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6 --output-root /output --output return.zip
```

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project inventory, completed receipt inventory. Creates the declared output outside the normative project data. Structured command ID `bundle.create`, result schema `bundle-create-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--profile ai-runtime --direction outbound` | Requires readable project data. The bound Git repository and required objects must be available. Inputs: explicit runtime hashes, registered repository, complete project and receipts, external output, safe reference contract 1. Publishes a transport package and its bound handoff data. External effects: external_work_directory. Result `bundle-create-v1`. |
| `--profile ai-runtime --direction return` | Requires readable project data. Inputs: original outbound, explicit proposal, external runtime hash, external output. Creates the declared output outside the normative project data. Result `proposal-return-export-v1`. |

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--direction`](#opt-direction), [`--document`](#opt-document), [`--exclude-operational-receipts`](#opt-exclude-operational-receipts), [`--expected-sha256`](#opt-expected-sha256), [`--output`](#opt-output), [`--output-root`](#opt-output-root), [`--patchharbor-pyz`](#opt-patchharbor-pyz), [`--patchharbor-pyz-sha256`](#opt-patchharbor-pyz-sha256), [`--profile`](#opt-profile), [`--proposal`](#opt-proposal), [`--reference`](#opt-reference), [`--release`](#opt-release), [`--runtime-profile`](#opt-runtime-profile), [`--scope`](#opt-scope), [`--specroad-pyz`](#opt-specroad-pyz), [`--specroad-pyz-sha256`](#opt-specroad-pyz-sha256)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

**Values in this command** · `--profile` (repeatable) · `--scope` (exchange selects the transport population, project / document / release).

[Back to Bundles, export and import](#family-exchange)

<a id="cmd-bundle-verify" name="cmd-bundle-verify"></a>
#### `specroad bundle verify`

Verify the original bytes before extraction. Check the declared scope, closure, expected digest and, for transported runtimes, the appropriate trust inputs. An intact partial archive can still omit records outside its boundary.

**Usage** `specroad bundle verify <file> [options]`

**Examples**

```sh
specroad bundle verify --format json project.zip
specroad bundle verify --profile ai-runtime --patchharbor-pyz /trusted/patchharbor-2.0.6.pyz --patchharbor-pyz-sha256 e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6 --runtime-workspace /scratch/new-verification /input/outbound.zip
```

| Positional argument | Meaning |
| --- | --- |
| `file` (required) | Path of the existing input file named in the example. |

**Inputs and effects.** Requires readable explicit inputs. Inputs: explicit bundle input, optional external hash. Reads the selected inputs. Structured command ID `bundle.verify`, result schema `bundle-verify-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--profile ai-runtime` | Requires readable explicit inputs. Inputs: explicit handoff, standalone runtime hash, external private workspace, complete native reference and project. Creates the declared output outside the normative project data. Write access: runtime_workspace. Result `ai-runtime-verify-v1`. |

**Options for this command**

- Optional · [`--expected-sha256`](#opt-expected-sha256), [`--patchharbor-pyz`](#opt-patchharbor-pyz), [`--patchharbor-pyz-sha256`](#opt-patchharbor-pyz-sha256), [`--profile`](#opt-profile), [`--runtime-workspace`](#opt-runtime-workspace)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--profile` (repeatable).

[Back to Bundles, export and import](#family-exchange)

<a id="cmd-bundle-extract" name="cmd-bundle-extract"></a>
#### `specroad bundle extract`

Select a fresh destination and verify the source archive and declared scope. Inspect the extracted project or runtime workspace before passing it on. Keep the original archive for checks and any bound return.

**Usage** `specroad bundle extract --output <output> <file> [options]`

**Examples**

```sh
specroad bundle extract --output project --format json project.zip
specroad bundle extract --profile ai-runtime --patchharbor-pyz /trusted/patchharbor-2.0.6.pyz --patchharbor-pyz-sha256 e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6 --runtime-workspace /scratch/new-verification --output /sandbox/new-project /input/outbound.zip
```

| Positional argument | Meaning |
| --- | --- |
| `file` (required) | Path of the existing input file named in the example. |

**Inputs and effects.** Requires a suitable destination and access to its parent directory. Inputs: verified bundle input, target directory. Creates a new root at the selected destination. Write access: output. Structured command ID `bundle.extract`, result schema `bundle-extract-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--profile ai-runtime` | Requires a suitable destination and access to its parent directory. Inputs: explicit handoff, standalone runtime hash, external private workspace, complete native reference and project. Creates a new root at the selected destination. Write access: output, runtime_workspace. Result `ai-runtime-extract-v1`. |

**Options for this command**

- Required · [`--output`](#opt-output)
- Optional · [`--expected-sha256`](#opt-expected-sha256), [`--patchharbor-pyz`](#opt-patchharbor-pyz), [`--patchharbor-pyz-sha256`](#opt-patchharbor-pyz-sha256), [`--profile`](#opt-profile), [`--runtime-workspace`](#opt-runtime-workspace)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--profile` (repeatable).

[Back to Bundles, export and import](#family-exchange)

<a id="cmd-export" name="cmd-export"></a>
#### `specroad export`

Choose an interchange format and, where required, an identified mapping and its digest. Review loss information and keep that mapping with the exported data. To make a readable plan file, use `render --plan`.

**Usage** `specroad export <exchange_format> [options]`

**Example**

```sh
specroad export --scope project --output generated/exchange.ndjson --mapping example:export@1.0.0 --mapping-sha256 3dace6b5a437068945ec537d7d9c4035f17a61ff0400b21f39a3321c8d2ed84c --format json ndjson
```

| Positional argument | Meaning |
| --- | --- |
| `exchange_format` (required) | Interchange format of the exported file. Choices: `reqif`, `reqifz`, `csv`, `ndjson`. |

**Inputs and effects.** Requires readable project data. Inputs: project configuration, current project inventory, scope and exact mapping bindings. Creates the declared output outside the normative project data. Structured command ID `export`, result schema `exchange-export-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--boundary-policy`](#opt-boundary-policy), [`--configuration`](#opt-configuration), [`--csv-profile`](#opt-csv-profile), [`--csv-profile-sha256`](#opt-csv-profile-sha256), [`--document`](#opt-document), [`--fail-on-loss`](#opt-fail-on-loss), [`--include-attachments`](#opt-include-attachments), [`--mapping`](#opt-mapping), [`--mapping-sha256`](#opt-mapping-sha256), [`--max-archive-bytes`](#opt-max-archive-bytes), [`--output`](#opt-output), [`--output-root`](#opt-output-root), [`--profile`](#opt-profile), [`--query`](#opt-query), [`--release`](#opt-release), [`--scope`](#opt-scope), [`--xml-limits`](#opt-xml-limits)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

**Values in this command** · `--boundary-policy` (closed / partial) · `--profile` (repeatable) · `--scope` (exchange selects the transport population, project / document / query / release).

[Back to Bundles, export and import](#family-exchange)

<a id="cmd-import-plan" name="cmd-import-plan"></a>
#### `specroad import plan`

Provide the source file, its format and accompanying metadata. Review mapping, candidates and losses without publishing records. Keep the plan and the exact source bytes for the apply step.

**Usage** `specroad import plan --metadata <metadata> <import_format> <input> [options]`

**Example**

```sh
specroad import plan --metadata import-request.json --format json csv source.csv
```

| Positional argument | Meaning |
| --- | --- |
| `import_format` (required) | Format of the supplied import source. Choices: `csv`, `ndjson`, `reqif`, `reqifz`. |
| `input` (required) | Path of the existing interchange source. |

**Inputs and effects.** Requires readable project data. Inputs: actual source bytes, complete native target, current inputs. Creates the declared output outside the normative project data. Structured command ID `import.plan`, result schema `raw-import-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--metadata`](#opt-metadata)
- Optional · [`--fail-on-change`](#opt-fail-on-change), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Bundles, export and import](#family-exchange)

<a id="cmd-import-apply" name="cmd-import-apply"></a>
#### `specroad import apply`

Supply the reviewed plan, its full digest, original source and metadata. A change to any bound input calls for a new plan. Check the publication result and inspect affected native records after success.

**Usage** `specroad import apply --actor-id <actor-id> --actor-type <actor-type> --expected-plan-sha256 <expected-plan-sha256> --metadata <metadata> --plan <plan> <import_format> <input> [options]`

**Example**

```sh
specroad import apply --metadata import-request.json --format json --plan import-plan.json --expected-plan-sha256 0000000000000000000000000000000000000000000000000000000000000000 --actor-type human --actor-id author --dry-run csv source.csv
```

| Positional argument | Meaning |
| --- | --- |
| `import_format` (required) | Format of the supplied import source. Choices: `csv`, `ndjson`, `reqif`, `reqifz`. |
| `input` (required) | Path of the existing interchange source. |

**Inputs and effects.** Requires the current project, its native writer checks and the applicable authority. Inputs: actual source bytes, complete native target, current inputs. Publishes normative project changes through the native writer. Structured command ID `import.apply`, result schema `raw-import-execution-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--expected-plan-sha256`](#opt-expected-plan-sha256), [`--metadata`](#opt-metadata), [`--plan`](#opt-plan)
- Optional · [`--as-proposal`](#opt-as-proposal), [`--dry-run`](#opt-dry-run), [`--fail-on-change`](#opt-fail-on-change), [`--proposal-input`](#opt-proposal-input), [`--request-id`](#opt-request-id), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet)

[Back to Bundles, export and import](#family-exchange)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-integration" name="family-integration"></a>
### 5.9 Merge and migration

Reconcile independent revisions or explicitly change the project data format.

- [**merge**](#group-merge) — Plan, resolve and apply a native three-way project merge.
  - [`plan`](#cmd-merge-plan) · [`conflicts`](#cmd-merge-conflicts) · [`resolve`](#cmd-merge-resolve) · [`apply`](#cmd-merge-apply)
- [**migrate**](#group-migrate) — Plan, execute and independently verify a supported data-format migration.
  - [`plan`](#cmd-migrate-plan) · [`apply`](#cmd-migrate-apply) · [`verify`](#cmd-migrate-verify)

<a id="group-merge" name="group-merge"></a>
#### Command group `merge`

Plan, resolve and apply a native three-way project merge. Use `specroad merge --help` to browse this level.

**Topics** · [`merge apply`](#cmd-merge-apply) · [`merge conflicts`](#cmd-merge-conflicts) · [`merge plan`](#cmd-merge-plan) · [`merge resolve`](#cmd-merge-resolve)

<a id="group-migrate" name="group-migrate"></a>
#### Command group `migrate`

Plan, execute and independently verify a supported data-format migration. Use `specroad migrate --help` to browse this level.

**Topics** · [`migrate apply`](#cmd-migrate-apply) · [`migrate plan`](#cmd-migrate-plan) · [`migrate verify`](#cmd-migrate-verify)

<a id="cmd-merge-plan" name="cmd-merge-plan"></a>
#### `specroad merge plan`

Prepare the common ancestor, local side, incoming side and history before the three-way comparison. Preserve the resulting plan and source bindings while reviewing conflicts.

**Usage** `specroad merge plan [options]`

**Example**

```sh
specroad merge plan --base /base --ours /ours --theirs /theirs --history /inputs/history.json --plan-id MP-00000000000000000000000000
```

**Inputs and effects.** Requires readable explicit inputs. Inputs: sealed source bindings. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `merge.plan`, result schema `merge-plan-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--base`](#opt-base), [`--base-kind`](#opt-base-kind), [`--base-ref`](#opt-base-ref), [`--change-plan-id`](#opt-change-plan-id), [`--expected-plan-sha256`](#opt-expected-plan-sha256), [`--fail-on-change`](#opt-fail-on-change), [`--for-apply`](#opt-for-apply), [`--history`](#opt-history), [`--ours`](#opt-ours), [`--ours-kind`](#opt-ours-kind), [`--ours-ref`](#opt-ours-ref), [`--plan-id`](#opt-plan-id), [`--planned-at`](#opt-planned-at), [`--request-id`](#opt-request-id), [`--resolutions`](#opt-resolutions), [`--theirs`](#opt-theirs), [`--theirs-kind`](#opt-theirs-kind), [`--theirs-ref`](#opt-theirs-ref)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

**Values in this command** · `--base-kind` (local / git / baseline / bundle) · `--ours-kind` (local / git / baseline / bundle) · `--theirs-kind` (local / git / baseline / bundle).

[Back to Merge and migration](#family-integration)

<a id="cmd-merge-conflicts" name="cmd-merge-conflicts"></a>
#### `specroad merge conflicts`

Use the original merge plan to enumerate distinct conflicts and their IDs. Review the affected native values and dependencies before selecting resolutions. An empty conflict list still leaves publication checks to perform.

**Usage** `specroad merge conflicts <merge_plan> [options]`

**Example**

```sh
specroad merge conflicts --format json /plans/merge.json
```

| Positional argument | Meaning |
| --- | --- |
| `merge_plan` (required) | Path to the native three-way merge plan. |

**Inputs and effects.** Requires readable explicit inputs. Reads the selected inputs. Structured command ID `merge.conflicts`, result schema `merge-conflicts-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Merge and migration](#family-integration)

<a id="cmd-merge-resolve" name="cmd-merge-resolve"></a>
#### `specroad merge resolve`

Bind the plan digest, conflict ID, resolution input and actual decision time. Select a permitted side or supply the explicit replacement as appropriate. Record the resolution and use the updated output for further decisions.

**Usage** `specroad merge resolve --actor-id <actor-id> --actor-type <actor-type> --conflict <conflict> --expected-plan-sha256 <expected-plan-sha256> --inputs <inputs> --resolved-at <resolved-at> <merge_plan> [options]`

**Example**

```sh
specroad merge resolve --format json --conflict MC-0000000000000000000000000000000000000000000000000000000000000000 --take ours --inputs /plans/inputs.json --expected-plan-sha256 0000000000000000000000000000000000000000000000000000000000000000 --actor-type human --actor-id example-operator --resolved-at 2026-01-01T00:00:00Z /plans/merge.json
```

| Positional argument | Meaning |
| --- | --- |
| `merge_plan` (required) | Path to the native three-way merge plan. |

**Inputs and effects.** Requires readable explicit inputs. Creates the declared output outside the normative project data. Structured command ID `merge.resolve`, result schema `merge-resolve-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--conflict`](#opt-conflict), [`--expected-plan-sha256`](#opt-expected-plan-sha256), [`--inputs`](#opt-inputs), [`--resolved-at`](#opt-resolved-at)
- Optional · [`--take`](#opt-take), [`--value`](#opt-value)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

**Values in this command** · `--take` (ours / theirs / base).

**Mutually exclusive** · `--take` / `--value`.

[Back to Merge and migration](#family-integration)

<a id="cmd-merge-apply" name="cmd-merge-apply"></a>
#### `specroad merge apply`

Publish only the resolved plan whose source bindings and backup you have checked. Preview the transaction on the intended local target. Retain the result and backup for later verification or recovery.

**Usage** `specroad merge apply --expected-plan-sha256 <expected-plan-sha256> --project <project> <merge_plan> [options]`

**Example**

```sh
specroad merge apply --project /ours --expected-plan-sha256 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa --base /base --ours /ours --theirs /theirs --backup-root /backup --backup source.zip --transaction-id merge --dry-run /plans/merge-publication.json
```

| Positional argument | Meaning |
| --- | --- |
| `merge_plan` (required) | Path to the native three-way merge plan. |

**Inputs and effects.** Requires readable explicit inputs. Inputs: bound plan, verified backup, host authority. Publishes normative project changes through the native writer. Structured command ID `merge.apply`, result schema `merge-apply-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--expected-plan-sha256`](#opt-expected-plan-sha256), [`--project`](#opt-project)
- Optional · [`--code-root`](#opt-code-root), [`--backup`](#opt-backup), [`--backup-root`](#opt-backup-root), [`--base`](#opt-base), [`--base-kind`](#opt-base-kind), [`--base-ref`](#opt-base-ref), [`--dry-run`](#opt-dry-run), [`--ours`](#opt-ours), [`--ours-kind`](#opt-ours-kind), [`--ours-ref`](#opt-ours-ref), [`--theirs`](#opt-theirs), [`--theirs-kind`](#opt-theirs-kind), [`--theirs-ref`](#opt-theirs-ref), [`--transaction-id`](#opt-transaction-id)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

**Values in this command** · `--base-kind` (local / git / baseline / bundle) · `--ours-kind` (local / git / baseline / bundle) · `--theirs-kind` (local / git / baseline / bundle).

[Back to Merge and migration](#family-integration)

<a id="cmd-migrate-plan" name="cmd-migrate-plan"></a>
#### `specroad migrate plan`

Identify the source project, target format and mapping inputs appropriate to that migration. Review losses and backup requirements and retain the emitted plan bytes and hashes. For an existing project with schema `0.2.0`, pass `--to 0.3.0` to `migrate plan`, `migrate apply` and `migrate verify` to enable native plans. The target is a project schema version.

**Usage** `specroad migrate plan [options]`

**Example**

```sh
specroad migrate plan --project /project --to 0.2.0 --inputs-root /inputs --inputs mapping.json --actor-type human --actor-id author --planned-at 2026-11-04T00:00:00Z --plan-id CP-migration --output-root /output --output migration.json
```

**Inputs and effects.** Requires readable explicit inputs. Inputs: original source bindings. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `migrate.plan`, result schema `migration-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--inputs`](#opt-inputs), [`--inputs-root`](#opt-inputs-root), [`--output`](#opt-output), [`--output-root`](#opt-output-root), [`--plan-id`](#opt-plan-id), [`--planned-at`](#opt-planned-at), [`--request-id`](#opt-request-id), [`--to`](#opt-to)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

[Back to Merge and migration](#family-integration)

<a id="cmd-migrate-apply" name="cmd-migrate-apply"></a>
#### `specroad migrate apply`

Use the exact reviewed plan and its input digest with a named source backup and transaction identity. Keep both backup and report outside the project. Verify the migration before using the new data format for further authoring.

**Usage** `specroad migrate apply [options]`

**Example**

```sh
specroad migrate apply --project /project --to 0.2.0 --plan-root /plans --plan migration.json --expected-plan-sha256 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa --expected-inputs-sha256 bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb --backup-root /backup --backup source.zip --transaction-id migration
```

**Inputs and effects.** Requires readable explicit inputs. Inputs: bound plan, verified backup, host authority. Publishes normative project changes through the native writer. Structured command ID `migrate.apply`, result schema `migration-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--actor-id`](#opt-actor-id), [`--actor-type`](#opt-actor-type), [`--backup`](#opt-backup), [`--backup-root`](#opt-backup-root), [`--expected-inputs-sha256`](#opt-expected-inputs-sha256), [`--expected-plan-sha256`](#opt-expected-plan-sha256), [`--expected-report-sha256`](#opt-expected-report-sha256), [`--inputs`](#opt-inputs), [`--inputs-root`](#opt-inputs-root), [`--plan`](#opt-plan), [`--plan-id`](#opt-plan-id), [`--plan-root`](#opt-plan-root), [`--planned-at`](#opt-planned-at), [`--request-id`](#opt-request-id), [`--to`](#opt-to), [`--transaction-id`](#opt-transaction-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

[Back to Merge and migration](#family-integration)

<a id="cmd-migrate-verify" name="cmd-migrate-verify"></a>
#### `specroad migrate verify`

Bring the same plan, inputs, backup and transaction binding plus the expected report and backup digests. Compare the recorded source and target. Missing evidence leaves the migration unverified.

**Usage** `specroad migrate verify [options]`

**Example**

```sh
specroad migrate verify --project /project --to 0.2.0 --plan-root /plans --plan migration.json --expected-plan-sha256 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa --expected-inputs-sha256 bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb --backup-root /backup --backup source.zip --transaction-id migration --expected-report-sha256 cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc --expected-backup-sha256 dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd
```

**Inputs and effects.** Requires readable explicit inputs. Inputs: original source bindings. Reads the selected inputs. External effects: external_work_directory. Structured command ID `migrate.verify`, result schema `migration-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--backup`](#opt-backup), [`--backup-root`](#opt-backup-root), [`--expected-backup-sha256`](#opt-expected-backup-sha256), [`--expected-inputs-sha256`](#opt-expected-inputs-sha256), [`--expected-plan-sha256`](#opt-expected-plan-sha256), [`--expected-report-sha256`](#opt-expected-report-sha256), [`--plan`](#opt-plan), [`--plan-root`](#opt-plan-root), [`--to`](#opt-to), [`--transaction-id`](#opt-transaction-id)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

[Back to Merge and migration](#family-integration)

[Command reference](#command-reference) · [Contents](#contents)

<a id="family-runtime" name="family-runtime"></a>
### 5.10 Analyzers and resumable Work

Run and inspect optional analysis, or continue an explicitly checkpointed operation.

- [**analyzer**](#group-analyzer) — Request analyses and inspect evidence from the selected analyzer.
  - [`list`](#cmd-analyzer-list) · [`describe`](#cmd-analyzer-describe) · [`request`](#cmd-analyzer-request) · [`run`](#cmd-analyzer-run) · [`import`](#cmd-analyzer-import) · [`show`](#cmd-analyzer-show) · [`evaluate`](#cmd-analyzer-evaluate)
- [**work**](#group-work) — Inspect, continue or transfer a durable Work checkpoint.
  - [`status`](#cmd-work-status) · [`resume`](#cmd-work-resume) · [`prompt`](#cmd-work-prompt) · [`export`](#cmd-work-export) · [`restore`](#cmd-work-restore) · [`cancel`](#cmd-work-cancel)

<a id="group-analyzer" name="group-analyzer"></a>
#### Command group `analyzer`

Request analyses and inspect evidence from the selected analyzer. Use `specroad analyzer --help` to browse this level.

**Topics** · [`analyzer describe`](#cmd-analyzer-describe) · [`analyzer evaluate`](#cmd-analyzer-evaluate) · [`analyzer import`](#cmd-analyzer-import) · [`analyzer list`](#cmd-analyzer-list) · [`analyzer request`](#cmd-analyzer-request) · [`analyzer run`](#cmd-analyzer-run) · [`analyzer show`](#cmd-analyzer-show)

<a id="group-work" name="group-work"></a>
#### Command group `work`

Inspect, continue or transfer a durable Work checkpoint. Use `specroad work --help` to browse this level.

**Topics** · [`work cancel`](#cmd-work-cancel) · [`work export`](#cmd-work-export) · [`work prompt`](#cmd-work-prompt) · [`work restore`](#cmd-work-restore) · [`work resume`](#cmd-work-resume) · [`work status`](#cmd-work-status)

<a id="cmd-analyzer-list" name="cmd-analyzer-list"></a>
#### `specroad analyzer list`

Use this to discover analyzers and their availability in the current installation. Before assigning a job to another machine, inspect the exact analyzer and whether its optional engine is installed there.

**Usage** `specroad analyzer list [options]`

**Example**

```sh
specroad analyzer list
```

**Inputs and effects.** Requires readable explicit inputs. Inputs: explicit inputs. Reads the selected inputs. Structured command ID `analyzer.list`, result schema `analyzer-directory-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--fail-on`](#opt-fail-on), [`--inputs`](#opt-inputs), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-analyzer-describe" name="cmd-analyzer-describe"></a>
#### `specroad analyzer describe`

Pass an analyzer ID from the inventory. Check its compatible inputs and engine prerequisites before preparing a request. Separate an unavailable package from a valid run with an undetermined classification.

**Usage** `specroad analyzer describe <id> [options]`

**Example**

```sh
specroad analyzer describe specroad.py3langid
```

| Positional argument | Meaning |
| --- | --- |
| `id` (required) | Identity of the item to inspect in the selected scope. |

**Inputs and effects.** Requires readable explicit inputs. Inputs: explicit inputs. Reads the selected inputs. Structured command ID `analyzer.describe`, result schema `analyzer-directory-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--fail-on`](#opt-fail-on), [`--inputs`](#opt-inputs), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-analyzer-request" name="cmd-analyzer-request"></a>
#### `specroad analyzer request`

Choose an analyzer and bind the intended input population and context. Retain the request used for the run, especially if a separate host will compute the observations.

**Usage** `specroad analyzer request [options]`

**Example**

```sh
specroad analyzer request --analyzer specroad.py3langid
```

**Inputs and effects.** Requires readable project data. Inputs: original work bindings. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `analyzer.request`, result schema `analyzer-request-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--analysis-id`](#opt-analysis-id), [`--analyzer`](#opt-analyzer), [`--configuration`](#opt-configuration), [`--fail-on`](#opt-fail-on), [`--field`](#opt-field), [`--inputs`](#opt-inputs), [`--output`](#opt-output), [`--output-root`](#opt-output-root), [`--strict`](#opt-strict), [`--subject`](#opt-subject)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

**Values in this command** · `--analyzer` (repeatable) · `--fail-on` (error / warning) · `--field` (repeatable) · `--subject` (repeatable).

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-analyzer-run" name="cmd-analyzer-run"></a>
#### `specroad analyzer run`

Execute the selected analyzer from its bound request or through the direct project form. Keep observations, provenance and diagnostics together. An undetermined language is a legitimate result for inconclusive input.

**Usage** `specroad analyzer run [options]`

**Examples**

```sh
specroad analyzer run --request request.json
specroad analyzer run --request request.json --project project
```

**Inputs and effects.** Requires readable explicit inputs. Inputs: original work bindings. Creates the declared output outside the normative project data. External effects: external_work_directory. Structured command ID `analyzer.run`, result schema `analyzer-package-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--project or a direct --analyzer request` | Requires readable project data. Inputs: original work bindings. Creates the declared output outside the normative project data. External effects: external_work_directory. Result `analyzer-package-v1`. |

**Options for this command**

- Optional · [`--analysis-id`](#opt-analysis-id), [`--analyzer`](#opt-analyzer), [`--configuration`](#opt-configuration), [`--fail-on`](#opt-fail-on), [`--field`](#opt-field), [`--inputs`](#opt-inputs), [`--output`](#opt-output), [`--output-root`](#opt-output-root), [`--request`](#opt-request), [`--strict`](#opt-strict), [`--subject`](#opt-subject)
- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms), [`--work-dir`](#opt-work-dir)

**Values in this command** · `--analyzer` (repeatable) · `--fail-on` (error / warning) · `--field` (repeatable) · `--subject` (repeatable).

**Mutually exclusive** · `--analysis-id` / `--request` · `--analyzer` / `--request` · `--configuration` / `--request` · `--field` / `--request` · `--inputs` / `--request` · `--request` / `--subject`.

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-analyzer-import" name="cmd-analyzer-import"></a>
#### `specroad analyzer import`

Use the external result file and the required original bindings. Inspect authenticity, identity and reported completeness before using the observations as project evidence.

**Usage** `specroad analyzer import <file> [options]`

**Examples**

```sh
specroad analyzer import report.json
specroad analyzer import --project project report.json
```

| Positional argument | Meaning |
| --- | --- |
| `file` (required) | Path of the existing input file named in the example. |

**Inputs and effects.** Requires readable explicit inputs. Inputs: explicit inputs. Creates the declared output outside the normative project data. Structured command ID `analyzer.import`, result schema `analyzer-inspection-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--project` | Requires readable project data. Inputs: explicit inputs. Creates the declared output outside the normative project data. Result `analyzer-inspection-v1`. |

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--fail-on`](#opt-fail-on), [`--inputs`](#opt-inputs), [`--output`](#opt-output), [`--output-root`](#opt-output-root), [`--request`](#opt-request), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-analyzer-show" name="cmd-analyzer-show"></a>
#### `specroad analyzer show`

Open a saved result to see the observations and their provenance. Use this for inspection of what actually ran, including any unavailable or inconclusive inputs.

**Usage** `specroad analyzer show <file> [options]`

**Examples**

```sh
specroad analyzer show report.json
specroad analyzer show --project project report.json
```

| Positional argument | Meaning |
| --- | --- |
| `file` (required) | Path of the existing input file named in the example. |

**Inputs and effects.** Requires readable explicit inputs. Inputs: explicit inputs. Reads the selected inputs. Structured command ID `analyzer.show`, result schema `analyzer-inspection-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--project` | Requires readable project data. Inputs: explicit inputs. Reads the selected inputs. Result `analyzer-inspection-v1`. |

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--fail-on`](#opt-fail-on), [`--inputs`](#opt-inputs), [`--request`](#opt-request), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-analyzer-evaluate" name="cmd-analyzer-evaluate"></a>
#### `specroad analyzer evaluate`

Supply the actual result files and any explicit evaluation inputs. Retain the scope, denominators and policy behind the evaluation so results from different corpora or builds are not accidentally compared.

**Usage** `specroad analyzer evaluate <files>... [options]`

**Examples**

```sh
specroad analyzer evaluate report.json
specroad analyzer evaluate --project project report.json
```

| Positional argument | Meaning |
| --- | --- |
| `files` (required, repeatable) | One or more analyzer result files to evaluate together. |

**Inputs and effects.** Requires readable explicit inputs. Inputs: explicit inputs. Reads the selected inputs. Structured command ID `analyzer.evaluate`, result schema `analyzer-inspection-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

| Invocation variant | Prerequisites and effect |
| --- | --- |
| `--project` | Requires readable project data. Inputs: explicit inputs. Reads the selected inputs. Result `analyzer-inspection-v1`. |

**Options for this command**

- Optional · [`--configuration`](#opt-configuration), [`--fail-on`](#opt-fail-on), [`--inputs`](#opt-inputs), [`--request`](#opt-request), [`--strict`](#opt-strict)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--quiet`](#opt-quiet)

**Values in this command** · `--fail-on` (error / warning).

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-work-status" name="cmd-work-status"></a>
#### `specroad work status`

Inspect a specific external checkpoint directory. Record its state, progress, pending boundary and permitted next action before deciding whether to resume, export or cancel.

**Usage** `specroad work status <work_dir> [options]`

**Example**

```sh
specroad work status /external/work
```

| Positional argument | Meaning |
| --- | --- |
| `work_dir` (required) | External directory of the existing Work checkpoint. |

**Inputs and effects.** Requires readable explicit inputs. Operates on an explicit external Work directory or package. Structured command ID `work.status`, result schema `work-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-work-resume" name="cmd-work-resume"></a>
#### `specroad work resume`

Supply the original sealed checkpoint and any required live project binding. A successful step can still return exit 8 while work remains. Keep advancing only when the result requests continuation.

**Usage** `specroad work resume <work_dir> [options]`

**Example**

```sh
specroad work resume /external/work
```

| Positional argument | Meaning |
| --- | --- |
| `work_dir` (required) | External directory of the existing Work checkpoint. |

**Inputs and effects.** Requires readable explicit inputs. Inputs: original work bindings. Operates on an explicit external Work directory or package. External effects: external_work_directory. Structured command ID `work.resume`, result schema `work-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Output, project and runtime · [`--cpu-budget-ms`](#opt-cpu-budget-ms), [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--memory-budget-mib`](#opt-memory-budget-mib), [`--metrics`](#opt-metrics), [`--no-color`](#opt-no-color), [`--project`](#opt-project), [`--code-root`](#opt-code-root), [`--quiet`](#opt-quiet), [`--resource-profile`](#opt-resource-profile), [`--scratch-budget-mib`](#opt-scratch-budget-mib), [`--step-cpu-ms`](#opt-step-cpu-ms), [`--step-wall-ms`](#opt-step-wall-ms), [`--wall-budget-ms`](#opt-wall-budget-ms)

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-work-prompt" name="cmd-work-prompt"></a>
#### `specroad work prompt`

Generate a bounded handoff description from a checkpoint. Treat its contents as data for the next operator and verify the actual checkpoint and permitted actions independently of the prompt text.

**Usage** `specroad work prompt <work_dir> [options]`

**Example**

```sh
specroad work prompt /external/work
```

| Positional argument | Meaning |
| --- | --- |
| `work_dir` (required) | External directory of the existing Work checkpoint. |

**Inputs and effects.** Requires readable explicit inputs. Operates on an explicit external Work directory or package. Structured command ID `work.prompt`, result schema `work-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Optional · [`--max-prompt-chars`](#opt-max-prompt-chars)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-work-export" name="cmd-work-export"></a>
#### `specroad work export`

Choose an external destination and preserve the package digest. Transfer the package together with the build and project identities needed to resume it at the destination.

**Usage** `specroad work export --output <output> <work_dir> [options]`

**Example**

```sh
specroad work export --output /external/output /external/work
```

| Positional argument | Meaning |
| --- | --- |
| `work_dir` (required) | External directory of the existing Work checkpoint. |

**Inputs and effects.** Requires readable explicit inputs. Operates on an explicit external Work directory or package. Structured command ID `work.export`, result schema `work-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--output`](#opt-output)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-work-restore" name="cmd-work-restore"></a>
#### `specroad work restore`

Open a verified Work package into a fresh destination. Inspect the restored state before resuming and make the required project or checked inputs available there.

**Usage** `specroad work restore --output <output> <file> [options]`

**Example**

```sh
specroad work restore --output /external/output /external/work
```

| Positional argument | Meaning |
| --- | --- |
| `file` (required) | Path of the existing input file named in the example. |

**Inputs and effects.** Requires readable explicit inputs. Operates on an explicit external Work directory or package. Structured command ID `work.restore`, result schema `work-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--output`](#opt-output)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Analyzers and resumable Work](#family-runtime)

<a id="cmd-work-cancel" name="cmd-work-cancel"></a>
#### `specroad work cancel`

Provide a reason for ending this checkpoint operation. Inspect current status first and keep required evidence before cancellation. This acts on the selected Work operation, not on unrelated project records.

**Usage** `specroad work cancel --reason <reason> <work_dir> [options]`

**Example**

```sh
specroad work cancel --reason 'Explicitly cancel pending preparation' /external/work
```

| Positional argument | Meaning |
| --- | --- |
| `work_dir` (required) | External directory of the existing Work checkpoint. |

**Inputs and effects.** Requires readable explicit inputs. Operates on an explicit external Work directory or package. Structured command ID `work.cancel`, result schema `work-command-v1`.

**Output formats** · `pretty`, `json`. Default `pretty`.

**Options for this command**

- Required · [`--reason`](#opt-reason)
- Output, project and runtime · [`--force`](#opt-force), [`--force-owner`](#opt-force-owner), [`--force-reason`](#opt-force-reason), [`--format`](#opt-format), [`--no-color`](#opt-no-color), [`--quiet`](#opt-quiet)

[Back to Analyzers and resumable Work](#family-runtime)

[Command reference](#command-reference) · [Contents](#contents)

<a id="option-reference" name="option-reference"></a>
## 6. Option and input-field reference

Options are scoped to a command. Follow the links in chapter 5 to see which are accepted together. The same spelling can select a record in one command and define an artifact field in another. Required flags, positional arguments, value restrictions and exclusions are listed with the command.

<a id="option-groups" name="option-groups"></a>
### Options by task

- [Display, discovery and policy](#options-display-discovery-and-policy)
- [Finding, projecting and comparing records](#options-finding-projecting-and-comparing-records)
- [Authoring, ownership and revisions](#options-authoring-ownership-and-revisions)
- [Files, formats and exchange](#options-files-formats-and-exchange)
- [Three-way merge, migration and transaction bindings](#options-three-way-merge-migration-and-transaction-bindings)
- [Analyzers, resource budgets and Work](#options-analyzers-resource-budgets-and-work)
- [Artifact draft fields, indexed by switch](#artifact-fields)
- [Required fields for each artifact kind](#artifact-kinds)

<a id="options-display-discovery-and-policy" name="options-display-discovery-and-policy"></a>
#### Display, discovery and policy

| Switch | What to supply and how it affects the operation |
| --- | --- |
| <a id="opt-format" name="opt-format"></a>`--format` (value) | Select the result on stdout. Pretty is the default. Use JSON for the complete envelope and SARIF only on the commands that advertise it. An exported file has its own format independent of this switch. |
| <a id="opt-no-branding" name="opt-no-branding"></a>`--no-branding` (switch) | Omit the optional SpecRoad mark and credit for one [render](#cmd-render) call. In a structured request, set `options["--no-branding"]` to `true` or leave the key out for the default. |
| <a id="opt-no-color" name="opt-no-color"></a>`--no-color` (switch) | Keep the same pretty layout without ANSI color sequences. Useful for a text log or accessible terminal. JSON output already has no terminal styling. |
| <a id="opt-quiet" name="opt-quiet"></a>`--quiet` (switch) | Reduce incidental progress and decoration during unattended runs. Continue to check the process exit code and the structured result. |
| <a id="opt-progress" name="opt-progress"></a>`--progress MODE` (value) | [Validate](#validation-progress) only. `auto` follows terminal stderr, `always` includes redirected stderr, `off` disables live display. `--quiet` takes precedence. |
| <a id="opt-status-file" name="opt-status-file"></a>`--status-file FILE` (value) | [Validate](#validation-progress) only. Publish atomic JSON snapshots at a fresh path in an existing private directory outside the input and cache trees. Omit for no file. |
| <a id="opt-cache" name="opt-cache"></a>`--cache MODE` (value) | [Validate](#validation-cache) only. `off` (default) skips persistent access. `read` uses only existing verified data and computes everything afresh if no directory is selected. `read-write` explicitly requests external output and requires `--cache-dir`. |
| <a id="opt-cache-dir" name="opt-cache-dir"></a>`--cache-dir DIR` (value) | Specify the private external directory relative to the working directory or by absolute path. Requires an explicit `--cache` mode. Ignored with `off`. Use the same path and user state on subsequent reads. |
| <a id="opt-code-root" name="opt-code-root"></a>`--code-root DIR` (value) | Select one existing local checkout for this invocation. Supply the directory once, relative to the caller or absolute. Code paths are relative to that directory. There is no fallback to another checkout. A conflicting host provider is rejected. See [separate code checkout](#code-root). |
| <a id="opt-project" name="opt-project"></a>`--project` (value) | Point project discovery at a specific root. Set it in scripts that start outside that root. Some otherwise offline commands use a different contract when this option requests live project binding. |
| <a id="opt-external-runs" name="opt-external-runs"></a>`--external-runs FILE` (value) | [Release readiness](#external-release-runs) only. Request an independently authorized external-runs-v1 file. It must remain readable and unchanged through the check. Omit for stored evidence only. |
| <a id="opt-preview-profile" name="opt-preview-profile"></a>`--preview-profile NAME` (value) | [Release readiness](#release-review-profiles) only. Compare one of `solo`, `ai-assisted` or `regulated` against the stored decision. Omit for the active report alone. No write, no new authority and no change to the active exit code. |
| <a id="opt-profile" name="opt-profile"></a>`--profile` (value) | On initialization, choose the registered project profile for the seeded resources. On transport commands, the ai-runtime profile selects a different archive protocol with additional inputs. |
| <a id="opt-for-command" name="opt-for-command"></a>`--for-command` (value) | Ask environment check about the prerequisites of one named command. Use its registered identity and review the individual results before acting. |
| <a id="opt-for-apply" name="opt-for-apply"></a>`--for-apply` (switch) | Include publication prerequisites in the environment check. This helps diagnose a blocked installation before asking an authorized host to write. |
| <a id="opt-strict" name="opt-strict"></a>`--strict` (switch) | Use the stricter diagnostic policy for this check. Read the resulting diagnostics and exit code. Use only combinations permitted on the selected command. |
| <a id="opt-fail-on" name="opt-fail-on"></a>`--fail-on` (value) | Choose which severity should fail a completed check. A warning threshold can fail a run that returns valid data and findings. Keep those findings when collecting the result. |
| <a id="opt-fail-on-change" name="opt-fail-on-change"></a>`--fail-on-change` (switch) | Use in an automated supported check or preview when detected changes should signal policy failure. It does not publish the proposed edits. |
| <a id="opt-jobs" name="opt-jobs"></a>`--jobs N` (value) | [Validate](#cmd-validate) and [change batch](#cmd-change-batch). Supply a positive decimal integer, for example `--jobs 4` or `"--jobs": "4"` in structured options. The default `1` runs in the calling process. Each phase uses at most N workers, limited by available CPUs and its workload. For large batch writes this also limits threads preparing separate files in the private copy. See the [workload thresholds](#cmd-validate) for artifacts, plans, SRX rules, formal requirement checks, relation reviews and evidence. Fewer than two workers means serial execution. Zero, negative and nonnumeric values are usage errors (exit 2). |
| <a id="opt-partial" name="opt-partial"></a>`--partial` (switch) | Request deliberately bounded validation. Keep the boundaries and the completeness indicator with any report produced from it. |
| <a id="opt-changed-only" name="opt-changed-only"></a>`--changed-only` (switch) | Resolve and check the explicit change set against the comparison source. A finding outside that scope may remain undiscovered. |
| <a id="opt-check" name="opt-check"></a>`--check` (switch) | On format, inspect canonical representation without rewriting. Combine with the applicable change policy if a pipeline must flag representation drift. |
| <a id="opt-force" name="opt-force"></a>`--force` (switch) | Request explicit Force handling for an operation that supports an override. Review what was overridden and why. Integrity, authority and required human decisions continue to be checked. A live project lock cannot be overridden. |
| <a id="opt-force-reason" name="opt-force-reason"></a>`--force-reason` (value) | Record a meaningful explanation for the requested override. Keep the diagnostic, owner bindings and reason together for later inspection. |
| <a id="opt-force-owner" name="opt-force-owner"></a>`--force-owner` (value) | Bind an affected owner when Force targets existing operational state. Repeat for distinct owners using the recorded path and original digest as `PATH=SHA256` using paths permitted by the command contract. This never evicts another command. |

<a id="options-finding-projecting-and-comparing-records" name="options-finding-projecting-and-comparing-records"></a>
#### Finding, projecting and comparing records

| Switch | What to supply and how it affects the operation |
| --- | --- |
| <a id="opt-filter" name="opt-filter"></a>`--filter` (value) | For query, repeat a path to an SRX JSON predicate for each additional condition. Relative paths start at the working directory. Each predicate must evaluate to Boolean. An artifact draft can instead have an embedded filter field. |
| <a id="opt-sort" name="opt-sort"></a>`--sort` (value) | For query, use a sort key with optional `:asc` or `:desc`, for example `--sort id:asc`. Repeat to add ordering keys. Without an explicit sort the order is artifact type then ID. A stored view can have its own structured sort field. |
| <a id="opt-owner" name="opt-owner"></a>`--owner` (value) | In query, select records by recorded owner. Repeat the flag to select alternatives. In an artifact draft this is a field describing responsibility. |
| <a id="opt-implementation-status" name="opt-implementation-status"></a>`--implementation-status` (value) | In query, select the stored implementation state of the artifact. Use it alongside current evidence if the question is what has actually been verified. |
| <a id="opt-verification-plan-status" name="opt-verification-plan-status"></a>`--verification-plan-status` (value) | In query, select the stored planning state of verification work. This is separate from the outcome of an executed verification. |
| <a id="opt-type" name="opt-type"></a>`--type` (value) | In a query this selects an artifact kind such as requirement. In relation add it specifies the kind of outgoing edge, which must be compatible with the endpoints. |
| <a id="opt-maturity" name="opt-maturity"></a>`--maturity` (value) | Filter on lifecycle maturity. Compare with implementation status when reporting completion because implementation and approval track different properties. |
| <a id="opt-tag" name="opt-tag"></a>`--tag` (value) | Select records with a specified tag. Repeat when the command accepts multiple alternatives of the same filter. |
| <a id="opt-release" name="opt-release"></a>`--release` (value) | Restrict the analysis to the chosen release identity. Keep the release and any configuration selections in scope when citing coverage. |
| <a id="opt-configuration" name="opt-configuration"></a>`--configuration` (value) | Choose a native configuration record for evaluation or a configured scope. Retrieve its current identity and revision before interpreting the result. |
| <a id="opt-subject" name="opt-subject"></a>`--subject` (value) | Select the verification subject to evaluate. Use a project identity and inspect its coverage context before generalizing the result. |
| <a id="opt-verification-result" name="opt-verification-result"></a>`--verification-result` (value) | Filter on the recorded verification outcome. Inspect the evidence and its currency before calling the outcome current. |
| <a id="opt-full-text" name="opt-full-text"></a>`--full-text` (value) | Match text in the selected records. Combine with an artifact kind or owner to reduce unrelated matches. Shell-quote a phrase containing spaces. |
| <a id="opt-has-relation" name="opt-has-relation"></a>`--has-relation` (value) | Keep records with the requested relation criterion. Use the actual relation vocabulary of the project when investigating coverage. |
| <a id="opt-missing-relation" name="opt-missing-relation"></a>`--missing-relation` (value) | Select records lacking a specified relation. Use it to find a gap, then inspect individual records before creating new links. |
| <a id="opt-select" name="opt-select"></a>`--select` (value) | Project a JSON Pointer such as `/title`. Repeat to select additional fields. Projection controls returned columns after selection. |
| <a id="opt-limit" name="opt-limit"></a>`--limit` (value) | Set the maximum number of rows in this page using a nonnegative decimal. The project query default applies when configured, otherwise it is 100. Read the total separately. |
| <a id="opt-offset" name="opt-offset"></a>`--offset` (value) | Skip this many sorted matches, starting at zero. Keep sorting and filters stable between pages. For a changing project, record the source binding as well. |
| <a id="opt-against" name="opt-against"></a>`--against` (value) | Choose the comparison source, for example HEAD for Git. Select a source kind explicitly when the reference is a local project or another supported representation. |
| <a id="opt-against-kind" name="opt-against-kind"></a>`--against-kind` (value) | Disambiguate how to open the comparison reference. Use the accepted choices listed under the command and provide a source appropriate to that kind. |
| <a id="opt-base-scope" name="opt-base-scope"></a>`--base-scope` (value) | Limit the population against which the comparison is interpreted. Select it deliberately for a scoped report and retain its boundary. |
| <a id="opt-field" name="opt-field"></a>`--field` (value) | Identify the specific field to analyze or inspect, using the form expected by the selected analyzer or operation. Different fields of the same record may have distinct findings. |
| <a id="opt-query" name="opt-query"></a>`--query` (value) | Supply the query selection for an exchange or document scope. Preserve the selection alongside the delivered output so the recipient knows its coverage. |
| <a id="opt-direction" name="opt-direction"></a>`--direction` (value) | Trace uses in, out or both relative to the starting record. Diagram uses incoming, outgoing or both. An AI runtime handoff instead uses outbound or return. |
| <a id="opt-depth" name="opt-depth"></a>`--depth` (value) | Set the trace radius in edges. Zero inspects the starting level. The traversal radius is independent of CPU, time and memory limits. |
| <a id="opt-max-depth" name="opt-max-depth"></a>`--max-depth` (value) | Bound diagram traversal by level. Choose a small radius when exploring a dense graph, then expand it if the boundary cuts off a relevant dependency. |
| <a id="opt-max-nodes" name="opt-max-nodes"></a>`--max-nodes` (value) | Cap the number of nodes in the diagram. Inspect the output boundary before deciding an omitted node has no relationship to the start. |
| <a id="opt-max-edges" name="opt-max-edges"></a>`--max-edges` (value) | Cap the number of diagram edges independently of the node limit, particularly when many records link to the same small set of nodes. |

<a id="options-authoring-ownership-and-revisions" name="options-authoring-ownership-and-revisions"></a>
#### Authoring, ownership and revisions

| Switch | What to supply and how it affects the operation |
| --- | --- |
| <a id="opt-parent" name="opt-parent"></a>`--parent` (value) | For a plan edit, supply the existing plan or entry that will own the affected entry. For a move, pair the parent with its destination plan and sibling position. |
| <a id="opt-title" name="opt-title"></a>`--title` (value) | Give a proposal a short name that a reviewer can recognize when listing drafts. For typed draft records the title field belongs to that record. |
| <a id="opt-rationale" name="opt-rationale"></a>`--rationale` (value) | Explain the reason for the proposed change or for the relationship between the two specified endpoints. In an artifact input, consult the kind-specific field. |
| <a id="opt-decision" name="opt-decision"></a>`--decision` (value) | For a review, supply the outcome reached by the actual reviewer. Inspect the effect on the current revision. In a decision artifact this is the content of a distinct stored field. |
| <a id="opt-actor-type" name="opt-actor-type"></a>`--actor-type` (value) | Declare human, ai, ci or tool as appropriate to the actual caller. An audit label carries no host authority. An AI reviewer uses `ai` even when reviewing its own proposal. |
| <a id="opt-actor-id" name="opt-actor-id"></a>`--actor-id` (value) | Supply the stable identity responsible for this operation. Use the same real actor throughout a related series of changes and preserve its provenance. |
| <a id="opt-input" name="opt-input"></a>`--input` (value) | Read the command’s authoring intent, field draft or selection input. For `proposal change add-batch`, supply a nonempty array of operation documents. Use stdin only for the forms whose input contract advertises stdin. |
| <a id="opt-dry-run" name="opt-dry-run"></a>`--dry-run` (switch) | Compute and validate the proposed change against actual inputs. Inspect identities, revisions and effects in the preview. Only a separate authorized publication yields a committed receipt. |
| <a id="opt-request-id" name="opt-request-id"></a>`--request-id` (value) | Assign a stable idempotency key before the first publication where supported. Reuse it only for a replay of the exact request. Changed inputs require a new decision. |
| <a id="opt-expected-revision" name="opt-expected-revision"></a>`--expected-revision` (value) | Require this previously observed revision on the target or proposal. On mismatch, read the current record and review the edit instead of replacing the revision blindly. |
| <a id="opt-expected-sha256" name="opt-expected-sha256"></a>`--expected-sha256` (value) | Bind the exact object named by the operation, such as a relation being removed or an archive being verified. Use the complete digest of the original input. |
| <a id="opt-set" name="opt-set"></a>`--set` (value) | Give a JSON Pointer, an equals sign and one JSON value, for example `--set '/title="Offline use"'`. Quote the entire argument in the shell. Use distinct pointers for independent edits. |
| <a id="opt-unset" name="opt-unset"></a>`--unset` (value) | Remove the field named by this JSON Pointer. Required fields still have to satisfy the record schema. Review a preview to catch unintended removals. |
| <a id="opt-as-proposal" name="opt-as-proposal"></a>`--as-proposal` (switch) | Prepare changes for an explicit proposal and project-configured review workflow. Inspect the resulting draft and revision before submitting it for review. |
| <a id="opt-proposal-input" name="opt-proposal-input"></a>`--proposal-input` (value) | Read a JSON file with the proposal fields used when preparing a proposal. Keep that metadata separate from the operation being proposed. |
| <a id="opt-reason" name="opt-reason"></a>`--reason` (value) | Provide a durable explanation for this transition, removal or cancellation. Say what changed and why the requested action is warranted. |
| <a id="opt-to" name="opt-to"></a>`--to` (value) | For lifecycle transitions this is the intended target state. For migration it is the target data-format version. Check the permitted transition from the observed source. |
| <a id="opt-review-set" name="opt-review-set"></a>`--review-set` (repeatable value) | Include this relation ID in the [read-only review set](#review-a-set). Supply each ID once. The digest covers all displayed edges, including any you leave undecided. |
| <a id="opt-relation-id" name="opt-relation-id"></a>`--relation-id` (value) | Identify the particular edge owned by the source record. This distinguishes multiple edges even when titles or endpoints look similar. |
| <a id="opt-target" name="opt-target"></a>`--target` (value) | Give the native ID of the relation’s endpoint. The positional argument names the source of the outgoing edge. |
| <a id="opt-operation" name="opt-operation"></a>`--operation` (value) | Read the native proposal operation from a file. Editing an existing change requires its change ID and current proposal revision in addition to the replacement data. |
| <a id="opt-comment" name="opt-comment"></a>`--comment` (value) | Attach context to the recorded review decision. Describe the inspected version and the basis for the outcome when this is needed to interpret it later. |
| <a id="opt-position" name="opt-position"></a>`--position` (value) | Supply a zero-based sibling or proposal-operation index. Reordering an operation can change whether its inputs exist when it runs. |
| <a id="opt-target-plan" name="opt-target-plan"></a>`--target-plan` (value) | Supply the destination plan ID for an entry move. Provide the parent and sibling position in that destination together. |
| <a id="opt-subtree" name="opt-subtree"></a>`--subtree` (switch) | Choose the removal policy for descendants. Inspect the native options and preview before removing a branch that still contains required work. |
| <a id="opt-link" name="opt-link"></a>`--link ID` (repeatable) | Attach the captured code reference to this requirement, verification or test. Each ID creates one typed relationship. See [code-ref capture](#cmd-code-ref-capture). |
| <a id="opt-accept-file-sha256" name="opt-accept-file-sha256"></a>`--accept-file-sha256 HASH` (value) | Supply the exact file digest you reviewed. For a changed line range, also supply both inclusive line numbers. See [code-ref refresh](#cmd-code-ref-refresh). |
| <a id="opt-source-map" name="opt-source-map"></a>`--source-map` (file or `-`) | Bind batch imports to [source sections](#source-sections) using a versioned JSON map. Omit for ordinary batches. |
| <a id="opt-summary" name="opt-summary"></a>`--summary` (switch) | [Plan progress](#cmd-plan-progress) reports counts and blockers. Code-reference writes and [change batch](#cmd-change-batch) report the publication state, plan digest and allocated IDs, including the batch alias mapping. |

<a id="options-files-formats-and-exchange" name="options-files-formats-and-exchange"></a>
#### Files, formats and exchange

| Switch | What to supply and how it affects the operation |
| --- | --- |
| <a id="opt-output" name="opt-output"></a>`--output` (value) | Name the output appropriate to the command: a file for an export or a new directory for extraction or restore. Respect path rules and use a fresh destination where creation is guarded. |
| <a id="opt-output-root" name="opt-output-root"></a>`--output-root` (value) | Select the external directory within which a relative output name may be created. For bound exports supply an existing absolute root separate from the project. |
| <a id="opt-output-format" name="opt-output-format"></a>`--output-format` (value) | Choose the generated artifact format independently of stdout. Plan export supports Markdown, HTML, JSON, CSV, PDF and DOCX. Document, diagram and view exports each have their own supported subset. |
| <a id="opt-document" name="opt-document"></a>`--document` (value) | Select a particular document by stable ID for rendering or scoping. With render, choose just one of the mutually exclusive document, view or plan selections. |
| <a id="opt-view" name="opt-view"></a>`--view` (value) | Select the named built-in rendering projection where supported. A stored custom view uses its own ID with view render. |
| <a id="opt-scope" name="opt-scope"></a>`--scope` (value) | Choose the population for the archive or export. Project, document, release and query scopes can have different closure requirements. For an artifact field named scope consult its type below. |
| <a id="opt-boundary-policy" name="opt-boundary-policy"></a>`--boundary-policy` (value) | Select closed or partial handling for links that cross the selected scope. Keep reported external references when exporting a partial set. |
| <a id="opt-include-attachments" name="opt-include-attachments"></a>`--include-attachments` (switch) | Include selected attachment bytes in the export or package. Check their declared sizes and digests before treating the transfer as self-contained. |
| <a id="opt-exclude-operational-receipts" name="opt-exclude-operational-receipts"></a>`--exclude-operational-receipts` (switch) | Request an archive scope that omits operational receipts. Check the declared omissions before using it as a recovery or publication reference. |
| <a id="opt-mapping" name="opt-mapping"></a>`--mapping` (value) | Identify the registered interchange mapping accepted by the format. Pair its identity or resource reference with the digest of the exact mapping used. |
| <a id="opt-mapping-sha256" name="opt-mapping-sha256"></a>`--mapping-sha256` (value) | Bind the complete digest of the chosen field mapping. Preserve it together with the mapping, source bytes and resulting loss report. |
| <a id="opt-csv-profile" name="opt-csv-profile"></a>`--csv-profile` (value) | Supply the CSV profile that defines the field and dialect conventions. Use the same profile when a later import must interpret the exported rows. |
| <a id="opt-csv-profile-sha256" name="opt-csv-profile-sha256"></a>`--csv-profile-sha256` (value) | Bind the CSV profile bytes. A file with similar columns may have different delimiter, encoding or field conventions. |
| <a id="opt-xml-limits" name="opt-xml-limits"></a>`--xml-limits` (value) | Provide the declared reader limits for XML input. Choose limits appropriate to the exchange and inspect explicit failure when input exceeds them. |
| <a id="opt-metadata" name="opt-metadata"></a>`--metadata` (value) | Pass the import metadata file that identifies how the input should be interpreted. Retain the same metadata for the subsequent apply step. |
| <a id="opt-fail-on-loss" name="opt-fail-on-loss"></a>`--fail-on-loss` (switch) | Have a completed interchange operation report a failure for the selected loss policy. Read the loss details before editing a mapping or accepting the import. |
| <a id="opt-reference" name="opt-reference"></a>`--reference` (value) | Use the original outbound reference archive when constructing or checking a return. Preserve its bytes and expected hash across the round trip. |
| <a id="opt-proposal" name="opt-proposal"></a>`--proposal` (value) | Identify the explicit proposal file to include in a return package. Review it against the reference and the sandbox project. |
| <a id="opt-patchharbor-pyz" name="opt-patchharbor-pyz"></a>`--patchharbor-pyz` (value) | Supply the absolute path to the independently trusted `patchharbor-2.0.6.pyz` from the same distribution. Use it for creation, verification and extraction. |
| <a id="opt-patchharbor-pyz-sha256" name="opt-patchharbor-pyz-sha256"></a>`--patchharbor-pyz-sha256` (value) | Bind that trusted PatchHarbor executable to its full release digest before handing a package to another environment. |
| <a id="opt-specroad-pyz" name="opt-specroad-pyz"></a>`--specroad-pyz` (value) | Supply the absolute path of the trusted SpecRoad zipapp for the delivered runtime. A project directory or an arbitrary Python command cannot substitute for that file. |
| <a id="opt-specroad-pyz-sha256" name="opt-specroad-pyz-sha256"></a>`--specroad-pyz-sha256` (value) | Bind the exact SpecRoad zipapp independently of the project archive digest. Verify both artifacts when reproducing a handoff. |
| <a id="opt-runtime-profile" name="opt-runtime-profile"></a>`--runtime-profile` (value) | Select the expected runtime environment for transport. The default is python-present. Other advertised profiles have their own platform and trust requirements. |
| <a id="opt-runtime-workspace" name="opt-runtime-workspace"></a>`--runtime-workspace` (value) | Provide a fresh external workspace for checking or opening the delivered runtime. Keep it separate from the normative project and from the reference archive. |
| <a id="opt-keep-workspace" name="opt-keep-workspace"></a>`--keep-workspace` (switch) | Retain that external runtime workspace after the requested operation so its outputs can be inspected. Account for the retained files when cleaning up. |
| <a id="opt-max-archive-bytes" name="opt-max-archive-bytes"></a>`--max-archive-bytes` (value) | Set the upper bound on the accepted archive size in bytes. Use the declared byte count to distinguish an actual large archive from an inappropriate limit. |

<a id="options-three-way-merge-migration-and-transaction-bindings" name="options-three-way-merge-migration-and-transaction-bindings"></a>
#### Three-way merge, migration and transaction bindings

| Switch | What to supply and how it affects the operation |
| --- | --- |
| <a id="opt-base" name="opt-base"></a>`--base` (value) | Point to the common ancestor. Record its representation and revision if Git-backed. The ancestor lets the merge distinguish a prior value from a change on either side. |
| <a id="opt-ours" name="opt-ours"></a>`--ours` (value) | Select the local side being reconciled. Preserve its identity through planning and publication and use the explicit project destination the apply command requires. |
| <a id="opt-theirs" name="opt-theirs"></a>`--theirs` (value) | Select the incoming side. Use the same original source when checking or publishing the reviewed merge. |
| <a id="opt-base-kind" name="opt-base-kind"></a>`--base-kind` (value) | Tell the merger how to open the common ancestor source, in conjunction with base and a Git revision if applicable. |
| <a id="opt-ours-kind" name="opt-ours-kind"></a>`--ours-kind` (value) | Tell the merger how to interpret the local side, so a filesystem directory and a Git reference are resolved as intended. |
| <a id="opt-theirs-kind" name="opt-theirs-kind"></a>`--theirs-kind` (value) | Tell the merger how to interpret the incoming side. The three sides need not be addressed using the same source representation. |
| <a id="opt-base-ref" name="opt-base-ref"></a>`--base-ref` (value) | Choose the exact Git revision for the ancestor when using a Git-backed source. Retain its resolved commit in the review material. |
| <a id="opt-ours-ref" name="opt-ours-ref"></a>`--ours-ref` (value) | Name the Git revision of the local side when applicable. Distinguish it from the checkout’s current working files. |
| <a id="opt-theirs-ref" name="opt-theirs-ref"></a>`--theirs-ref` (value) | Name the Git revision of the incoming side when applicable. Prefer an unambiguous resolved revision when reproducing a decision. |
| <a id="opt-history" name="opt-history"></a>`--history` (value) | Supply the required history binding for comparison and identity handling. Use the history matching the source population supplied for planning. |
| <a id="opt-plan" name="opt-plan"></a>`--plan` (value) | In merge, migration and import workflows, identify the previously reviewed native plan file. With `render` or `plan context --step`, select the owning implementation plan by its stable ID. |
| <a id="opt-plan-id" name="opt-plan-id"></a>`--plan-id` (value) | Assign an identity to the planning operation. Retain this with its byte digest and exact inputs so a subsequent apply can identify the intended plan. |
| <a id="opt-change-plan-id" name="opt-change-plan-id"></a>`--change-plan-id` (value) | Identify the native change plan associated with this operation. It is separate from the transaction ID that identifies an execution or its receipts. |
| <a id="opt-planned-at" name="opt-planned-at"></a>`--planned-at` (value) | Supply the explicit planning timestamp using the required UTC representation. Retain it when reproducing the exact plan. |
| <a id="opt-resolved-at" name="opt-resolved-at"></a>`--resolved-at` (value) | Record the actual decision time in the expected UTC form. Pair it with the actor, conflict ID and current plan digest. |
| <a id="opt-plan-root" name="opt-plan-root"></a>`--plan-root` (value) | Select the directory in which the named bound plan file is resolved. Preserve the original file and verify its recorded digest before applying it. |
| <a id="opt-inputs" name="opt-inputs"></a>`--inputs` (value) | Provide the explicit planning or resolution-data file. If an input root is required, use a name relative to that checked root. |
| <a id="opt-inputs-root" name="opt-inputs-root"></a>`--inputs-root` (value) | Select the directory against which the requested planning-input path is resolved. Use the matching directory and original input bytes during verification. |
| <a id="opt-resolutions" name="opt-resolutions"></a>`--resolutions` (value) | Supply the explicit decisions needed to reconcile recorded differences. Keep their source and actor information with the plan being reviewed. |
| <a id="opt-take" name="opt-take"></a>`--take` (value) | Select the registered base, ours or theirs value for this conflict. Check the specific conflicting field and bind the current plan digest. |
| <a id="opt-value" name="opt-value"></a>`--value` (value) | Supply an explicit replacement for a conflict when the selected resolution form permits one. Its type and structure must suit the conflicting value. |
| <a id="opt-conflict" name="opt-conflict"></a>`--conflict` (value) | Choose the native conflict ID reported by merge conflicts. Bind its original plan so a resolution cannot silently target an unrelated comparison. |
| <a id="opt-backup-root" name="opt-backup-root"></a>`--backup-root` (value) | Set the external directory used to write or verify the source backup. Preserve this directory until the transaction and its verification are complete. |
| <a id="opt-backup" name="opt-backup"></a>`--backup` (value) | Supply the backup archive name under its root. Verify the actual archive digest when checking the original source. |
| <a id="opt-transaction-id" name="opt-transaction-id"></a>`--transaction-id` (value) | Use a stable identity for the publication transaction and its receipts. On interruption inspect that transaction before attempting another publication. |
| <a id="opt-expected-plan-sha256" name="opt-expected-plan-sha256"></a>`--expected-plan-sha256` (value) | Bind the exact reviewed plan bytes. Editing, regenerating or replacing the plan requires another review and a new digest. |
| <a id="opt-expected-inputs-sha256" name="opt-expected-inputs-sha256"></a>`--expected-inputs-sha256` (value) | Bind the original planning or mapping inputs. Obtain the value from the reviewed plan or verified original artifact, not a filename. |
| <a id="opt-expected-model-root-sha256" name="opt-expected-model-root-sha256"></a>`--expected-model-root-sha256` (value) | Require the current model-root identity to match the recorded input. This detects a change to the model between planning and execution. |
| <a id="opt-expected-report-sha256" name="opt-expected-report-sha256"></a>`--expected-report-sha256` (value) | Supply the full hash of the recorded report when verifying a completed operation. Verify the actual report bytes before citing its findings. |
| <a id="opt-expected-backup-sha256" name="opt-expected-backup-sha256"></a>`--expected-backup-sha256` (value) | Supply the full digest of the preserved original backup. Keep it separate from the plan, report and resulting target identities. |

<a id="options-analyzers-resource-budgets-and-work" name="options-analyzers-resource-budgets-and-work"></a>
#### Analyzers, resource budgets and Work

| Switch | What to supply and how it affects the operation |
| --- | --- |
| <a id="opt-analyzer" name="opt-analyzer"></a>`--analyzer` (value) | Choose a registered analyzer identity. Inspect its inputs, package availability and compatible project scope before constructing the request. |
| <a id="opt-analysis-id" name="opt-analysis-id"></a>`--analysis-id` (value) | Name the analysis run with 1–128 characters beginning with a letter or digit. Keep it with the request and result for subsequent evaluation. |
| <a id="opt-request" name="opt-request"></a>`--request` (value) | Supply the original analyzer request file. Use its exact bound inputs on a remote runner or when reopening the saved report. |
| <a id="opt-run-context" name="opt-run-context"></a>`--run-context` (value) | Supply the context binding for this analysis run. It identifies the circumstances in which observations may be interpreted or imported. |
| <a id="opt-model-provenance" name="opt-model-provenance"></a>`--model-provenance` (value) | Supply the model origin or identity required to interpret the findings. Retain the actual provenance of the engine that produced the observations. |
| <a id="opt-explain" name="opt-explain"></a>`--explain` (flag) | On release readiness, list obligations, scope paths and next actions. On relation status, explain review and evidence decisions separately, including changed dependencies. The evaluation options on relation status require this flag. |
| <a id="opt-original-evaluation" name="opt-original-evaluation"></a>`--original-evaluation` (value) | Supply the preserved evaluation descriptor for the original run alongside --evaluation. |
| <a id="opt-original-evaluation-inputs" name="opt-original-evaluation-inputs"></a>`--original-evaluation-inputs` (value) | Supply the original verification-files-v1 inventory with --original-evaluation. Its files must match the measured manifest. |
| <a id="opt-evaluation" name="opt-evaluation"></a>`--evaluation` (value) | Choose the registered evaluation to perform. Read its population, policy and any required supporting inputs before interpreting a score. |
| <a id="opt-evaluation-inputs" name="opt-evaluation-inputs"></a>`--evaluation-inputs` (value) | Supply the supporting inputs required by that evaluation. Preserve them with the result when comparing two evaluations or builds. |
| <a id="opt-resource-profile" name="opt-resource-profile"></a>`--resource-profile` (value) | Choose constrained or standard soft execution targets. Pick according to the host and inspect actual measurements. Both use the declared scope of the operation. |
| <a id="opt-cpu-budget-ms" name="opt-cpu-budget-ms"></a>`--cpu-budget-ms` (value) | Set a positive CPU-time budget in milliseconds. It measures processor time, which can differ substantially from time spent waiting on disk or another resource. |
| <a id="opt-wall-budget-ms" name="opt-wall-budget-ms"></a>`--wall-budget-ms` (value) | Set a positive elapsed-time budget in milliseconds. A command with a resumable algorithm can report a checkpoint when it reaches a step boundary. |
| <a id="opt-memory-budget-mib" name="opt-memory-budget-mib"></a>`--memory-budget-mib` (value) | Set a positive memory budget in MiB. Check the result for resource diagnostics when the smallest native operation cannot fit. |
| <a id="opt-scratch-budget-mib" name="opt-scratch-budget-mib"></a>`--scratch-budget-mib` (value) | Set the positive temporary-storage budget in MiB. Keep space for the external checkpoint and the final output when estimating storage needs. |
| <a id="opt-step" name="opt-step"></a>`--step ENTRY` (value) | Select one plan entry by stable ID or exact display number. Qualify a repeated number with `--plan PLAN_ID`. See [plan context](#cmd-plan-context). |
| <a id="opt-step-cpu-ms" name="opt-step-cpu-ms"></a>`--step-cpu-ms` (value) | Set the soft CPU target for a single execution step in milliseconds. Smaller targets can produce more resumptions for the same requested job. |
| <a id="opt-step-wall-ms" name="opt-step-wall-ms"></a>`--step-wall-ms` (value) | Set the soft elapsed-time target per step in milliseconds. It controls scheduling separately from a graph depth or selection limit. |
| <a id="opt-metrics" name="opt-metrics"></a>`--metrics` (switch) | Request actual runtime measurements from the invocation. Missing, deferred or unmeasured values do not establish that a performance target was met. |
| <a id="opt-work-dir" name="opt-work-dir"></a>`--work-dir` (value) | Set the external checkpoint location for resumable work. Keep it available along with sealed inputs and the build binding until final result delivery. |
| <a id="opt-checked-work" name="opt-checked-work"></a>`--checked-work` (value) | Supply the checked Work state required by this operation. Read its recorded ownership, progress and input binding before using it. |
| <a id="opt-max-prompt-chars" name="opt-max-prompt-chars"></a>`--max-prompt-chars` (value) | Bound the length of the continuation prompt in characters. The default is 6,000. Use work status and the original checkpoint for details beyond the prompt. |

<a id="artifact-fields" name="artifact-fields"></a>
### Artifact draft fields

For [`artifact create`](#cmd-artifact-create), each switch below supplies the corresponding JSON property. Only fields belonging to the selected kind are valid. A text value is one shell argument. For an array, object, number, boolean or nullable value use a single shell-quoted JSON value, for example `--relations '[]'` or `--extensions '{}'`. With `--input` the file already contains typed JSON. Audit fields such as ID, revision and timestamps are generated. The tables describe the initial draft. Conditional schema and domain rules still apply.

| Field switch / JSON property | Content and representation | Applies to |
| --- | --- | --- |
| <a id="field-acceptance-rationale" name="field-acceptance-rationale"></a><a id="opt-acceptance-rationale" name="opt-acceptance-rationale"></a>`--acceptance-rationale` / `acceptance_rationale` | Why this acceptance criterion is appropriate. text. | risk |
| <a id="field-actor" name="field-actor"></a><a id="opt-actor" name="opt-actor"></a>`--actor` / `actor` | Actor responsible for the event. JSON value. | requirement |
| <a id="field-actors" name="field-actors"></a><a id="opt-actors" name="opt-actors"></a>`--actors` / `actors` | Participants in the scenario. JSON array. | scenario |
| <a id="field-alternatives" name="field-alternatives"></a><a id="opt-alternatives" name="opt-alternatives"></a>`--alternatives` / `alternatives` | Other choices considered for this decision. JSON array. | decision |
| <a id="field-anchor" name="field-anchor"></a><a id="opt-anchor" name="opt-anchor"></a>`--anchor` / `anchor` | Location within the referenced source. JSON object. | code_ref |
| <a id="field-applicability" name="field-applicability"></a><a id="opt-applicability" name="opt-applicability"></a>`--applicability` / `applicability` | Conditions under which the artifact applies. JSON object. | assumption, capability, code_ref, component, content_block, decision, document, goal, interface, issue, milestone, need, release, requirement, risk, scenario, section, source, task, term, test, verification, view |
| <a id="field-attachments" name="field-attachments"></a><a id="opt-attachments" name="opt-attachments"></a>`--attachments` / `attachments` | References to the associated attachment data. JSON array. | All 24 kinds |
| <a id="field-audience" name="field-audience"></a><a id="opt-audience" name="opt-audience"></a>`--audience` / `audience` | Intended readers of the document. JSON value. | document |
| <a id="field-block-kind" name="field-block-kind"></a><a id="opt-block-kind" name="opt-block-kind"></a>`--block-kind` / `block_kind` | Kind of content carried by this block. one of `prose`, `artifact_ref`, `query`, `table`, `admonition`, `page_break`, `include_document`. | content_block |
| <a id="field-captured-at" name="field-captured-at"></a><a id="opt-captured-at" name="opt-captured-at"></a>`--captured-at` / `captured_at` | Timestamp of the original observation. text. | source |
| <a id="field-columns" name="field-columns"></a><a id="opt-columns" name="opt-columns"></a>`--columns` / `columns` | Columns in display order for the selected view. JSON array. | view |
| <a id="field-configuration-policy" name="field-configuration-policy"></a><a id="opt-configuration-policy" name="opt-configuration-policy"></a>`--configuration-policy` / `configuration_policy` | Policy for selecting and interpreting configurations. one of `independent`, `bound`. | verification |
| <a id="field-consequences" name="field-consequences"></a><a id="opt-consequences" name="opt-consequences"></a>`--consequences` / `consequences` | Expected effects of adopting the decision. JSON array. | decision |
| <a id="field-content-sha256" name="field-content-sha256"></a><a id="opt-content-sha256" name="opt-content-sha256"></a>`--content-sha256` / `content_sha256` | SHA-256 of the referenced content bytes. text. | source |
| <a id="field-context" name="field-context"></a><a id="opt-context" name="opt-context"></a>`--context` / `context` | Situation in which this artifact or decision is relevant. text. | decision |
| <a id="field-contract" name="field-contract"></a><a id="opt-contract" name="opt-contract"></a>`--contract` / `contract` | Interface contract the two components must satisfy. JSON value. | interface |
| <a id="field-contract-not-applicable" name="field-contract-not-applicable"></a><a id="opt-contract-not-applicable" name="opt-contract-not-applicable"></a>`--contract-not-applicable` / `contract_not_applicable` | Reason the interface has no applicable contract. text. | interface |
| <a id="field-criticality" name="field-criticality"></a><a id="opt-criticality" name="opt-criticality"></a>`--criticality` / `criticality` | Severity classification of the requirement. one of `normal`, `important`, `critical`, `safety_critical`. | requirement |
| <a id="field-decision" name="field-decision"></a>`--decision` / `decision` | Choice recorded by this decision artifact. text. | decision |
| <a id="field-definition" name="field-definition"></a><a id="opt-definition" name="opt-definition"></a>`--definition` / `definition` | Meaning of the vocabulary term. text. | term |
| <a id="field-description" name="field-description"></a><a id="opt-description" name="opt-description"></a>`--description` / `description` | Description of the object in the project domain. text. | capability, component, interface, issue, risk, task |
| <a id="field-deviation-authority" name="field-deviation-authority"></a><a id="opt-deviation-authority" name="opt-deviation-authority"></a>`--deviation-authority` / `deviation_authority` | Who may authorize a deviation. JSON value. | requirement |
| <a id="field-deviation-conditions" name="field-deviation-conditions"></a><a id="opt-deviation-conditions" name="opt-deviation-conditions"></a>`--deviation-conditions` / `deviation_conditions` | Conditions under which a deviation may be considered. text. | requirement |
| <a id="field-dimensions" name="field-dimensions"></a><a id="opt-dimensions" name="opt-dimensions"></a>`--dimensions` / `dimensions` | Dimensions used in configuration selection. JSON array. | configuration, verification |
| <a id="field-display-id" name="field-display-id"></a><a id="opt-display-id" name="opt-display-id"></a>`--display-id` / `display_id` | Reader-facing identifier, separate from the allocated artifact identity. text. | All 24 kinds |
| <a id="field-document-role" name="field-document-role"></a><a id="opt-document-role" name="opt-document-role"></a>`--document-role` / `document_role` | Role the document serves in this project. one of `primary_specification`, `supporting`. | document |
| <a id="field-done-criteria" name="field-done-criteria"></a><a id="opt-done-criteria" name="opt-done-criteria"></a>`--done-criteria` / `done_criteria` | Observable conditions for completing the task. JSON array. | milestone, task |
| <a id="field-encoding" name="field-encoding"></a><a id="opt-encoding" name="opt-encoding"></a>`--encoding` / `encoding` | Encoding used to interpret the source content. text. | code_ref |
| <a id="field-end-line" name="field-end-line"></a><a id="opt-end-line" name="opt-end-line"></a>`--end-line` / `end_line` | Last line of the referenced source range. JSON integer. | code_ref |
| <a id="field-evidence-kinds" name="field-evidence-kinds"></a><a id="opt-evidence-kinds" name="opt-evidence-kinds"></a>`--evidence-kinds` / `evidence_kinds` | Types of verification evidence expected. JSON array. | verification |
| <a id="field-evidence-slots" name="field-evidence-slots"></a><a id="opt-evidence-slots" name="opt-evidence-slots"></a>`--evidence-slots` / `evidence_slots` | Declared slots in which verification evidence is required. JSON array. | verification |
| <a id="field-exceptions" name="field-exceptions"></a><a id="opt-exceptions" name="opt-exceptions"></a>`--exceptions` / `exceptions` | Alternative or exceptional paths of the scenario. JSON array. | requirement, scenario |
| <a id="field-excerpt" name="field-excerpt"></a><a id="opt-excerpt" name="opt-excerpt"></a>`--excerpt` / `excerpt` | Passage taken from the referenced source. text. | source |
| <a id="field-extensions" name="field-extensions"></a><a id="opt-extensions" name="opt-extensions"></a>`--extensions` / `extensions` | Application-specific extension fields. JSON object. | All 24 kinds |
| <a id="field-external-identities" name="field-external-identities"></a><a id="opt-external-identities" name="opt-external-identities"></a>`--external-identities` / `external_identities` | Identities of the same item in external systems. JSON array. | All 24 kinds |
| <a id="field-file-sha256" name="field-file-sha256"></a><a id="opt-file-sha256" name="opt-file-sha256"></a>`--file-sha256` / `file_sha256` | SHA-256 of the exact referenced file bytes. text. | code_ref |
| <a id="field-filter" name="field-filter"></a>`--filter` / `filter` | Filter used by this view to select its records. JSON object. | view |
| <a id="field-forbidden-synonyms" name="field-forbidden-synonyms"></a><a id="opt-forbidden-synonyms" name="opt-forbidden-synonyms"></a>`--forbidden-synonyms` / `forbidden_synonyms` | Names whose use for this term is disallowed. JSON array. | term |
| <a id="field-formats" name="field-formats"></a><a id="opt-formats" name="opt-formats"></a>`--formats` / `formats` | Output formats offered by this view. JSON array. | view |
| <a id="field-git-blob" name="field-git-blob"></a><a id="opt-git-blob" name="opt-git-blob"></a>`--git-blob` / `git_blob` | Git blob identity of the referenced file. text. | code_ref |
| <a id="field-git-commit" name="field-git-commit"></a><a id="opt-git-commit" name="opt-git-commit"></a>`--git-commit` / `git_commit` | Git commit containing the reference. text. | code_ref |
| <a id="field-grouping" name="field-grouping"></a><a id="opt-grouping" name="opt-grouping"></a>`--grouping` / `grouping` | Keys used to group records in the view. JSON array. | view |
| <a id="field-impact" name="field-impact"></a><a id="opt-impact" name="opt-impact"></a>`--impact` / `impact` | Impact if the risk materializes. JSON value. | risk |
| <a id="field-implementation-status" name="field-implementation-status"></a>`--implementation-status` / `implementation_status` | Current implementation state of the artifact. one of `not_started`, `in_progress`, `implemented`, `blocked`, `not_applicable`. | capability, component, interface, requirement, task |
| <a id="field-issue-status" name="field-issue-status"></a><a id="opt-issue-status" name="opt-issue-status"></a>`--issue-status` / `issue_status` | Current state of the issue. text. | issue |
| <a id="field-language" name="field-language"></a><a id="opt-language" name="opt-language"></a>`--language` / `language` | Language tag for the authored text. text. | All 24 kinds |
| <a id="field-language-policy-override" name="field-language-policy-override"></a><a id="opt-language-policy-override" name="opt-language-policy-override"></a>`--language-policy-override` / `language_policy_override` | Explicit override of the applicable language policy. JSON object. | document, section |
| <a id="field-locator" name="field-locator"></a><a id="opt-locator" name="opt-locator"></a>`--locator` / `locator` | How to locate the original source. text. | source |
| <a id="field-main-flow" name="field-main-flow"></a><a id="opt-main-flow" name="opt-main-flow"></a>`--main-flow` / `main_flow` | Ordered steps of the normal scenario. JSON array. | scenario |
| <a id="field-method" name="field-method"></a><a id="opt-method" name="opt-method"></a>`--method` / `method` | Method used to perform the verification. one of `inspection`, `review`, `analysis`, `simulation`, `automated_test`, `manual_test`, `formal_proof`, `monitoring`, `audit`, `measurement`. | verification |
| <a id="field-name" name="field-name"></a><a id="opt-name" name="opt-name"></a>`--name` / `name` | Name used to identify the object to readers. text. | configuration, release |
| <a id="field-normative-force" name="field-normative-force"></a><a id="opt-normative-force" name="opt-normative-force"></a>`--normative-force` / `normative_force` | Obligation level of the requirement. one of `must`, `must_not`, `should`, `may`. | requirement |
| <a id="field-object" name="field-object"></a><a id="opt-object" name="opt-object"></a>`--object` / `object` | Object addressed by this artifact. JSON value. | requirement |
| <a id="field-objective" name="field-objective"></a><a id="opt-objective" name="opt-objective"></a>`--objective` / `objective` | Outcome sought by the milestone or release. text. | milestone, release |
| <a id="field-oracle" name="field-oracle"></a><a id="opt-oracle" name="opt-oracle"></a>`--oracle` / `oracle` | Criterion used to judge the observed test result. JSON value. | test, verification |
| <a id="field-outcome" name="field-outcome"></a><a id="opt-outcome" name="opt-outcome"></a>`--outcome` / `outcome` | Expected outcome of the scenario or procedure. text. | capability |
| <a id="field-owner" name="field-owner"></a>`--owner` / `owner` | Person or team responsible for the artifact. JSON value. | All 24 kinds |
| <a id="field-parent" name="field-parent"></a>`--parent` / `parent` | Identity of the parent in the document or artifact hierarchy. JSON value. | configuration |
| <a id="field-path" name="field-path"></a><a id="opt-path" name="opt-path"></a>`--path` / `path` | Path of the referenced item. text. | code_ref |
| <a id="field-payload" name="field-payload"></a><a id="opt-payload" name="opt-payload"></a>`--payload` / `payload` | Data carried by this content block. JSON object. | content_block |
| <a id="field-permanent-status-reason" name="field-permanent-status-reason"></a><a id="opt-permanent-status-reason" name="opt-permanent-status-reason"></a>`--permanent-status-reason` / `permanent_status_reason` | Reason for assigning a permanent status. text. | issue |
| <a id="field-postconditions" name="field-postconditions"></a><a id="opt-postconditions" name="opt-postconditions"></a>`--postconditions` / `postconditions` | Conditions expected after the scenario. JSON array. | scenario |
| <a id="field-preconditions" name="field-preconditions"></a><a id="opt-preconditions" name="opt-preconditions"></a>`--preconditions` / `preconditions` | Conditions required before the scenario. JSON array. | requirement, scenario, verification |
| <a id="field-priority" name="field-priority"></a><a id="opt-priority" name="opt-priority"></a>`--priority` / `priority` | Relative priority of fulfilling the requirement. one of `mandatory`, `high`, `medium`, `low`. | capability, need, requirement |
| <a id="field-probability" name="field-probability"></a><a id="opt-probability" name="opt-probability"></a>`--probability` / `probability` | Estimated likelihood of the risk. JSON value. | risk |
| <a id="field-procedure" name="field-procedure"></a><a id="opt-procedure" name="opt-procedure"></a>`--procedure` / `procedure` | Steps used to perform the test. JSON value. | verification |
| <a id="field-provenance" name="field-provenance"></a><a id="opt-provenance" name="opt-provenance"></a>`--provenance` / `provenance` | Origin of this item or its underlying data. JSON array. | All 24 kinds |
| <a id="field-purpose" name="field-purpose"></a><a id="opt-purpose" name="opt-purpose"></a>`--purpose` / `purpose` | Intended use of the document or view. text. | document |
| <a id="field-rationale" name="field-rationale"></a>`--rationale` / `rationale` | Reason for the recorded choice or requirement. text. | decision, need, requirement |
| <a id="field-readiness-policy" name="field-readiness-policy"></a><a id="opt-readiness-policy" name="opt-readiness-policy"></a>`--readiness-policy` / `readiness_policy` | Criteria used to judge release readiness. JSON object. | release |
| <a id="field-reevaluation-condition" name="field-reevaluation-condition"></a><a id="opt-reevaluation-condition" name="opt-reevaluation-condition"></a>`--reevaluation-condition` / `reevaluation_condition` | When the decision or waiver needs reconsideration. text. | assumption |
| <a id="field-reference-kind" name="field-reference-kind"></a><a id="opt-reference-kind" name="opt-reference-kind"></a>`--reference-kind` / `reference_kind` | Kind of reference used to locate the source. one of `file`, `line_range`, `text_anchor`, `symbol_hint`, `generated_artifact`. | code_ref |
| <a id="field-relation-projections" name="field-relation-projections"></a><a id="opt-relation-projections" name="opt-relation-projections"></a>`--relation-projections` / `relation_projections` | Relations to project into the view. JSON array. | view |
| <a id="field-relations" name="field-relations"></a><a id="opt-relations" name="opt-relations"></a>`--relations` / `relations` | Typed links owned by the artifact. JSON array. | All 24 kinds |
| <a id="field-render-policy" name="field-render-policy"></a><a id="opt-render-policy" name="opt-render-policy"></a>`--render-policy` / `render_policy` | Rules for rendering the selected content. JSON object. | document |
| <a id="field-requirement-kind" name="field-requirement-kind"></a><a id="opt-requirement-kind" name="opt-requirement-kind"></a>`--requirement-kind` / `requirement_kind` | Domain category of the requirement. one of `functional`, `quality`, `interface`, `data`, `constraint`, `security`, `safety`, `compliance`. | requirement |
| <a id="field-resolution-criteria" name="field-resolution-criteria"></a><a id="opt-resolution-criteria" name="opt-resolution-criteria"></a>`--resolution-criteria` / `resolution_criteria` | Criteria that determine whether the issue is resolved. JSON value. | issue |
| <a id="field-response" name="field-response"></a><a id="opt-response" name="opt-response"></a>`--response` / `response` | Planned response to the risk or identified condition. JSON value. | requirement |
| <a id="field-responsibility" name="field-responsibility"></a><a id="opt-responsibility" name="opt-responsibility"></a>`--responsibility` / `responsibility` | Responsibility of the component. text. | component |
| <a id="field-risk-status" name="field-risk-status"></a><a id="opt-risk-status" name="opt-risk-status"></a>`--risk-status` / `risk_status` | Current state of risk handling. text. | risk |
| <a id="field-scope" name="field-scope"></a>`--scope` / `scope` | Scope in which this artifact is applicable. JSON value. | requirement |
| <a id="field-scope-descriptor" name="field-scope-descriptor"></a><a id="opt-scope-descriptor" name="opt-scope-descriptor"></a>`--scope-descriptor` / `scope_descriptor` | Selection, closure and boundary of the declared scope. JSON object. | release, view |
| <a id="field-selection" name="field-selection"></a><a id="opt-selection" name="opt-selection"></a>`--selection` / `selection` | Records or resources selected by this definition. JSON object. | configuration |
| <a id="field-selection-sha256" name="field-selection-sha256"></a><a id="opt-selection-sha256" name="opt-selection-sha256"></a>`--selection-sha256` / `selection_sha256` | SHA-256 binding the recorded selection. text. | code_ref |
| <a id="field-sort" name="field-sort"></a>`--sort` / `sort` | Ordering of the selected records. JSON array. | view |
| <a id="field-source-component" name="field-source-component"></a><a id="opt-source-component" name="opt-source-component"></a>`--source-component` / `source_component` | Identity of the component providing this side of the interface. text. | interface |
| <a id="field-source-kind" name="field-source-kind"></a><a id="opt-source-kind" name="opt-source-kind"></a>`--source-kind` / `source_kind` | Kind of original source. text. | source |
| <a id="field-stakeholder" name="field-stakeholder"></a><a id="opt-stakeholder" name="opt-stakeholder"></a>`--stakeholder` / `stakeholder` | Stakeholder whose need is represented. JSON value. | need |
| <a id="field-start-line" name="field-start-line"></a><a id="opt-start-line" name="opt-start-line"></a>`--start-line` / `start_line` | First line of the referenced source range. JSON integer. | code_ref |
| <a id="field-statement" name="field-statement"></a><a id="opt-statement" name="opt-statement"></a>`--statement` / `statement` | Text expressing the goal, need or requirement. text. | assumption, goal, need, requirement |
| <a id="field-subjects" name="field-subjects"></a><a id="opt-subjects" name="opt-subjects"></a>`--subjects` / `subjects` | Identities covered by this artifact. JSON array. | verification |
| <a id="field-success-criterion" name="field-success-criterion"></a><a id="opt-success-criterion" name="opt-success-criterion"></a>`--success-criterion` / `success_criterion` | Observable criterion for success. JSON value. | goal |
| <a id="field-symbol-hint" name="field-symbol-hint"></a><a id="opt-symbol-hint" name="opt-symbol-hint"></a>`--symbol-hint` / `symbol_hint` | Symbol to help locate the code reference. text. | code_ref |
| <a id="field-synonyms" name="field-synonyms"></a><a id="opt-synonyms" name="opt-synonyms"></a>`--synonyms` / `synonyms` | Accepted alternatives for the vocabulary term. JSON array. | term |
| <a id="field-tags" name="field-tags"></a><a id="opt-tags" name="opt-tags"></a>`--tags` / `tags` | Tags attached to the artifact. JSON array. | All 24 kinds |
| <a id="field-target-component" name="field-target-component"></a><a id="opt-target-component" name="opt-target-component"></a>`--target-component` / `target_component` | Identity of the component at the other end of the interface. text. | interface |
| <a id="field-target-date" name="field-target-date"></a><a id="opt-target-date" name="opt-target-date"></a>`--target-date` / `target_date` | Date targeted for completion. text. | release |
| <a id="field-term" name="field-term"></a><a id="opt-term" name="opt-term"></a>`--term` / `term` | Preferred vocabulary term. text. | term |
| <a id="field-test-identity" name="field-test-identity"></a><a id="opt-test-identity" name="opt-test-identity"></a>`--test-identity` / `test_identity` | Stable identity of the test that produces evidence. JSON value. | test |
| <a id="field-test-type" name="field-test-type"></a><a id="opt-test-type" name="opt-test-type"></a>`--test-type` / `test_type` | Kind of test or procedure. text. | test |
| <a id="field-text-direction" name="field-text-direction"></a><a id="opt-text-direction" name="opt-text-direction"></a>`--text-direction` / `text_direction` | Reading direction of the text. one of `ltr`, `rtl`, `auto`. | All 24 kinds |
| <a id="field-thresholds" name="field-thresholds"></a><a id="opt-thresholds" name="opt-thresholds"></a>`--thresholds` / `thresholds` | Threshold values used to interpret the result. JSON array. | requirement |
| <a id="field-timing" name="field-timing"></a><a id="opt-timing" name="opt-timing"></a>`--timing` / `timing` | Timing constraints or expectations. JSON value. | requirement |
| <a id="field-title" name="field-title"></a>`--title` / `title` | Short title for readers. text. | All 24 kinds |
| <a id="field-trigger" name="field-trigger"></a><a id="opt-trigger" name="opt-trigger"></a>`--trigger` / `trigger` | Event that starts the scenario. requirement: JSON value · scenario: text. | requirement, scenario |
| <a id="field-validation-method" name="field-validation-method"></a><a id="opt-validation-method" name="opt-validation-method"></a>`--validation-method` / `validation_method` | How the assumption will be validated. text. | assumption |
| <a id="field-validation-status" name="field-validation-status"></a><a id="opt-validation-status" name="opt-validation-status"></a>`--validation-status` / `validation_status` | Current validation state. text. | assumption |
| <a id="field-verification-plan-status" name="field-verification-plan-status"></a>`--verification-plan-status` / `verification_plan_status` | State of verification planning. one of `not_planned`, `planned`, `running`, `waived`, `not_applicable`. | capability, requirement, task |
| <a id="field-verification-waiver" name="field-verification-waiver"></a><a id="opt-verification-waiver" name="opt-verification-waiver"></a>`--verification-waiver` / `verification_waiver` | Bound waiver for the applicable verification obligation. JSON value. | capability, requirement, task |

<a id="artifact-kinds" name="artifact-kinds"></a>
### Required fields by artifact kind

Use the list to prepare an input file. It lists the schema obligations before command-supplied defaults such as empty relations and extensions. An explicitly required field can have additional constraints depending on another field or the project’s rules. Inspect the selected type and preview it when constructing a draft.

| Kind | Required draft properties |
| --- | --- |
| `assumption` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`statement`](#field-statement), [`validation_status`](#field-validation-status), [`owner`](#field-owner) |
| `capability` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`description`](#field-description), [`owner`](#field-owner), [`implementation_status`](#field-implementation-status), [`verification_plan_status`](#field-verification-plan-status) |
| `code_ref` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`path`](#field-path), [`reference_kind`](#field-reference-kind), [`file_sha256`](#field-file-sha256) |
| `component` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`description`](#field-description), [`responsibility`](#field-responsibility), [`owner`](#field-owner), [`implementation_status`](#field-implementation-status) |
| `configuration` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`name`](#field-name), [`dimensions`](#field-dimensions), [`selection`](#field-selection) |
| `content_block` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`block_kind`](#field-block-kind), [`payload`](#field-payload) |
| `decision` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`context`](#field-context), [`decision`](#field-decision), [`rationale`](#field-rationale), [`owner`](#field-owner) |
| `document` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`language`](#field-language), [`purpose`](#field-purpose), [`audience`](#field-audience), [`document_role`](#field-document-role), [`render_policy`](#field-render-policy) |
| `goal` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`statement`](#field-statement), [`owner`](#field-owner) |
| `interface` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`description`](#field-description), [`source_component`](#field-source-component), [`target_component`](#field-target-component), [`owner`](#field-owner), [`implementation_status`](#field-implementation-status) |
| `issue` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`description`](#field-description), [`issue_status`](#field-issue-status), [`owner`](#field-owner) |
| `milestone` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`objective`](#field-objective), [`owner`](#field-owner) |
| `need` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`stakeholder`](#field-stakeholder), [`statement`](#field-statement), [`owner`](#field-owner) |
| `release` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`name`](#field-name), [`objective`](#field-objective), [`readiness_policy`](#field-readiness-policy) |
| `requirement` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`language`](#field-language), [`requirement_kind`](#field-requirement-kind), [`normative_force`](#field-normative-force), [`statement`](#field-statement), [`priority`](#field-priority), [`criticality`](#field-criticality), [`implementation_status`](#field-implementation-status), [`verification_plan_status`](#field-verification-plan-status) |
| `risk` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`description`](#field-description), [`probability`](#field-probability), [`impact`](#field-impact), [`risk_status`](#field-risk-status), [`owner`](#field-owner) |
| `scenario` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`actors`](#field-actors), [`trigger`](#field-trigger), [`main_flow`](#field-main-flow) |
| `section` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions) |
| `source` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`source_kind`](#field-source-kind), [`locator`](#field-locator), [`captured_at`](#field-captured-at) |
| `task` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`description`](#field-description), [`owner`](#field-owner), [`implementation_status`](#field-implementation-status), [`verification_plan_status`](#field-verification-plan-status), [`done_criteria`](#field-done-criteria) |
| `term` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`language`](#field-language), [`term`](#field-term), [`definition`](#field-definition), [`synonyms`](#field-synonyms), [`forbidden_synonyms`](#field-forbidden-synonyms), [`owner`](#field-owner) |
| `test` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`test_identity`](#field-test-identity), [`test_type`](#field-test-type), [`oracle`](#field-oracle) |
| `verification` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`method`](#field-method), [`subjects`](#field-subjects), [`preconditions`](#field-preconditions), [`procedure`](#field-procedure), [`oracle`](#field-oracle), [`evidence_kinds`](#field-evidence-kinds), [`evidence_slots`](#field-evidence-slots), [`dimensions`](#field-dimensions), [`configuration_policy`](#field-configuration-policy) |
| `view` | [`title`](#field-title), [`relations`](#field-relations), [`extensions`](#field-extensions), [`scope_descriptor`](#field-scope-descriptor), [`filter`](#field-filter), [`columns`](#field-columns), [`sort`](#field-sort), [`grouping`](#field-grouping), [`relation_projections`](#field-relation-projections), [`formats`](#field-formats) |

[Back to contents](#contents)

<a id="operations" name="operations"></a>
## 7. Installation details and troubleshooting

<a id="release-downloads" name="release-downloads"></a>
### Choose GitHub Release downloads

Use the assets on the tag you intend to run. The two executable Python zipapps start with an installed CPython 3.10–3.14 on Linux x86-64. [GitHub Releases](https://github.com/cdoehn/specroad/releases)

| What you want to do | What to download |
| --- | --- |
| Run SpecRoad directly | `specroad.pyz`. Run `python3 specroad.pyz --help`. |
| Run the transport directly | `patchharbor-2.0.6.pyz`. Run `python3 patchharbor-2.0.6.pyz --help`. Both standalone zipapps are also included in the SpecRoad wheel. |
| Install the Core using uv or pipx | `specroad-<version>-py3-none-any.whl`. |
| Start an external chatbot | `specroad-chatbot.zip` contains both tagged zipapps, the startup guide, the local Git diff helper and license notices. [Chatbot quickstart](#chatbot-start) |
| Install offline, including language detection | `specroad-<version>-wheelhouse-linux-x86_64.zip`. Extract it and run `python3 install_specroad.py install --manager uv --scope user --wheelhouse ./wheels --language`. The archive contains the installer, SpecRoad, py3langid and the pinned NumPy wheels for all five supported Python minors. The installer is also available individually. |
| Install on Ubuntu LTS (amd64) | One complete DEB per Ubuntu series. Includes Core, PatchHarbor, language detection, Bash completion and the offline manual. [Install and update with APT](#ubuntu-packages) |
| Transfer the complete portable distribution | `specroad-<version>-offline-linux-x86_64.zip` contains the Core module tree and zipapp, the PatchHarbor runtime, its license, and all five language packages with their manifests. |
| Obtain one language add-on | `specroad-language-<version>-cp310-linux-x86_64.zip` through `cp314`. Choose the ABI matching your Python interpreter. Each archive contains the adapter, model, original wheels, licenses and hashes. |
| Check integrity or retrieve corresponding sources | `SHA256SUMS` lists the SHA-256 of every other release asset, including `specroad-gnu-runtime-sources-v1.zip`. Use the source archive from the same tag. |

A pushed version tag matching the package version (for example `v0.2.0` for `0.2.0`) prepares a GitHub Release draft with the checked downloads. Maintainers can also dispatch the release workflow for an existing tag and draft. Publish the draft after the upload check succeeds. On a published release the workflow verifies the set and can supply missing files when GitHub still permits it. A retry reuses matching files and reports a conflict if an existing file has different bytes. [Release workflow](.github/workflows/release-sources.yml) · [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

<a id="ubuntu-packages" name="ubuntu-packages"></a>
### Install on Ubuntu with APT

Starting with 0.2.2, each supported Ubuntu LTS release has one complete system-wide package for amd64. It installs the CLI, the pinned PatchHarbor runtime and all nine language candidates. The analyzer can also report an undetermined language. Choose the package that matches the host.

| Ubuntu | Archive suite | System Python |
| --- | --- | --- |
| 22.04 LTS | jammy | 3.10 |
| 24.04 LTS | noble | 3.12 |
| 26.04 LTS | resolute | 3.14 |

**Install a release file.** The following Bash commands select the correct file for the current host and check its published digest and GitHub build provenance. They use a current GitHub CLI with `gh attestation verify`. You can also download the same DEB and `SHA256SUMS` from the tag's release page. Once the declared Ubuntu system dependencies are installed, the DEB works offline, including language detection. [Release 1.2.2](https://github.com/cdoehn/specroad/releases/tag/v1.2.2)

```bash
set -e
. /etc/os-release
[[ "$ID" == ubuntu && $(dpkg --print-architecture) == amd64 ]]
case "$VERSION_ID" in 22.04|24.04|26.04) ;; *) echo "Unsupported Ubuntu series"; exit 1 ;; esac
tag=v1.2.2
deb="specroad_${tag#v}-1ubuntu${VERSION_ID}.1_amd64.deb"
mkdir -p specroad-download && cd specroad-download
gh release download "$tag" --repo cdoehn/specroad --pattern "$deb" --pattern SHA256SUMS
sha256sum --check --ignore-missing SHA256SUMS
gh attestation verify "./$deb" --repo cdoehn/specroad --source-ref "refs/tags/$tag"
sudo apt install "./$deb"
specroad version
```

**Receive updates through APT.** After the first stable archive is published, run these Bash commands once on each supported host. The release workflow attests the public signing key. Its primary OpenPGP fingerprint is `0D0BCB0B6C1C3EAC4BCFBFF38FE5FDA2E4907CA1`. A copy of the public certificate is in the tagged source tree. [Archive public key](tools/distribution_assets/ubuntu-archive.asc) The `Signed-By` entry restricts this key to the SpecRoad source.

```bash
set -e
. /etc/os-release
case "$ID:$VERSION_CODENAME:$(dpkg --print-architecture)" in
  ubuntu:jammy:amd64|ubuntu:noble:amd64|ubuntu:resolute:amd64) ;;
  *) echo "Unsupported Ubuntu series or architecture"; exit 1 ;;
esac
repo=https://cdoehn.github.io/specroad
key=$(mktemp)
curl -fsSL "$repo/specroad-archive-keyring.gpg" -o "$key"
gh attestation verify "$key" --repo cdoehn/specroad \
  --signer-workflow cdoehn/specroad/.github/workflows/release-sources.yml
sudo install -d -m 0755 /etc/apt/keyrings
sudo install -m 0644 "$key" /etc/apt/keyrings/specroad.gpg
rm "$key"
sudo tee /etc/apt/sources.list.d/specroad.sources >/dev/null <<EOF
Types: deb
URIs: $repo
Suites: $VERSION_CODENAME
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/specroad.gpg
EOF
sudo apt update
sudo apt install specroad
specroad version
```

Use `sudo apt update && sudo apt upgrade` for subsequent updates. Use `sudo apt-mark hold specroad` to keep one host on its current package and `sudo apt-mark unhold specroad` to resume updates. `apt-cache policy specroad` shows the installed and candidate Debian versions. The revision after the first hyphen can increase independently of the Core version printed by `specroad version`. Pages keeps the two newest stable packaging versions per suite. Older release files remain on their GitHub tags.

**Installed paths.** Run `specroad` or `man specroad`. Bash completion offers command groups, subcommands and their options. For explicit transport bindings, the Core PYZ and pinned PatchHarbor PYZ live under `/usr/lib/specroad/specroad/_installed/` alongside their `SHA256SUMS`. Invoke the private runtime directly with `python3 -ISB /usr/lib/specroad/specroad/_installed/patchharbor-2.0.6.pyz --help`. Read `/usr/share/doc/specroad/copyright` and its `licenses/` directory for component licenses and the matching GitHub source companion.

Minimized Ubuntu images can omit manuals and documentation when `dpkg` unpacks an archive. To retain these files, run the following command before installing or reinstalling the DEB.

```bash
printf '%s\n' 'path-include=/usr/share/man/man1/specroad.1.gz' 'path-include=/usr/share/doc/specroad/*' \
  | sudo tee /etc/dpkg/dpkg.cfg.d/zz-specroad-docs >/dev/null
```

**Remove the package.** `sudo apt remove specroad` uninstalls the tools. Your projects remain at the locations you created. To remove the update source as well, delete `/etc/apt/sources.list.d/specroad.sources` and `/etc/apt/keyrings/specroad.gpg`, then run `sudo apt update`. For installation under your own account, use the [uv instructions](#install).

<a id="upgrade-110" name="upgrade-110"></a>
<a id="upgrade-111" name="upgrade-111"></a>
<a id="upgrade-120" name="upgrade-120"></a>
<a id="upgrade-121" name="upgrade-121"></a>
<a id="upgrade-122" name="upgrade-122"></a>
### Upgrade to 1.2.2

Check `specroad version --format json` and keep the previous distribution
until you have verified the new one. Use the same installation method and
account. An upgrade of the program does not rewrite a project.

**From 1.2.1.** Existing projects need no migration. For AI exchange, update
both ends to SpecRoad 1.2.2 with [PatchHarbor 2.0.6](https://github.com/cdoehn/patchharbor/releases/tag/v2.0.6).
Complete an outstanding round trip with its original tools or export a fresh
[bound handoff](#chatbot-round-trip) from the original checkout. Keep earlier
packages and receipts with their original tools. Renaming a ZIP or replacing
the nested runtime breaks its binding. Ordinary project bundles are unchanged.

**From 1.2.0.** The 1.2.1 repository changes required no project migration.
Follow the transport upgrade above as well. Generated files that include
the tool version can have new hashes.

If your agent works in the SpecRoad source tree, start with the
[repository guide](AGENTS.md). Use the [path map](docs/development/archive/Path_Map.md)
to update references to renamed files. To find a command, requirement
or test case, use the [repository index](docs/development/README.md#on-demand-navigation).

**From 1.1.1.** Existing projects need no migration. Your usual
`release readiness` command still uses the stored evidence. The result
format stays `release-readiness-v2`. Opt in to each new capability separately.

- Use [`--explain`](#cmd-release-readiness) to trace release blockers.
  Readers that request it should check `result.explanation.format_version`
  for `release-obligations-v1` and inspect the provisional reasons.
- To submit [external run evidence](#external-release-runs), register a
  trusted verifier in the host and pass `--external-runs FILE`. Each new
  run needs its own evidence. Omit the option for the stored evidence alone.
- For a [group review](#review-a-set), inspect the current relations and
  obtain a human decision for each selected ID. The host must authenticate
  that exact selection. Individual reviews remain available. A passing run
  cannot resolve a rejected relation or accept a risk.

**From 1.1.0.** No project migration is required. [Rendered HTML documents
and plans](#cmd-render) now include an embedded icon and a credit. PDF and
DOCX plans also include the credit. Add [`--no-branding`](#opt-no-branding)
to omit these additions. Check any stored output hashes against the new
files because version metadata can still change.

**From 1.0.0.** Update readiness readers before switching. Since 1.1.0,
SpecRoad emits only the [compact v2 release report](#cmd-release-readiness). Resolve the shared
exclusions for each check and verify hashes against the compact data.
Keep earlier reports with their original hashes.

| Current installation | How to upgrade |
| --- | --- |
| Ubuntu package | With the [signed repository](#ubuntu-packages) configured, run `sudo apt update`, check `apt-cache policy specroad` for the candidate version, then run `sudo apt install --only-upgrade specroad`. For a direct install, verify and install the new DEB for the same Ubuntu series. |
| Portable or chatbot distribution | Extract the new verified package into a separate directory. Keep the matching tools and instructions together. Run `python3 specroad.pyz version --format json` there before switching paths. |
| uv or pipx | Prepare a [local wheelhouse](#install-management) with the new wheel and any language dependencies for your Python ABI. Run the installer’s `upgrade` action with the original manager and scope. |

Confirm the version and build from the path your agent actually uses.
Read `specroad capabilities --format json` again before reusing a saved command
description. Start with `specroad project inspect --format json` and
`specroad validate --format json` from the project directory. Keep the same
product inputs and [checkout](#code-root) when comparing reports.
The [validation cache](#opt-cache) is optional. Allow a new build to recompute
observations. The program version, project schema and release review policy
have separate versions. Keep your existing policy until you have compared
the [review profiles](#release-review-profiles) and authorized a change.

<a id="install-management" name="install-management"></a>
### Install from wheels, upgrade or remove SpecRoad

For an offline installation, put the SpecRoad wheel for the version you intend to run in a local wheelhouse. Use the installer supplied with that checkout or distribution. If you have the source tree and need to build the wheel yourself, run `uv build --wheel --out-dir wheels` in the repository root and use the actual filename it reports. Building from source needs the declared build dependencies. The installer uses only the supplied wheels and an already installed interpreter.

**Personal installation.** From the source repository with wheels in `./wheels`:

```sh
python3 tools/install_specroad.py install --manager uv --scope user --wheelhouse ./wheels
specroad version --format json
```

To upgrade, put the newer verified wheel in the wheelhouse and run `python3 tools/install_specroad.py upgrade --manager uv --scope user --wheelhouse ./wheels`. To remove the tool, run `python3 tools/install_specroad.py uninstall --manager uv --scope user`. Personal projects live outside this environment. Select `--manager pipx` instead to use pipx for all three operations. Pick one manager per command directory.

**Shared Linux installation.** Place the trusted installer and wheels under administrative control. The following example assumes the installer at `/srv/specroad/install_specroad.py`, the wheels in `/srv/specroad/wheels`, and a system-managed uv executable visible to sudo. Installing from a user-writable installer as root would allow that account to execute code as root.

```sh
sudo /usr/bin/python3 /srv/specroad/install_specroad.py install --manager uv --scope system --wheelhouse /srv/specroad/wheels
/usr/local/bin/specroad version --format json
```

For a system upgrade, use the same command with `upgrade`. To remove this system installation, use `sudo /usr/bin/python3 /srv/specroad/install_specroad.py uninstall --manager uv --scope system`. System uv environments live in `/opt/uv/tools`, system pipx environments in `/opt/pipx`. Both expose the command in `/usr/local/bin`. Verify it from an ordinary user account. Keep `~/.local/bin` on PATH for a personal install, or `/usr/local/bin` for the shared one.

| Installer argument | When and how to use it |
| --- | --- |
| `install`, `upgrade`, `uninstall` | Select exactly one operation. An upgrade looks up the installed package name in the wheelhouse. An uninstall needs no wheelhouse. |
| `--manager uv` or `--manager pipx` | Select the already installed tool manager that owns this installation. Use the same manager to upgrade or remove it. |
| `--scope user` or `--scope system` | Run a personal action as the intended ordinary user. Run a system action as an administrator with a shared interpreter and manager. |
| `--wheelhouse DIR` | Required for installation and upgrade. Supply a local directory containing the usable distribution and the selected optional dependencies. |
| `--python /absolute/path` | Install only. The default is the running interpreter for user scope and `/usr/bin/python3` for system scope. Choose a supported CPython 3.10–3.14. |
| `--language` | Install only. Enables the optional language extra. Supply the verified Linux x86-64 wheels for the chosen CPython ABI along with the Core wheel. |
| `-h`, `--help` | List all actions and the twelve manager/scope/action combinations without installing anything. |

The supported offline language set uses py3langid 0.4.0 with NumPy 2.2.6 on Python 3.10 and NumPy 2.3.5 on 3.11–3.14. A core-only install remains useful for local specification work. The packaged installer and this guide are also installed under `share/specroad` in the managed prefix. The wheel contains the standalone SpecRoad and PatchHarbor zipapps and their identity data in `specroad/_installed/`. Use the independently checked distribution hashes when transporting them. [uv tool documentation](https://docs.astral.sh/uv/concepts/tools/) · [pipx command reference](https://pipx.pypa.io/stable/docs/)

<a id="troubleshooting" name="troubleshooting"></a>
### Diagnose a failed or incomplete operation

| Symptom | What to check |
| --- | --- |
| The shell cannot find `specroad`, or shows an unexpected version | Use `command -v specroad` and `specroad version --format json`. Compare the path, manager, Python and build identity with the installation you intended. |
| A build cannot fetch its backend | Check the package index, the host’s configured certificate trust and the availability of the declared setuptools build dependency. An offline installation can use an already verified wheel. |
| A field, option or subcommand is rejected | Read the matching `--help` page and `command describe` result for this build. Check the command’s local meanings, mutual exclusions, required inputs and JSON quoting. |
| A pipeline has empty, mixed or incomplete output | Request `--format json`, capture stdout separately from stderr, check the process status and parse the complete envelope. Preserve any external result reference with its hash and byte count. |
| A project cannot store native plans | Check its data-format version. Use the explicit migration planning, backup, apply and verification path for the intended version. Preserve the source model until verification succeeds. |
| A planned write conflicts or authorization is refused | Compare the project, ID, revision, request and current bindings. Obtain the actual authority or decision required by the host. A changed input needs a new review. |
| A write was interrupted or its response was lost | Preserve the project and receipt evidence, inspect the lock and recorded transaction, and establish whether publication completed before retrying. For a damaged root, verify a separate complete recovery checkout from the known original. |
| A long-running check returns exit 8 | Keep the external Work directory, original inputs and compatible build. Inspect `work status` and follow its next action. See [checkpoints](#checkpoints). |
| An analyzer is unavailable or language is undetermined | Check the analyzer inventory, the selected engine, installed ABI and sealed request. An unavailable engine produced no classification. A completed classification can legitimately be undetermined. |
| An export refuses its target or cannot write an Office file | Check the output root, a fresh relative name, write permission and space. Native PDF/DOCX export needs local LibreOffice Writer. HTML can also be opened and printed to PDF in a browser. |
| A high coverage percentage seems inconsistent with readiness | Inspect the actual selected population, unknown or empty denominators, current evidence, prerequisite state, recorded risks and outstanding human decisions. |

<a id="project-documents" name="project-documents"></a>
### Project documents, offline help and licensing

The command reference above describes the operator interface. The normative product specification defines the data formats, algorithms and acceptance rules. Contributors can follow the separate development guide to the implementation plan, test policy, decision records and archived evidence. [Product specification](docs/specification/SpecRoad_Specification.md) · [Contributor guide](docs/development/README.md) · [Development archive](docs/development/archive/README.md)

The CLI includes offline help. Start with `specroad --help` or append `--help` to a command. For example, use `specroad validate --help --no-color` for plain text or `specroad validate --help --format json` for machine-readable help.

**Development status and review evidence.** The review dashboard lists accepted, open and stale items against their original modules. It distinguishes human reviews, AI language reviews and the owner’s license grant. The owner’s hands-on approval identifies the build that was reviewed. The implementation plan closed on 8 December 2026 with all 999 positions complete. The `20.n.C` gate passed all 30,306 tests. Product release approval is still pending. The [closeout report](docs/development/archive/history/bundle-908-plan-completion.md) records the remaining evidence. [Review dashboard](reviews/README.md) · [Offline review form](reviews/index.html) · [Review procedure](docs/development/reviews/Contributing.md) · [Recorded operator acceptance](docs/development/archive/history/bundle-900-operator-acceptance.md) · [Final milestone](docs/development/archive/implementation/milestones/M20.md#step-20-n)

**Analyzer performance evidence.** The project owner permits current and future Apply runs to proceed when the exact Core build has no analyzer CPU/RSS measurement. The gate reports `waived_by_owner` and `measurement_status=missing`, then runs the required behavior tests. A measured performance pass requires actual observations for that build. [Analyzer resource checks](docs/development/Analyzer_Resources.md)

SpecRoad-owned code, documentation, examples, tests and build tools use the MIT license. The 225 language-corpus texts have a separate MIT grant. Original conditions continue to apply to third-party material. For a GitHub Release that distributes the language packages, use the matching release’s `specroad-gnu-runtime-sources-v1.zip` attachment for the five packages. Consult the release you actually received, including prereleases. [MIT license](LICENSE) · [Corpus license](reviews/licenses/language-corpus-MIT.txt) · [Third-party notices](THIRD_PARTY.md) · [Original-source mapping](tools/distribution_assets/gnu-runtime/SOURCES.md) · [GitHub Releases](https://github.com/cdoehn/specroad/releases)

[Back to contents](#contents)
