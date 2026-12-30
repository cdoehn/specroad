# SpecRoad 1.2.2 · PatchHarbor 2.0.6

```yaml
plan: SR122
base_commit: 9715e2473bd68ea531fb5334bfa659a9471b0c30
base_tree: fa9027d2e573172995c596f80f49f2157aff7747
target_release: "1.2.2"
confirmed: 0
planned: 1
next: SR122-01
```

## SR122-01 · Update the pinned transport

Ship the runtime and its public API consumer together. The previous reader
does not exist in the new runtime. The binding in
[Appendix W](../../specification/SpecRoad_Specification.md) applies to both
ends of an exchange. Preserve the v1 envelope, native project schemas,
historical evidence, explicit authorization and offline boundaries.

### Acceptance

- Verify the upstream PYZ, manifest, content ID, source commit and MIT license.
  Bind the same bytes in the wheel, portable downloads, offline distribution,
  chatbot ZIP and Ubuntu packages.
- Use the public reference reader for all five layers. Exercise clean and
  dirty repositories, a subproject, an offline sandbox, proposal return,
  guarded draft receipt and read-only replay with a real Execute Result.
- Reject foreign versions, missing capabilities, changed Task helpers,
  swapped State and Result bundles, altered hashes and stale targets.
  Keep draft completion, execution, publication and attempt recording distinct.
- Update the CLI, operator and integration guides and the active evidence
  catalog. Keep existing test numbers and append the new cases.

Select all behavior tests in the [development gate](../Testing.md).
Record success only after the run for this exact commit has passed. Full
release matrix results and published artifacts require separate evidence.
