# Contributing a review

This directory is an extensible review system, independent of SpecRoad's
runtime. The first module is the language corpus. Future acceptance tasks
use the same form, result format and summary command, with their own data.
No external JavaScript, framework, server, account or Python package is needed.
Python 3.10 or later is needed to validate results and regenerate the summary.

## Clone, review, contribute

1. Clone the repository. Open `reviews/index.html` locally in a modern browser.
   In its module picker, select `reviews/modules/language-corpus.json`.
   The explicit file picker works offline; there is no fetch or upload.
2. Enter your name and email. These will be public in the result JSON and Git
   history; the form requires your explicit publication consent. Use an address
   you are willing to publish. Identities are self-declared, not authenticated.
3. Select a section and read each original and its criteria. Confirm only what
   you personally checked. Leave other items unreviewed. For a correction or
   rejection, give a concrete reason; an optional replacement is only a proposal.
   Confirm your competence for each section you submit. The source/permission
   item requires an authorized decision with a concrete evidence note.
4. Export your reviewed points as a compact JSON download. Partial reviews and
   multiple reviewers are supported. Keep the file; closing the page discards
   unsaved work. The form can import your own earlier export for continuation.
5. Place the download at `reviews/results/<module-id>/<review-id>.json`, creating
   the module directory if necessary. Use the UUID filename from the download.
   Keep existing contributions. Each contribution is its own small JSON file.
6. From the repository root, run:

   ```sh
   python3 reviews/manage.py validate
   python3 reviews/manage.py summary
   ```

   `validate` reads only. `summary` validates every module and result before
   atomically replacing `reviews/README.md`. Invalid input leaves the previous
   summary intact; neither command changes module data or review results.
7. Review your Git diff, commit the result and regenerated `reviews/README.md`,
   and submit a pull request (or push if you have repository permission).
   Anyone can review a clone; write permission on the upstream is still needed
   to merge a contribution. Concurrent summary changes are resolved by keeping
   both result files and regenerating the summary, not by dropping a review.

The form downloads a file; it does not silently write into a clone. It never
approves all items automatically. Source JSON, not generated HTML or Markdown,
is authoritative. Do not put private credentials, machine configuration or
session identifiers in notes or attachments.

## What the overview means

`accepted` means at least `minimum_reviewers` distinct email identities have
affirmed that exact item and there is no unresolved correction or rejection.
Repeated submissions from the same case-insensitive email count as one
reviewer, but their individual records remain visible. A pending item has no
sufficient affirmative coverage; `changes_requested` means an objection exists.
The maintainers check contributor identity and authority during contribution
review; JSON cannot prove that someone is a language expert or project owner.

The digest binds the original item, its metadata, criteria, module purpose,
provenance, section attestation and reviewer minimum. A change to any bound
content makes older decisions stale. Changing another item does not discard
an unchanged item's valid reviews. The whole-module digest is retained as
provenance; current item bindings decide validity. Stale decisions stay in
history and are listed, but never counted. Correct the module through a
separate reviewed change and obtain fresh reviews of the changed binding.

Review coverage alone never sets a release or adapter success flag. The language module contains 225 AI-authored texts and a separate provenance/permission item.
The German personal originals, subsequent linguistic contributions and their text bindings are retained.
T.10's actual language, negative-case, runtime and resource gates remain due.

## Language decisions for T.10

Personal contributions continue to use format 1. Two narrowly scoped format-2
records are accepted under `results/language-corpus/`. Both carry their own
UUID, UTC recording time, whole-module hash and bound individual decisions.
Neither uses a personal e-mail address or a personal declaration.

- An `ai_language` record names the model and the `original_text_without_detector`
  method. Each decision names the observed language, quotes the exact reviewed
  text and explains a concrete finding. Revised text is reviewed again under
  its new item hash. A result from the detector under test cannot serve as the
  linguistic assessment. One model contributes one approval per item.
- An `owner_authorization` record documents the actual project owner's statement,
  role and license. Its only decision concerns `provenance-approval`. Its corpus
  digest covers the sorted IDs, language labels, partitions and UTF-8 text
  hashes. A change to this inventory invalidates its rights coverage.
- Active objections affect coverage across both linguistic reviewer kinds.
  Supersession stays within the same reviewer identity and exact item binding.
  Historical reports and unchanged personal reviews retain their bindings.

The [MIT notice](../../../reviews/licenses/language-corpus-MIT.txt) applies to the corpus texts
covered by the owner's decision. Keep this notice with copies of those texts.
The desktop form continues to create personal contributions. Model decisions
are recorded from an actual reading and validated with `manage.py validate`.

## Evaluating the frozen edition

The committed edition and its pre-evaluation SHA-256 live under
`verification/fixtures/language_corpus_t10.*`. In an authorized Apply gate,
`tools/t10_corpus.py --python <offline-python> --distribution <verified-site> --output <new-directory>`
uses the shipped language worker and its default settings. The evidence directory
contains one original request and worker response per language and an
`outcome.json` with the long and short partitions reported separately.
A later invocation uses a fresh directory. An error or missed target remains a
recorded result on the same corpus. Product release has additional gates.

## Adding another module

Add one compact UTF-8 JSON file to `reviews/modules/<id>.json`. Modules are
passive data: no executable plugin, HTML, expressions, network references or
renderer-specific code. No change to the common UI or evaluator is required.
Use stable IDs; add criteria in data, and use `required_note` for evidence that
cannot be conveyed by a checkbox. A minimal complete example:

```json
{"format_version":1,"id":"example-acceptance","title":"Example acceptance","purpose":"Review the specified deliverable.","source":{"kind":"project","reference":"a recorded version or hash","note":"Describe origin and current limitations."},"minimum_reviewers":1,"criteria":["Check the supplied evidence."],"sections":[{"id":"part","title":"First part","attestation":"I am competent to review these points."}],"items":[{"id":"case-1","section":"part","title":"First check","text":"The exact subject under review.","criteria":[],"required_note":true,"metadata":{"evidence":"reference or hash"}}]}
```

Module IDs use lowercase ASCII letters, digits and hyphens, start with a letter
and have at most 64 characters. Other IDs use ASCII letters, digits, dot,
underscore and hyphen, start with a letter/digit and have at most 80 characters.
Objects have exactly the illustrated fields; metadata is a flat map of strings.
Sections and items have unique IDs and every section contains an item. Criteria
and attestation text form part of each affected review binding.

Format version 1 limits a file to 2 MiB, a module to 5,000 items/100 sections,
the repository to 100 modules/10,000 result files, and a reviewer minimum to
1–100. Ordinary text is at most 8,000 Unicode codepoints; titles/names 160,
email 254 and metadata values 2,000. Inputs must be regular unlinked files
under regular directories. Unknown fields, duplicate JSON keys, invalid
Unicode, non-finite numbers and malformed evidence are rejected.

Results carry `format_version`, a canonical UUID `id`, `module_id`,
`module_sha256`, `reviewer` (`name`, `email`), UTC `created_at`
(`YYYY-MM-DDTHH:MM:SSZ`), explicit boolean `publication_consent` and
`personal_review`, section IDs in `attestations`, and nonempty `decisions`.
Each decision has `item_id`, `item_sha256`, `verdict` (`accept`, `correct`,
`reject`), `note` and `proposed_text`. A nonacceptance needs a reason; a proposed
replacement is permitted only with `correct`. `required_note` applies even to
an acceptance. One result cannot contain the same item twice.

Digests are SHA-256 over UTF-8 JSON with sorted ASCII field names, no added
whitespace, original Unicode and only schema-defined integer values (no floats).
`item_binding` documents the exact closed digest projection. A case's literal
text hash, where present, is separate from its full review binding. A review
never changes the original or counts as permission to apply its proposed text.

Module authors should separate real judgments from machine-checkable claims.
The repository's Apply tests cover JSON contracts, evidence aggregation and
file effects. They do not review language quality or test UI/Markdown layout.

## Correcting your own earlier decision

Import your own saved JSON in the form, recheck the relevant points, and export
again with the same email. Keep both JSON files in the repository. The new
record uses a fresh UUID and later UTC timestamp. Its optional `supersedes`
array names the earlier record for that same item and exact item digest.
The overview retains both records and marks superseded decisions. Only current
unsuperseded decisions count. A new rejection may withdraw an earlier approval.

Only the same email may supersede a decision. Missing targets, self-references,
different item hashes, duplicate links and nonadvancing timestamps are errors.
An objection from another reviewer remains open. Explicit supersession handles
reassessment of unchanged content; changed content needs a fresh binding and
makes the old decision stale. The form omits stale points on import and reports
how many were omitted. It never deletes their stored original record. Keep each
export that a later export refers to; otherwise validation rejects the missing
predecessor. For manual JSON authors, `supersedes` is optional and defaults to an
empty list (at most 100 canonical UUIDs).

Total module/result input is limited to 64 MiB. These limits protect the local
reader; they are not evidence that a review was performed. Work in a trusted
clone and review contributions before running its Python code.

The module records the provenance and limitations at initial preparation. Current
review progress comes only from result files; do not edit a module title, source
note or criteria merely to update progress, since these are bound review inputs.
