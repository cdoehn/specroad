"""Production gates for a compiled authoring target, using native specialists."""
from ..validation import ModelGate
from ..validation.values import HOOK_NAMES
from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from ..qualification.project import _validated_project, validate_project
from ..qualification.services import native_services


def validate_batch(files, model, services, jobs):
    """Run the same whole-project validators on the original or proposed bytes."""
    from ..validation._local_checks import local_checks
    with local_checks(jobs, model, authoring=True):
        return _validated_project(files, services, None, jobs)


def _shareable(model, artifacts):
    # These inputs can require additional live approvals, task evidence or
    # original proposal contexts. Keep the full path at each gate for them.
    return (model.legacy_manifest is None and not model.force_provenance
            and all(a['artifact_type'] not in ('proposal', 'baseline')
                    and not (a['artifact_type'] == 'requirement' and a.get('maturity') == 'approved')
                    and not (a['artifact_type'] == 'task' and a.get('implementation_status') == 'implemented')
                    for a in artifacts))


def publication_gates(sources, target, *, services=None, transaction_id=None, request_id=None,
                      batch_jobs=None):
    services = native_services(services)
    expected = {v['id']: v for v in target.artifacts}
    files = {**target.source_files, **{p: sources.snapshot.raw[p] for p in sources.packages}}
    share = (batch_jobs is not None and _shareable(target, expected.values())
             and all(type(p) is str and type(raw) is bytes for p, raw in files.items()))
    if share:
        from ..changes._batch_work import bind_target
        bind_target(files)
    observed = None
    normalized_configuration = None
    if target.configuration_bytes != sources.model.configuration_bytes:
        from ..model.representation import normal_json_bytes
        normalized_configuration = normal_json_bytes(sources.model.configuration_bytes)
        if target.configuration_bytes != normalized_configuration:
            raise ModelError('authoring_configuration_normalization_unbound')
    def dependencies(context):
        return context.all_model_dependencies()
    def check(context):
        nonlocal observed
        # _GateSources builds a fresh tuple of immutable (ID, bytes) pairs for
        # every validation. Its identity is shared only inside that pass.
        prior = observed if observed is not None and context._records is observed[0] else None
        observed = None
        if ((prior is None and {i: context.artifact(i) for i in context.all_ids} != expected)
                or {d.path: d.content for d in context.documents} !=
                   {d.path: d.content for d in target.documents}):
            raise ModelError('authoring_target_binding_changed')
        sources.verify_history(transaction_id=transaction_id, request_id=request_id,
            normalized_configuration=normalized_configuration, new_archives={p:b for p,b in target.source_files.items() if p.startswith('archive/objects/') and p not in sources.archives})
        if batch_jobs is None:
            validate_project(files, services=services)
        elif prior is not None:
            from ..qualification.specialists import check_external_records
            _, model, records = prior
            check_external_records(model, services, records)
            observed = prior
        else:
            model, _, records = validate_batch(files, target, services, batch_jobs)
            if share and context._records and model.legacy_manifest is None and not model.force_provenance:
                # Keep only verified native inputs. Never share a provider
                # response, failed validation, gate result or writer approval.
                observed = (context._records, model, records)
        return context.result()
    return tuple(ModelGate(name, 'native-authoring-project-v1', dependencies, check,
        canonical_json_sha256({'before': sources.model._sources_sha256,
                              'after': target._sources_sha256})) for name in (
        *(n for n in HOOK_NAMES if n not in ('profile_lint', 'language_policy')),
        'extension:plan-authoring', 'extension:target-resources'))
