# Frozen before persistent reuse. Only package imports were redirected.
"""One shared read-only pipeline for CLI/planner/adapter integrations.

Loading, resource inventory and trusted service registration belong to callers.
An unavailable required service is not a successful stub or publication approval.
"""
from __future__ import annotations

from functools import cache
from itertools import chain

from specroad.model.canonical import canonical_json_bytes, canonical_json_sha256
from specroad.graph.plan_sources import own_sources, records as plan_records, check_references
from specroad.model.errors import ModelError
from specroad.profiles.fields import observe_profile_fields
from specroad.profiles.composition_values import EffectiveProfile
from specroad.storage.json_syntax import parse_json_object
from specroad.graph.relations import SourceRelations
from specroad.graph.references import RelationReferences
from specroad.graph.indices import RelationIndex
from specroad.graph.hierarchies import validate_hierarchies
from specroad.graph.symmetry import require_canonical_relations
from specroad.graph.relation_obligations import RelationObligations
from specroad.validation.values import (
    VALIDATION_VERSION, HOOK_NAMES, ModelDocument, ModelGate, GateContext,
    GateDependencies, GateResult, ValidationReport, _sequence, _ids, _diagnostics,
    _document_bindings, _GateSources,
)
from specroad.validation._model_checks import _issue, _applies, _reference_issues, check_document
from specroad.validation._local_checks import matching
from specroad.validation.dependency_scope import DependencyScope
from specroad.validation.approval_values import ApprovalContext
from specroad.validation.resources import ValidationResources
from specroad.validation._document_roles import _document_roles
from specroad.validation.production import production_gates, formal_findings, profile_applies


def _structural_inputs(documents, plan_sources, projected_records, legacy_records):
    """Serial reference path and ordered replay for any unconfirmed parallel pass."""
    records = []
    parsed, errors = [], []
    for document in documents:
        try:
            parsed.append((document, parse_json_object(document.content, path=document.path)))
        except ModelError as error:
            errors.append(_issue(error))
    for source in plan_sources:
        for projection in source.projections:
            parsed.append((ModelDocument(source.path, canonical_json_bytes(projection.data)), projection.data))
    parsed.sort(key=lambda pair: (pair[0].path, pair[1].get('id', '')))
    schema_errors = []
    for document, data in parsed:
        try:
            if document.path in legacy_records:
                records.append(legacy_records[document.path])
                continue
            kind = data.get("artifact_type")
            if kind in ('implementation_plan', 'plan_entry') and data.get('id') in projected_records:
                records.append(projected_records[data['id']])
                continue
            records.append(check_document(document, data))
        except ModelError as error:
            identity = data.get("id") if type(data.get("id")) is str else None
            schema_errors.append(_issue(error, identity, document.path))
    identified = [{"path": d.path, "artifact_id": v["id"]} for d, v in parsed
                  if type(v.get("id")) is str and v["id"]]
    return identified, records, errors, schema_errors


def _gate_subjects(sources, names, applies):
    """Classify each ordered source once, including hooks without a provider."""
    groups = {name: [] for name in names if not name.startswith("extension:")}
    for record in sources.records:
        value = record.data
        for name, ids in groups.items():
            if applies(name, value):
                ids.append(record.identity.id)
    # All extensions cover every ID (including legacy originals). Share that tuple.
    return {name: tuple(groups[name]) if name in groups else sources.ids for name in names}


def validate_model(documents, *, profile=None, selected_ids=None, gates=(), resources=None,
                   configuration_id=None, document_role_scope=None, currentness=None, partial=None,
                   approval_contexts=(), legacy=None, plan_sources=(), allow_empty_selection=False):
    """Validate all loaded documents, or a conservatively expanded selection.

    Parsing/schema/reference checks inspect the ENTIRE supplied model, even for
    a selection: an unreadable outside source cannot silently hide an incoming
    dependency. Semantic checks use its dependency-expanded connected component.
    File inventory, actual prior lifecycle states and semantic service data must
    come from their trusted providers. Nothing is read, changed or downloaded.

    document_role_scope='full_project' additionally checks the global primary
    role across all supplied documents, even outside a selected component.
    This explicit contract does not attest on-disk inventory or provide the
    remaining document_model service. Ordinary loaded-model calls retain their
    narrower contract. There is no partial/legacy fallback; combining this
    contract with a configuration selection is refused.
    """
    if document_role_scope is not None and (
            type(document_role_scope) is not str or document_role_scope != 'full_project'):
        raise ModelError('validation_document_role_scope_invalid')
    if document_role_scope is not None and configuration_id is not None:
        raise ModelError('validation_full_project_document_scope_required')
    documents = _sequence(documents, "validation_documents_required")
    if any(type(d) is not ModelDocument for d in documents):
        raise ModelError("validation_document_required")
    if len({d.path for d in documents}) != len(documents):
        raise ModelError("duplicate_validation_source")
    documents = tuple(sorted(documents, key=lambda d: d.path))
    plan_sources = own_sources(plan_sources)
    projected_records = {r.identity.id: r for r in plan_records(plan_sources)}
    physical_documents = tuple(sorted((*documents, *(ModelDocument(s.path, s.source_bytes)
        for s in plan_sources)), key=lambda d: d.path))
    if len({d.path for d in physical_documents}) != len(physical_documents):
        raise ModelError('duplicate_validation_source')
    if plan_sources and currentness is not None:
        raise ModelError('plan_validation_complete_project_required')
    legacy_records = {}
    if legacy is not None:
        from specroad.validation._legacy_inputs import qualified_legacy_records
        legacy_records = qualified_legacy_records(legacy, documents)
    legacy_ids = {r.identity.id for r in legacy_records.values()}
    if legacy is not None and (partial is not None or currentness is not None
                              or configuration_id is not None or selected_ids is not None):
        raise ModelError('validation_legacy_full_scope_required')
    approval_contexts = _sequence(approval_contexts, 'approval_contexts_required')
    if any(type(c) is not ApprovalContext for c in approval_contexts):
        raise ModelError('approval_context_required')
    if len({c.requirement_id for c in approval_contexts}) != len(approval_contexts):
        raise ModelError('approval_duplicate_context')
    if partial is not None:
        from specroad.bundles._partial_read import PartialReadSnapshot
        if type(partial) is not PartialReadSnapshot or document_role_scope is not None:
            raise ModelError('validation_partial_observation_required')
        partial.require_records((*tuple(SourceRelations(d.content, path=d.path) for d in documents),
                                 *projected_records.values()))
        if {s.path: s.source_bytes for s in plan_sources} != {
                s.path: s.source_bytes for s in partial.payload_model.plan_sources}:
            raise ModelError('partial_plan_sources_mismatch')
        partial.verify_current()
    configuration = None
    if configuration_id is not None:
        from specroad.configurations.values import resolve_configuration
        from specroad.configurations.evaluation import ConfigurationEvaluationError
        try:
            configuration = (resolve_configuration(
                (*tuple(SourceRelations(d.content, path=d.path) for d in documents),
                 *projected_records.values()), configuration_id)
                if partial is None else partial.configuration_selection(configuration_id))
        except ModelError as error:
            raise ConfigurationEvaluationError(error) from error
    if profile is not None and type(profile) is not EffectiveProfile:
        raise ModelError("validation_effective_profile_required")
    selected = None if selected_ids is None else _ids(selected_ids)
    if type(allow_empty_selection) is not bool:
        raise ModelError("validation_empty_selection_policy_invalid")
    if selected == () and not allow_empty_selection:
        raise ModelError("empty_validation_selection")
    gates = _sequence(gates, "validation_gates_required")
    if any(type(g) is not ModelGate for g in gates):
        raise ModelError("validation_gate_required")
    gate_index = {g.gate_id: g for g in gates}
    if len(gate_index) != len(gates):
        raise ModelError("duplicate_validation_gate")
    prepared = None
    if resources is not None:
        if type(resources) is not ValidationResources:
            raise ModelError("validation_resources_required")
        resources = resources.snapshot()
        profile = resources.checked_profile(profile)
        if legacy is None and partial is None:
            prepared = matching(documents, profile, resources)
        builtins = production_gates(resources, profile)
        if any(g.gate_id in gate_index for g in builtins):
            raise ModelError("validation_builtin_gate_override")
        gates += builtins
        gate_index.update((g.gate_id, g) for g in builtins)
    observed = None
    if currentness is not None:
        from specroad.verification.currentness_input import checked_currentness_records
        observed = checked_currentness_records(currentness,
            tuple(SourceRelations(d.content, path=d.path) for d in documents),
            None if resources is None else resources.configuration, configuration_id)
    bindings = (_document_bindings(physical_documents) if prepared is None
                else prepared.bindings(physical_documents))
    basis = canonical_json_sha256({"version": VALIDATION_VERSION,
        **({'partial_observation_sha256': partial.observation_sha256} if partial is not None else {}),
        **({'currentness_sha256': observed['sha256']} if observed is not None else {}),
        **({"legacy_manifest_sha256": legacy.sha256} if legacy is not None else {}),
        **({"document_role_scope": document_role_scope} if document_role_scope is not None else {}),
        **({"resources_sha256": resources.sha256} if resources is not None else {}),
        **({'selected_configuration': configuration.binding} if configuration is not None else {}),
        "documents": bindings,
        "selection": None if selected is None else list(selected),
        "profile": profile.binding() if profile is not None else None,
        "gates": [{"id": g.gate_id, "version": g.version, "resources_sha256": g.resources_sha256}
                  for g in sorted(gates, key=lambda g:g.gate_id)]})
    stages, checked = [], ()

    @cache
    def profile_data():
        # This detached copy belongs to this validation call and its built-in readers.
        return profile.data

    def applies(name, value):
        if value["id"] in legacy_ids and not name.startswith("extension:"):
            return False
        if name == "profile_lint":
            if profile is None:
                return False
            if resources is None:
                return bool(profile_data()["merge"]["lint_rules"])
            return profile_applies(profile_data(), value)
        return _applies(name, value)

    def stage(name, diagnostics=(), status=None, ids=()):
        diagnostics = list(diagnostics)
        if status is None:
            status = "failed" if any(d.get("severity", "error") == "error" for d in diagnostics) else "passed"
        stages.append({"stage": name, "status": status, "checked_ids": list(ids), "diagnostics": diagnostics})

    def report():
        if partial is not None:
            partial.verify_current()
        failed = any(s["status"] == "failed" for s in stages)
        complete = all(s["status"] in ("passed", "failed", "not_applicable") for s in stages)
        return ValidationReport._create({"format_version": VALIDATION_VERSION,
            **({'currentness': observed} if observed is not None else {}),
            **({"legacy_manifest_sha256": legacy.sha256, "legacy_original_ids": sorted(legacy_ids),
                 "legacy_current_evidence": False} if legacy is not None else {}),
            **({"document_role_scope": document_role_scope} if document_role_scope is not None else {}),
            **({'selected_configuration': configuration.binding} if configuration is not None else {}),
            "input_sha256": basis, "validation_scope": ("partial_bundle_artifacts" if partial is not None else
                "loaded_model" if selected is None else "dependency_expanded_loaded_scope"),
            "source_count": len(physical_documents), "structural_scope": "all_supplied_documents",
            "source_bindings": bindings if prepared is not None else _document_bindings(physical_documents),
            **({'plan_sources': [{'path': s.path, 'sha256': s.file_sha256,
                'projections': [{'id': p.data['id'], 'sha256': p.sha256} for p in s.projections]}
                for s in plan_sources]} if plan_sources else {}),
            "identified_ids": sorted({item["artifact_id"] for item in identified}),
            "identified_sources": identified,
            "requested_ids": None if selected is None else list(selected), "checked_ids": list(checked),
            "stages": stages, "checks_complete": complete,
            "model_valid": False if failed else True if complete else None,
            "approval_granted": False, "write_authorized": False,
            "project_files_verified": False, "atomic_snapshot": False})

    if prepared is None:
        identified, records, errors, schema_errors = _structural_inputs(
            documents, plan_sources, projected_records, legacy_records)
    else:
        # Keep the native source records from this invocation. Plan edges
        # and projections still come from the original Markdown carrier.
        records = sorted((*prepared.records, *projected_records.values()),
                         key=lambda r: (r.path, r.identity.id))
        identified = [{"path": r.path, "artifact_id": r.identity.id} for r in records]
        errors, schema_errors = [], []
    stage("parsing", errors)
    stage("schema_types_identity_fields", schema_errors,
          status="failed" if schema_errors else "blocked" if errors else "passed",
          ids=tuple(r.identity.id for r in records))
    if errors or schema_errors:
        stage("model_dependencies", status="blocked")
        return report()
    records = tuple(sorted(records, key=lambda r: r.identity.id))
    if legacy is not None:
        stage("qualified_legacy_originals", [{"reason": "migration_context_unverified",
            "severity": "info", "artifact_id": r.identity.id, "path": r.path}
            for r in legacy_records.values() if r.identity.artifact_type == "evidence"],
            ids=tuple(sorted(legacy_ids)))
    foreign = []
    reference_issues = (_reference_issues(records, edges=foreign, prepared=prepared)
                        if partial is None else [])
    if reference_issues:
        stage("identities_references", reference_issues)
        stage("graph_and_semantics", status="blocked")
        return report()
    try:
        if partial is None:
            references = RelationReferences(records)
        else:
            from specroad.bundles._partial_graph import PartialGraph
            from specroad.validation._partial_inputs import partial_foreign_edges
            references = PartialGraph(partial).references
            foreign = partial_foreign_edges(records, partial)
        stage("identities_references", ids=tuple(r.identity.id for r in records))
    except ModelError as error:
        stage("identities_references", [_issue(error)])
        stage("graph_and_semantics", status="blocked")
        return report()
    try:
        check_references(records)
        require_canonical_relations(references)
        validate_hierarchies(references)
        stage("graph", ids=tuple(r.identity.id for r in records))
    except ModelError as error:
        stage("graph", [_issue(error)])
        stage("model_semantics", status="blocked")
        return report()
    if document_role_scope == 'full_project':
        document_records, _, findings = _document_roles(
            (r.path, r.data) for r in records if r.identity.artifact_type == 'document')
        stage('document_roles', findings, ids=tuple(record['id'] for _, record in document_records))
    index = {r.identity.id: r for r in records}
    checked = tuple(index) if selected is None else selected
    missing = [identity for identity in checked if identity not in index]
    if missing:
        stage("scope", [{"reason": "validation_selected_id_missing", "severity": "error",
                         "artifact_id": identity, "related_ids": [identity]}
                        for identity in missing])
        stage("model_semantics", status="blocked")
        return report()
    scope = DependencyScope(index, checked)
    relation_edges = ((edge.source.id, edge.target.id) for edge in references.relations)
    for source, target in chain(relation_edges, foreign):
        scope.add_edge(source, target)
    # Discovery examines all applicable sources to avoid losing dependencies
    # arriving from an outside artifact. The result must be explicitly complete.
    sources = _GateSources(records)
    names = sorted(set(HOOK_NAMES) | set(gate_index))
    applicable = _gate_subjects(sources, names, applies)
    dependency_errors = []
    for gate in sorted(gates, key=lambda g:g.gate_id):
        subjects = applicable[gate.gate_id]
        if not subjects:
            continue
        context = GateContext._create(sources, documents, profile, subjects, gate, "dependencies", basis,
                                      configuration=None if configuration is None else configuration.data, legacy=legacy)
        try:
            observation = gate.dependencies(context)
            scope.add_dependencies(subjects, context.dependency_targets(observation))
        except ModelError as error:
            dependency_errors.append({**_issue(error), "gate_id": gate.gate_id})
        except Exception:
            dependency_errors.append({"reason": "validation_gate_discovery_failed", "severity": "error", "gate_id":gate.gate_id})
    if dependency_errors:
        stage("scope", dependency_errors)
        stage("model_semantics", status="blocked")
        return report()
    visited = scope.reached()
    checked = tuple(sorted(visited))
    stage("scope", ids=checked)
    if profile is None:
        stage("profiles", [{"reason":"validation_profile_unavailable", "severity":"error"}], status="unavailable", ids=checked)
    else:
        field_errors = []
        for identity in checked:
            if identity in legacy_ids or (prepared is not None and identity in prepared.clean_fields):
                continue
            record = index[identity]
            _, diagnostics = observe_profile_fields(profile_data()["merge"], record.data)
            field_errors.extend({**d, "artifact_id": identity, "path": record.path} for d in diagnostics)
        stage("profiles", field_errors, ids=checked)
    rules = () if profile is None else profile.minimum_relation_rules()
    resolved = None
    if partial is None and legacy is None:
        adjacency = RelationIndex(references)
        obligations = RelationObligations._from_index(records, adjacency, rules)
        if resources is not None:
            from specroad.validation._formal_batch import ResolvedInputs
            resolved = ResolvedInputs(adjacency, obligations, rules, bindings)
    else:
        obligations = RelationObligations(records, profile_rules=rules, partial=partial)
    stage("minimum_relations", [d for d in obligations.diagnostics if d["artifact_id"] in visited], ids=checked)
    # The local schema already checked maturity, revision/actor/time value types
    # and special-state couplings. It did NOT verify historical authorization.
    stage("stored_lifecycle_fields", ids=checked)
    if resources is not None:
        findings, formal_ids = formal_findings(documents, records, checked, profile, resources,
            configuration=None if configuration is None else configuration.data,
            approval_contexts=approval_contexts, _resolved=resolved)
        stage("approval_formal", findings, ids=formal_ids,
              status=None if formal_ids else "not_applicable")
    for name in names:
        subjects = applicable[name]
        if len(visited) != len(index):
            subjects = tuple(identity for identity in subjects if identity in visited)
        if not subjects:
            stage(name, status="not_applicable")
            continue
        gate = gate_index.get(name)
        if gate is None:
            stage(name, [{"reason":"validation_required_gate_unavailable", "severity":"error", "gate_id":name}],
                  status="unavailable", ids=subjects)
            continue
        context = GateContext._create(sources, documents, profile, subjects, gate, "check", basis,
                                      configuration=None if configuration is None else configuration.data, legacy=legacy)
        try:
            outcome = gate.check(context)
            if (type(outcome) is not GateResult or outcome.input_sha256 != context.input_sha256
                    or outcome.checked_ids != subjects):
                raise ModelError("validation_gate_result_unbound_or_incomplete")
            diagnostics = outcome.diagnostics
            _diagnostics(diagnostics)
            if any(d.get("artifact_id") is not None and d["artifact_id"] not in subjects for d in diagnostics):
                raise ModelError("validation_gate_diagnostic_outside_subjects")
            stage(name, diagnostics, ids=subjects)
        except ModelError as error:
            stage(name, [_issue(error)], ids=subjects)
        except Exception:
            stage(name, [{"reason":"validation_gate_check_failed", "severity":"error"}], ids=subjects)
    return report()
