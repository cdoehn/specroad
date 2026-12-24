# SpecRoad 1.2.1 · Repository layout and verification inputs

Maintainers and coding agents should be able to find a contract, inspect its
tests and reproduce an earlier decision in a complete checkout. This patch
release changes the repository and development tools. Existing user projects,
CLI contracts and exported formats keep their versions.

```yaml
plan: SR121
base_commit: 9981446ed68de41203d58566aa1683c18a79e57c
base_tree: 6b99104784af9e21f3a4490f4d81e0ccb5d224a9
target_release: "1.2.1"
confirmed: 9
planned: 9
next: null
```

Follow [the phase rules](../Plan_Workflow.md) and [the direct GitHub workflow](../Testing.md).
Work in the order below. Each phase has its own commit and test selection.
Record the successful development run and its exact commit before advancing.
Preserve existing case identities, mandatory selections, offline inputs,
source bindings, licensing evidence and published Git history.

## SR121-01 · Find the right input

- **W · English paths.** Switch the three current documents and 155 historical
  files together with the live links and [path map](../archive/Path_Map.md).
  Preserve archived bytes, reference snapshots and operator attestations.
  Resolve old and new names for catalog collection, resource gates, review
  preparation and historical protocol readers. Reject ambiguous generations
  and linked inputs. Keep the scope of each historical package closed.
  Point agents to the operator manual, specification, phase plan and current
  test policy. Verify moves and relative links statically.
  [Confirmed on dev](../archive/history/2026-12-23-SR121-01.W.md).
- **R · Navigation and review.** Generate a machine-readable index on demand
  for commands, options, requirements, manifests and test files by topic.
  Bind locations to content and support multiple topics per test. Identify
  the providers and representative tests of the 28 referenced fixtures
  missing definitions. Preserve all registrations. In the development
  workflow group a binding change only after verifying both specification
  digests and every other byte. Keep all differences inspectable.
  [Confirmed on dev](../archive/history/2026-12-23-SR121-01.R.md).
- **C · Distribution inputs.** Centralize the five offline language package
  inputs under `tools/distribution_assets/language_wheels/`. Preserve exact
  bytes and every interpreter, license and reconstruction check. Keep large
  release inputs out of synthetic test projects.
  [Confirmed on dev](../archive/history/2026-12-23-SR121-01.C.md).

## SR121-02 · Preserve frozen evidence in less space

- **W · Immutable observations.** Pin all 816 relative paths, lengths and
  digests from 17 observed sets. Store the original files in a reproducible
  TAR.XZ and read them without filesystem extraction. Bound decompression,
  reject incomplete, duplicate, foreign, linked or altered entries and
  run the existing receipt and measurement checks across every set.
  [Confirmed on dev](../archive/history/2026-12-23-SR121-02.W.md).
- **R · Frozen timing data.** Read and write the frozen JSON baseline through
  bounded XZ storage. Preserve the digest of the original JSON, historical
  input support, stale and invalid input handling and the distinction between
  observations and scheduling estimates. Exercise corruption and incomplete
  inputs with small fixtures. Compare every restored byte to the source.
  [Confirmed on dev](../archive/history/2026-12-24-SR121-02.R.md).
- **C · Shared storage rules.** Consolidate bounded reads and immutable
  identity checks. Leave mutable runtime estimates and the append-only
  register readable. Report actual tracked sizes and restored identities.
  [Confirmed on dev](../archive/history/2026-12-24-SR121-02.C.md).

## SR121-03 · Compact the internal verification catalog

- **W · Versioned reader.** Define the shared specification binding and
  zero-based stable test numbers in [the specification](../../specification/SpecRoad_Specification.md)
  and its active verification contracts. Bind the exact register prefix
  including its length, identity and order. Permit later appends. Keep
  historical v1 support. Provide a readable expansion for reviewers.
  [Confirmed on dev](../archive/history/2026-12-24-SR121-03.W.md).
- **R · Migrate and prove equivalence.** Convert all 790 cases only after
  proving a lossless expansion, with all test IDs in order, oracles and
  case metadata intact. Reject invalid numbers, reordered, foreign or
  incomplete registries and stale bindings. Verify the complete selection,
  semantic case identities and raw storage integrity independently. Retain
  the original format if equivalence cannot be shown.
  [Confirmed on dev](../archive/history/2026-12-24-SR121-03.R.md).
- **C · Consolidate callers.** Route verification, navigation, packaging and
  review through the same validated representation. Remove duplicate decoding
  and record the actual size change against the initial tree.
  [Confirmed on dev](../archive/history/2026-12-24-SR121-03.C.md).

## Release gate

Prepare version 1.2.1 and the operator documentation after the phase gates.
Verify the automatic push workflow and then the full test matrix on `dev`.
Fast-forward `main` to the same commit and run the complete matrix there.
Each matrix must pass on CPython 3.10 through 3.14 with complete artifacts.
Only then tag that commit. Check the draft, packages, sources, notices and
checksums before publication. Verify the signed Ubuntu repository and Pages
after publication. A failing gate keeps the next step open.
