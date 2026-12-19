"""Native qualification adapter for the common guarded writer.

Normal ChangePlan adapters share this writer. Snapshot/bootstrap integration
is a separate adapter; qualification and file effects remain common.
There is no recovery or resume branch in this path.
"""
from types import SimpleNamespace
from ..storage.json_syntax import parse_json_object as parsed
from ..storage.resource_discovery import current_model_paths
from ..model.paths import CURRENT_JSON_CLASSES, PathClass
from ..validation import ModelDocument, validate_model, assess_validation
from ._target_materialization import materialize_target, validation_resources
from ._target_checks import _gates, _empty_target_gates
from .publication_check import _recheck_with_inputs, _same_request
from .publication_values import PublicationPreflight, PublicationAuthority
from .request_ids import AuthoringError
from .write_guard_values import WriteGuardError, require
from ._guarded_publication import _Inputs, _run as _publish


def _checkpoint(event):
    """Internal fault-injection boundary; never loaded from project data."""


def _run(inputs, held):
    return _publish(inputs, held, checkpoint=_checkpoint)


def publish_guarded_change(preflight, *, held_lock, authority, gates=(), jobs=1):
    """Publish a complete native checked change in the caller's actual lock."""
    require(type(preflight) is PublicationPreflight and type(authority) is PublicationAuthority,
            'native_write_inputs_required',exit_code=2)
    require(type(jobs) is int and jobs > 0, 'positive_worker_limit_required', exit_code=2)
    gates=tuple(gates);request=preflight.request;plan=request.plan;model=preflight._model
    _, originals = _recheck_with_inputs(preflight,request,held_lock=held_lock,
        transaction_id=held_lock.record.data['transaction_id'],authority=authority,gates=gates)
    sources = model.source_files
    document_paths = sources.keys() | {d.path for d in request.documents}
    before={**sources,**{d.path:d.content for d in preflight._package_files}}
    target={**before,**{d.path:d.content for d in request.documents}}
    for path in request.data.get('deleted_paths', []):
        target.pop(path)
    def inventory_check(expected):
        try:
            originals.verify()
        except AuthoringError as error:
            # The marker may already be durable. Do not promise a safe retry.
            raise WriteGuardError(error.reason, exit_code=error.exit_code) from error
        from ..model.configuration import ProjectConfiguration
        config=ProjectConfiguration(parsed(expected['specroad.json']))
        from ..model.paths import classify_path
        source=SimpleNamespace(boundary=held_lock._files.boundary,configuration=config,
                               classify=lambda p:classify_path(p,config))
        require(current_model_paths(source)==tuple(sorted(p for p in expected if source.classify(p) in (*CURRENT_JSON_CLASSES, PathClass.PLAN))),
                'write_inventory_changed',exit_code=6)
    def qualify(actual):
        documents=tuple(ModelDocument(p,actual[p]) for p in sorted(actual) if p in document_paths)
        result=materialize_target(model,documents,replace_plan_sources=True)
        require(result.manifest(result.artifacts,plan.data['base']['scope_descriptor']).sha256==request.data['target_root_sha256'],
                'write_target_root_changed',exit_code=6)
        registered,missing=_gates(gates,preflight._policy,plan,result)
        from .requirement_approval import approval_target_contexts
        report=_empty_target_gates(validate_model(result.documents,profile=result.profile,gates=registered,
                resources=validation_resources(result), plan_sources=result.plan_sources,
                approval_contexts=approval_target_contexts(gates,result.documents,result)),registered,result.profile)
        assessment=assess_validation(report,fail_on=result.configuration.data['validation_policy'].get('fail_on','error'),
                                    strict=preflight._strict,documents=result.validation_documents)
        require(not missing and report.complete and assessment.passed,'write_target_invalid',exit_code=3)
        detached=request.detached();allowed=authority.check(detached);_same_request(detached,request)
        require(type(allowed) is bool and allowed,'write_authority_denied',exit_code=7)
        return report.data
    inputs=_Inputs(plan,model.binding.project_id,request.data['authoring_binding']['command_id'],before,target,inventory_check,qualify,tree_jobs=jobs)
    try:
        return _run(inputs,held_lock)
    except OSError as error:
        raise WriteGuardError('publication_io_failure', exit_code=5) from error
