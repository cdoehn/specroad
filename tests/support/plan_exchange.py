"""Independent Markdown inputs and small complete native exchange models."""
from hashlib import sha256
from specroad.changes import TargetModel
from specroad.validation import ModelDocument
from specroad.model.paths import artifact_path
from specroad.storage.plan_markdown import parse_plan
from specroad.exchange.plan_mapping import plan_exchange_mapping
from specroad.exchange.reqif import ReqIFLimits
from specroad.exchange.plan_codec import encode_plan_exchange
from support.model import configuration_value
from support.plan_sources import small_source, PLAN, ENTRY
from support.targets import model, ACTOR, TIME, SCOPE, POLICY


def limits():
    # This bound counts the sum of expanded XML names, including namespaces.
    # Keep a finite explicit budget for the complete carrier wrapper.
    return ReqIFLimits(1000000, 32, 1000, 1000000, 20, 128, 128000)


def source(**options):
    raw, _, _ = small_source(description='Original <!-- keep -->\n\n',
        entry_body='```python\nprint("not executed")\n```\n', **options)
    return parse_plan(raw, path=artifact_path('implementation_plan', PLAN, 'SR'))


def supplied(sources=(), *, format='ndjson', qualified=False):
    mapping = plan_exchange_mapping(format)
    b = model([], config=configuration_value(schema_version='0.3.0'),
        resource_files=(ModelDocument('mappings/plan-exchange.json', mapping.source_bytes),))
    if qualified:
        # The whole-project validator requires a real primary document and
        # language registry. Export-only inputs keep their smaller inventory.
        from specroad.model.canonical import canonical_json_bytes as jcs
        from specroad.profiles import compose_profiles
        from specroad.storage.language_registry import registry_binding
        from support.languages import small_restore_registry
        from support.records import record_value
        registry = small_restore_registry()
        config = configuration_value(schema_version='0.3.0', language_registry=registry_binding(registry))
        document = record_value('document')
        profile = compose_profiles(b.profile_resources, core_key=b.profile.profile_chain[0],
                                   language_registry=registry)
        return TargetModel(jcs(config), b.binding, (ModelDocument(
            artifact_path('document', document['id'], 'SR'), jcs(document)),), profile=profile,
            resource_files=(*b.resource_files, ModelDocument(registry_binding(registry)['path'],
                registry.source_bytes)), plan_sources=sources)
    return TargetModel(b.configuration_bytes, b.binding, b.documents, profile=b.profile,
        resource_files=b.resource_files, plan_sources=sources)


def inputs(sources, *, format='ndjson', expected=None, **options):
    mapping = plan_exchange_mapping(format)
    raw = encode_plan_exchange(sources, output_format=format, reqif_limits=limits() if format=='reqif' else None)
    result = dict(input_bytes=raw, input_format=format, expected_input_sha256=sha256(raw).hexdigest(),
        mapping_resources=[mapping], mapping_key=mapping.key, mapping_sha256=mapping.sha256,
        expected_sources=expected if expected is not None else {s.path:None for s in sources},
        strategy='update', change_plan_id='plan-import-test', request_id='plan-import-test', actor=ACTOR,
        planned_at=TIME, scope_descriptor=SCOPE, metadata_policy_version='change-metadata-v1', policy=POLICY,
        reqif_limits=limits() if format=='reqif' else None)
    result.update(options)
    return result


def qualified_inputs(model, sources, *, native_sources=None, transaction_id=None, **options):
    """Explicit host services for a complete target, never an unconditional gate.

    First obtain passive candidate bytes; missing services keep that observation
    invalid. Fold those bytes natively, then bind actual whole-project validators
    to the target. Live writer cases use the production publication gate factory,
    including original history reobservation at every publication boundary.
    """
    from specroad.changes import ChangePlan
    from specroad.changes._saved_plan_fold import fold_saved_plan
    from specroad.exchange.plan_import import prepare_plan_import
    from specroad.model.canonical import canonical_json_bytes as jcs
    from specroad.validation import ModelGate
    from specroad.validation.values import HOOK_NAMES
    from specroad.qualification.project import validate_project
    args = inputs(sources, **options)
    preview = prepare_plan_import(model, **args)
    plan = ChangePlan(jcs(preview.data['change_plan']))
    folded, _, _ = fold_saved_plan(plan, model,
        observed_base_root=plan.data['base']['model_root_sha256'],
        observed_scope=plan.data['base']['scope_descriptor'])
    target = getattr(folded, 'target_model', model)
    if native_sources is not None:
        from specroad.authoring.native_qualification import publication_gates
        args['gates'] = publication_gates(native_sources, target,
            transaction_id=transaction_id, request_id=args['request_id'])
        return args

    expected = {v['id']:v for v in target.artifacts}
    documents = {d.path:d.content for d in target.documents}
    def dependencies(context):
        return context.dependency_result({i:list(context.all_ids) for i in context.subjects})
    def check(context):
        assert {i:context.artifact(i) for i in context.all_ids} == expected
        assert {d.path:d.content for d in context.documents} == documents
        validate_project(target.source_files)
        return context.result()
    args['gates'] = tuple(ModelGate(identity, 'synthetic-native-plan-target-v1',
        dependencies, check, target._sources_sha256) for identity in (
            *(n for n in HOOK_NAMES if n not in ('profile_lint', 'language_policy')),
            'extension:plan-authoring', 'extension:target-resources'))
    return args
