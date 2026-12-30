"""Operating examples that supplement the registry's bound request examples."""

NOTES = {
    "relation.status": (
        "Use --review-set once per relation. Inspect both endpoint statements, rationale, current decision "
        "and history. Keep every displayed ID and selection_sha256 for relation review. A preview grants no approval.",
        "Inspect ai_findings separately. Matching endpoint IDs show where AI evidence may be relevant. "
        "Use --explain in a separate call to check run context and currency.",),
    "relation.review": (
        "For one edge, supply its source, --relation-id, --decision, --reason and a source revision or hash.",
        "For a set, use --input with format_version relation-review-set-v1, displayed_ids, selection_sha256 "
        "and a nonempty confirmations array. Each selected relation_id needs decision confirmed and its own reason. "
        "Inspect with relation status --review-set first. Refresh after any project change.",
        "Use a fresh --request-id and --actor-type human. The host must authenticate this exact selection "
        "and reviewer even on dry runs. No force or proposal redirect. Retry unchanged with the same request ID.",
        "Leave rows marked requires_individual_resolution out of confirmations. Resolve a rejection with "
        "a new individual review. If a write was interrupted, check project integrity before retrying.",),
    "lock.status": (
        "Run this while another command is active. summary.project_use.state is busy, idle or unknown. "
        "Process ID, command, requested jobs, UTC start and elapsed seconds are optional Linux hints.",
        "The result describes the separate native writer record. A busy reader has no writer record. "
        "An idle observation reserves nothing. Never delete writer or interruption records to release a lock.",),
    "version": ("Use specroad version or specroad --version without selecting a project.",),
    "release.readiness": (
        "Run against a release ID. Use a stored verification evaluation and --evaluation-inputs FILE "
        "for original bytes. A conflicting --evaluation is rejected (6). Missing proof blocks readiness (3).",
        "Use --external-runs FILE with --evaluation-inputs for a complete external-runs-v1 inventory. "
        "Only a trusted host can authorize the target, original file, producer and time window. "
        "Without a grant the check blocks. Omit the option for strict stored evidence only.",
        "Read external_runs.assignments in JSON for the run, check, evidence hashes and machine_verified. "
        "Use fresh evidence for each effective run. Superseded evidence stays in external_runs.superseded. "
        "Check reasons for missing runs, other failures or incomplete replacements.",
        "With --explain, compare review_binding_sha256 on the same relation in both results. "
        "A missing or changed hash requires a fresh review check. The hash grants no permission.",
        "Add --explain for a short work list. Use --explain --format json for every ID in "
        "result.explanation.groups, review actors, missing checks, risk decisions and scope_paths. "
        "Follow parent links to the release. Counts overlap across groups. A provisional work list grants no approval.",
        "Check scope_error if a path could not be resolved. On depends_on links, external_dependency "
        "means the target is outside the release seeds. review_in_scope describes the displayed review. "
        "An older rejection marked selected=false is historical. Use finding_indices to look up all "
        "findings in the corresponding gate. A profile preview never supplies an active review.",
        "The full evidence history is checked. In release-readiness-v2 the coverage assessment stores "
        "historical_other_state and unbound rows once in exclusion_groups. Look up exclusion_group_ids "
        "and merge those rows with excluded_evidence by UTF-8 evidence_id. Exit 3 can include a full report.",
        "Wait for the exit code before using redirected JSON. Discard the output on a write or flush "
        "error (5), even if it looks complete.",
        "Preview one profile per call. solo requires a human self-review, ai-assisted an assigned AI "
        "review and regulated an independent human. All eight native gates still apply.",
        "Read profile_preview.active and candidate in JSON. Only an authorized change to readiness_policy "
        "1.2.0 with review_profile (profile, version 1.0.0, release_version) selects a profile. "
        "Restore a reviewed previous policy through the same change process. No preview activates it.",
        "A trusted host must verify human activation and the assigned reviewer on this build. "
        "The standalone reader has no signing authority. Only solo and ai-assisted allow a human "
        "exception for release_review before its exclusive UTC deadline. The review remains open.",
        "Check technical_passed, then reviews, exception_ids and blocking_reasons. Missing evidence "
        "freshness blocks the technical result. After a change to the build, rules or release version, "
        "obtain fresh proofs. Only the active policy determines ready and the exit code.",
    ),
    "render": ("Select one document, built-in view, or plan. A plan uses HTML by default. "
               "A bare --output filename belongs to the generated directory. PDF and DOCX plans require a file and LibreOffice Writer. "
               "Document and plan HTML, PDF plans and DOCX plans carry a small offline SpecRoad credit by default. "
               "Use --no-branding to omit it and the HTML tab icon. "
               "A verified partial plan can be read inline.",),
    "help": (
        "Run specroad, python3 -m specroad, or python3 specroad.pyz with the same arguments. "
        "Use --help or -h after any group or command, even outside a project.",
        "After an upgrade, check version and refresh capabilities and command descriptions. "
        "Program, project schema and release policy versions are independent. "
        "Use environment check before changing a project and validate to inspect current findings.",
        "For installation, upgrade and removal, run python3 tools/install_specroad.py --help "
        "from the release, or python3 install_specroad.py --help beside a copied installer.",
    ),
    "analyzer": ("Choose an analyzer from analyzer list. An external language engine needs its verified "
                 "offline package for this Python ABI. An unavailable engine produces no classification.",),
    "change.batch": (
        "Supply a nonempty operations array in an object via --input FILE or --input -. Name creates with as and "
        "use @name in later source or target fields. Use --as-proposal for AI authoring.",
        "For large batches try --jobs 4. Independent checks of the original and proposed projects can run "
        "in parallel, including --dry-run and --source-map. Small phases and force stay serial. "
        "Unconfirmed worker output triggers serial checks. Operation order and retry identity are unchanged.",
        "For eight or more changed spec/ files, --jobs also limits threads preparing a private copy. "
        "Only the parent publishes it. Small or mixed writes and unsupported filesystems use individual file operations.",
        "For section imports use --input batch.json --source-map sections.json --dry-run --format json. "
        "Use one named artifact.create or guarded artifact.update per entry. Use an empty patch to bind only provenance. "
        "Supply at most one file on stdin. The original is UTF-8 under the project root.",
        'Map example: {"format_version":"specroad-source-map-v1","source_id":"SOURCE_ID","path":"sources/spec.md",'
        '"method":{"name":"reader","version":"1"},"regions":{"a":{"start":"[A]"}},"entries":{"first":{"target":"@one","region":"a"}}}. '
        "Replace SOURCE_ID with a locator-only source whose locator matches path. @one names the create. "
        "For updates use the artifact ID, current expected_revision or expected_sha256 and a patch.",
        "Each start and optional inclusive end must uniquely prefix a line. Entries can also list parents in order "
        "and dependencies by region name. Keep the entry key stable. Review outcome.source_map.entries for content_changed, "
        "provenance_only or unchanged. Resolve needs_review conflicts before retrying. Existing proofs are preserved. "
        "Repeat without --dry-run to publish. A fresh unchanged import writes nothing. Use a new request ID for new inputs.",
        "For a separate migration preview add migration set to file-sha256-v1 to the map and use only guarded updates "
        "with empty patches against the original file. Check attach and already_bound. Old whole-file proofs stay intact. "
        "Remove migration before importing changes. Saved plans and proposals recheck the original on publication. "
        "Mapped imports cannot use --force, including when applying a plan or proposal.",
    ),
    "code-ref": ("Use --project model --code-root checkout from their parent directory. "
                 "From the checkout use --project ../model --code-root . instead. "
                 "Repeat --code-root for every check, refresh, proposal and validation. "
                 "A pinned commit and blob must be available in that checkout. "
                 "Model paths stay under --project. Code paths are relative and cannot traverse links.",),
    "code-ref.capture": ("Pass a path relative to the selected source root. Give both 1-based inclusive line bounds for a UTF-8 selection. Repeat --link for requirement, test or verification IDs. Hashes and audit fields are generated.",),
    "code-ref.check": ("Pass a code reference ID as target. Read state, revision, observed file hash and any unique relocation. "
                       "Exit 0 can report stale or missing. Inspect result.state and result.reason in JSON. "
                       "Keep both directories in place. "
                       "After a conflict, repeat the check before using a digest.",),
    "code-ref.refresh": ("Use the stored code reference ID as target. Pass the revision from check. A unique move is followed automatically. To accept changed bytes, supply the observed --accept-file-sha256 and both bounds for a line selection.",),
    "artifact.create": ('Example goal.json: {"title":"Offline setup","statement":"Complete setup offline.",'
                        '"owner":"product","relations":[],"extensions":{}}. Supply this file with --input. '
                        'The authoring command allocates the identity. Field switches accept plain text for string '
                        'fields and shell-quoted JSON for other field types.',),
    "artifact.update": ("Use the identity and current revision from artifact show. "
                        "For --set, quote the entire pointer and JSON value as a single shell argument.",),
    "bundle": ("A complete project bundle can serve as a backup. A partial bundle records its selection and boundary. "
               "Verify the original bytes, full digest and closure before extracting into a new directory.",),
    "bundle.create": ("For an outbound AI runtime supply both release zipapps and their independent full hashes. "
                      "The outbound carries a PatchHarbor State. Keep the entire ZIP unchanged. "
                      "For a return use the original outbound archive, its hash, the explicit proposal, the sandbox "
                      "project and the trusted PatchHarbor zipapp. Supply an external output root and a relative output name.",
                      "A created return identifies one ZIP and its digest. A no_changes result produces no patch. "
                      "A registered receiving host can accept a draft. Validation, check, review and proposal apply "
                      "are separate steps. When delivery is uncertain, first verify the original receipt and package."),
    "bundle.verify": ("For ai-runtime, verify the original outbound ZIP with the matching trusted zipapp "
                      "and a fresh private workspace. A PatchHarbor Execute Result cannot replace its State.",),
    "bundle.extract": ("For ai-runtime, use a fresh private workspace and a separate new sandbox. "
                       "Preserve reference/outbound.zip for the return. The inner reference/result.zip holds a State.",),
    "change.apply": ("Retain the original change plan and the pre-write backup. After lost stdout, inspect the "
                     "receipt for that exact request before retrying. An interrupted writer leaves its marker in place. "
                     "Keep the original root for diagnosis and validate a separate complete checkout before further work.",),
    "diff": ("Use HEAD for a Git base or --against-kind local with a second project directory. "
             "Relative local paths start at the invocation directory. A missing reference or mismatched project "
             "identity is a failed comparison.",),
    "environment.check": ("Select the command whose prerequisites you need to inspect. "
                          "Unknown capabilities and quotas require further evidence before a write.",),
    "export": ("Choose a destination for exchange bytes. The JSON result identifies the export separately. "
               "Retain the mapping and its exact digest when the exchange format needs a mapping.",),
    "format": ("To publish normalized files, identify the actor. To inspect them, use --check with no write options.",),
    "import": ("Keep the original exchange bytes, accompanying metadata and mapping. Inspect the plan's losses "
               "and digest before supplying the same bindings to import apply.",),
    "init": ("Choose a new or suitable empty destination. Inspect an existing project with project inspect.",),
    "merge": ("Bind the three sources base, ours and theirs. Inspect merge conflicts, resolve each selected "
              "conflict and retain the new plan digest for apply. A reopened checkbox, a delete/edit conflict "
              "and competing sibling orders require explicit decisions.",),
    "migrate": ("The reference-0.1-v1 source contract is version 1.0.1. Supply its explicit mapping and "
                "target version. Missing mappings are reported in the plan.",),
    "migrate.plan": ("Choose separate input and output roots. Supply the mapping file, actor, planning "
                     "timestamp and plan identity. Keep the emitted plan bytes and hashes.",),
    "migrate.apply": ("Supply the bound plan and input hashes, or a completed planning Work directory. "
                      "Verify the full source backup before the first write. The registered host supplies "
                      "publication authority for the transaction; reuse a request ID only for its original data.",),
    "migrate.verify": ("Use the original transaction, plan, mapping, report and full backup with their observed "
                       "hashes. The verification checks the current target and the historic operation separately.",),
    "plan": ("Use native plan and entry identities from the project. The display number is editable. "
             "Use --dry-run to inspect a proposed edit and supply only the intended changes.",),
    "plan.create": ('Example fields.json: {"title":"Implementation","display_id":"P1","language":"en",'
                    '"scope":{"scope_version":"scope-v1","scope_kind":"explicit","selector":{"artifact_ids":[],'
                    '"resource_ids":[]},"configuration_id":null,"closure_profile":"core-closure-v1","boundary_policy":"closed"}}',),
    "plan.entry.add": ('Example fields.json: {"title":"Implement export","display_id":"P1.1","language":"en",'
                       '"entry_kind":"commit","work_kind":"implementation"}. Substitute the existing parent identity.',),
    "plan.update": ('Example fields.json for a title change: {"title":"Revised plan"}.',),
    "plan.entry.update": ('Example fields.json for a title change: {"title":"Verify export"}.',),
    "plan.entry.move": ("Choose the target plan and parent by identity. Position 0 inserts the entry first.",),
    "plan.progress": ("The full report includes explicit parent checks, required and optional leaves, "
                      "review findings and prerequisite paths. An empty stage provides no completion evidence.",
                      "Use --summary for one plan or entry. In JSON, result.observation contains its target ID, "
                      "completed and total required leaves, and one blocker per artifact ID and reason. "
                      "A ready target has an empty blockers list."),
    "plan.entry.check": ("Check the entry's named prerequisites. Numbering alone establishes no dependency.",),
    "plan.coverage": ("Select the intended requirements in the plan scope. A zero denominator yields a null ratio. "
                      "Partial contributions, alternatives and stale evidence have distinct meanings.",),
    "plan.context": ('Select one entry with --step or a JSON selection with --input. '
                     'Qualify a repeated display number with --plan. Use --code-root for source checks. '
                     'Only --input supports resumable Work.',
                     'Inspect progress.readiness.blockers even for a checked step. A checkmark grants no approval. '
                     'missing_links lists empty groups. A linked file is unknown without a bound checkout. '
                     'A missing file was checked and could not be found.',
                     'Offset and limit affect only page.node_ids. Above 262144 canonical bytes, read the full '
                     'JSON file at result_ref.path after checking its size and SHA-256. Keep TMPDIR outside '
                     'the project and checkout. Retry against stable inputs after a source conflict.',
                     'The JSON input identifies the required sources, for example '
                     '{"format_version":"plan-context-request-v1","requirement_ids":["REQ_ID"]}. '
                     'Substitute a real requirement identity.',),
    "plan.impact": ("Inspect affected tasks and previously checked entries after a requirement changes. "
                    "Review stale context before rebinding it.",),
    "plan.rebind": ("Supply the binding_ids to renew and a reason in the JSON file. "
                    "Review the new context separately.",),
    "proposal.change.add-batch": ("Supply a nonempty JSON array of proposal-operation-v1 objects with --input FILE or --input -. "
                                  "All entries append to one proposal in order and advance its content revision once. "
                                  "An invalid entry prevents the whole edit. Item errors identify the zero-based operation_index. "
                                  "Use --dry-run to preview or retry the same input with the original --request-id.",),
    "proposal.review": ("New projects allow an AI to approve its own proposal through an explicit decision. "
                        "In specroad.json, validation_policy.proposal_reviewers accepts human_or_ai, human_or_independent_ai "
                        "or human_only. Existing projects without this key require human review. "
                        "Only human reviewers satisfy minimum_human_proposal_approvals. Actual AI writes require --request-id.",),
    "proposal": ("Retain the proposal identity and revision. Validate, check, open review, record the actual "
                 "review decision, then apply against the reviewed revision with the required authority.",),
    "query": ("Repeat one filter to select any of its values. Different filters and SRX filter files are "
              "combined with AND. Relative --filter paths start at the working directory. Paging follows "
              "selection and sorting; total counts every match.",),
    "trace": ("Direction is relative to the selected artifact. Depth 0 selects the starting level. "
              "Step budgets affect scheduling, while --depth sets the actual traversal boundary.",),
    "validate": ("Use the diagnostics and exit code to identify which checks failed. "
                 "An explicitly partial result applies to its declared scope.",
                 "For a separate checkout use --project model --code-root checkout. "
                 "Both paths start at the working directory. Git comparisons still select model changes. "
                 "Code reads stay in the parent process. Omit --partial when selecting a checkout.",
                 "Keep stdout for the report. --progress auto uses interactive stderr only. "
                 "Use always for redirected logs. Either off or --quiet hides the display.",
                 "For scripts, --status-file writes validation-progress-v1 JSON even with --quiet. "
                 "Use a fresh name in an existing private directory (0700) outside the model, checkout "
                 "and cache. Avoid symlinks. Relative paths start at the working directory. "
                 "Extracted partial bundles reject this write. Reopen the file at each sample and "
                 "match run_id. Never move or edit the file during the run.",
                 "Read active_jobs and active phases (done, total or null). A positive total permits "
                 "percent. estimated_remaining_ns needs three advances and at least one second. "
                 "Compare last_progress_ns with elapsed_ns. A new heartbeat_unix_ns alone means "
                 "no additional work was confirmed. Expect at most one update per second plus start and end.",
                 "Check the report, exit_code and final state. A killed process may leave running. "
                 "A caught interrupt records interrupted and 130. A failed run carries its error code. "
                 "Only succeeded confirms delivery of a passing report. Even with exit 0, "
                 "forced and partial do not certify a pass.",
                 "Use --cache read-write --cache-dir ../validation-cache to populate an external cache and "
                 "a private digest in the user state directory. Use --cache read with the same directory to reuse it "
                 "without writing. Keep both directories private and outside the project and source checkout. "
                 "Extracted partial bundles bypass persistent reuse and reject --cache read-write. "
                 "A plan edit can reuse unchanged evidence file checks. Assessments run again when the plan "
                 "or a recorded subject changes. Changes to incoming or outgoing references invalidate affected entries. "
                 "Locks, external files and authorization are checked again. "
                 "Missing, untrusted or over-budget data triggers fresh checks. Inspect summary.validation_cache in JSON.",
                 "Try --jobs 4 for large projects. From 512 native JSON artifacts, workers can check JSON, "
                 "profile fields, schemas, relation fields, languages and Markdown text blocks. "
                 "They also prepare file and canonical hashes, manifest entries and review contexts. "
                 "Workers collect field references and hash relations. The main process resolves targets. "
                 "From 2,048 eligible relations, workers can compare review hashes. "
                 "Workers also prepare active language tags, parse independent Markdown plans, "
                 "evaluate independent SRX rules and check individual requirements for formal approval. "
                 "The main process checks language mixing, links and review bindings. "
                 "Evidence checks use a separate phase. Unconfirmed phases run serially. "
                 "Scope and diagnostics stay the same. "
                 "No recorded tests are executed."),
    "work": ("Keep the complete checkpoint and sealed inputs outside the project. Exit 8 supplies a next "
             "action. A resume may return another checkpoint. Preserve every result reference, byte count and hash. "
             "Use work export and work restore to move the sealed state.",),
}

READERS = {"artifact.show", "query", "trace", "why", "impact", "diff"}
READ_GUIDANCE = ("Reads bind the explicit inputs and check their currency before publishing the findings. "
                 "Soft resource targets govern execution steps. They preserve the selected scope. "
                 "If machine output breaks, exit 5 can leave a partial document on the pipe. "
                 "Repeat a read to obtain a complete current result.")

EXAMPLES = {
    "relation.status": ("specroad relation status --review-set REL-00000000000000000000000001 "
                        "--review-set REL-00000000000000000000000002 --format json",),
    "relation.review": ("specroad relation review --input review.json --actor-type human "
                        "--actor-id reviewer --request-id review-17 --format json",),
    "release.readiness": (
        "specroad release readiness SR-REL-00000000000000000000000000 --explain",
        "specroad release readiness SR-REL-00000000000000000000000000 --evaluation-inputs files.json "
        "--external-runs runs.json --explain --format json",
        "specroad release readiness SR-REL-00000000000000000000000000 --explain --format json",
        "specroad release readiness SR-REL-00000000000000000000000000 --preview-profile solo --format json",
        "specroad release readiness SR-REL-00000000000000000000000000 --preview-profile ai-assisted --format json",
        "specroad release readiness SR-REL-00000000000000000000000000 --preview-profile regulated --format json",
        "specroad release readiness SR-REL-00000000000000000000000000 --evaluation-inputs files.json "
        "--preview-profile regulated --format json",
    ),
    "code-ref.capture": ("specroad code-ref capture src/reader.py --project model --code-root checkout "
                         "--actor-type human --actor-id editor --dry-run --format json",),
    "code-ref.check": ("specroad code-ref check SR-CODE-00000000000000000000000001 "
                       "--project model --code-root checkout --format json",),
    "code-ref.refresh": ("specroad code-ref refresh SR-CODE-00000000000000000000000001 "
                         "--project model --code-root checkout --expected-revision 1 "
                         "--actor-type human --actor-id editor --dry-run --format json",),
    "validate": ("specroad validate --jobs 4 --strict --format json",
                 "specroad validate --project model --code-root checkout --strict --format json",
                 "specroad validate --jobs 6 --progress always --format json",
                 "specroad validate --quiet --status-file ../private/run.json --format json"),
    "proposal.change.add-batch": ("specroad proposal change add-batch SR-PROP-00000000000000000000000001 --input operations.json "
                                  "--expected-revision 1 --actor-type ai --actor-id author --request-id draft-ops-1 --dry-run",),
    "plan.context": ("specroad plan context --project model --step 15.C --code-root . --format json",
                     "specroad plan context --project model --step SR-PENTRY-00000000000000000000000002 --format json",
                     "specroad plan context --project model --step 15.C --plan SR-IPLAN-00000000000000000000000001 --format json"),
    "plan.progress": ("specroad plan progress SR-IPLAN-00000000000000000000000001 --summary --format json",
                      "specroad plan progress SR-PENTRY-00000000000000000000000002 --format json"),
    "render": ("specroad render --plan SR-IPLAN-00000000000000000000000001 --output plan.html",
               "specroad render --view specification --output-format html --no-branding"),
    "help": ("specroad --help", "specroad plan --help", "specroad version --format json"),
    "query": ("specroad query --project project --type requirement --owner team-a --limit 100 --format json",
              "specroad query --project project --filter filter.json --select /title --sort title:desc"),
    "diff": ("specroad diff --project project --against HEAD --format json",
             "specroad diff --project current --against before --against-kind local --format json"),
    "trace": ("specroad trace SR-REQ-00000000000000000000000001 --direction out --depth 3 --step-wall-ms 1 --metrics",),
}
