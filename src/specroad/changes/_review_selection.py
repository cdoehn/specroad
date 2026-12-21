"""One read-only Appendix J inventory for an explicitly displayed set of edges."""
from collections import defaultdict

from ..graph._review_projection import (CONTEXT_ALGORITHM, CONTEXT_EXCLUDED_FIELDS,
                                         RELATION_EXCLUDED_FIELDS)
from ..graph.review_context_values import RelationReviewContext
from ..graph.review_status import RelationReviewStatuses, _time_key
from ..migration.model_inputs import records
from ..model.canonical import canonical_json_sha256
from .target_values import TargetError


def _endpoint(value):
    return dict(artifact_id=value.artifact_id, revision=value.revision,
                artifact_sha256=value.artifact_sha256, context_sha256=value.context_sha256,
                algorithm=value.algorithm)


def selection_ids(relation_ids):
    if (type(relation_ids) not in (list, tuple) or not relation_ids
            or any(type(key) is not str or not key.strip() for key in relation_ids)
            or len(set(relation_ids)) != len(relation_ids)):
        raise TargetError('review_selection_invalid')
    return sorted(relation_ids)


def _ai_findings(sources, states):
    """Report supplied AI observations once. This is a link, never a run selection."""
    endpoints = defaultdict(set)
    outgoing = defaultdict(list)
    for key, state in states.items():
        source, target = state['source_id'], state['target_id']
        endpoints[source].add(key)
        endpoints[target].add(key)
        outgoing[source].append((target, key))
    findings = []
    for source in sources:
        if source.identity.artifact_type != 'evidence' or source.storage_class == 'legacy_immutable':
            continue
        evidence = source.data
        if evidence['producer']['producer_type'] != 'ai':
            continue
        subjects = {s['artifact_id'] for s in evidence['subjects']}
        linked = {key for subject in subjects for target, key in outgoing.get(subject, ())
                  if target in subjects}
        linked.update(endpoints.get(evidence['id'], ()))
        if linked:
            findings.append(dict(evidence_id=evidence['id'], relation_ids=sorted(linked),
                artifact_sha256=canonical_json_sha256(evidence), producer=evidence['producer'],
                origin=evidence['origin'], produced_at=evidence['produced_at'],
                run_context=evidence['run_context'], result=evidence['result'],
                currentness_checked=False, approval_granted=False))
    return sorted(findings, key=lambda row: row['evidence_id'])


def selection_view(owned, relation_ids, sources, statuses):
    """Use the status reader's existing inventory. Return typed contexts separately."""
    requested = selection_ids(relation_ids)
    selected = set(requested)
    states = {row.relation_id: row.as_fields() for row in statuses.statuses
              if row.relation_id in selected}
    if states.keys() != selected:
        raise TargetError('review_selection_missing')
    index = {source.identity.id: source for source in sources}
    edges = {edge.identity.id: edge for source in sources for edge in source.relations
             if edge.identity.id in selected}
    rows, contexts, artifacts = [], {}, {}
    for key in requested:
        status = states[key]
        source = index[status['source_id']]
        target = index.get(status['target_id'])
        if target is None:
            raise TargetError('review_target_missing')
        for endpoint in (source, target):
            if endpoint.identity.id not in artifacts:
                artifacts[endpoint.identity.id] = endpoint.data
        edge = edges[key]
        context = contexts[key] = RelationReviewContext(edge, source, target)
        history = [index[i].data for i in status['historical_review_ids']]
        individual = (status['status'] == 'invalid' or status['reason'] == 'migration_context_unverified')
        rows.append(dict(relation_id=key, relation=edge.data, requires_individual_resolution=individual,
                         relation_sha256=context.relation_sha256,
                         source=_endpoint(context.source), target=_endpoint(context.target),
                         status=status, history=sorted(history, key=_time_key)))
    rules = dict(profile=owned.profile.binding(), profiles=list(owned.profile.profile_chain),
                 context_algorithm=CONTEXT_ALGORITHM,
                 endpoint_exclusions=sorted(CONTEXT_EXCLUDED_FIELDS),
                 relation_exclusions=sorted(RELATION_EXCLUDED_FIELDS))
    inventory = dict(format_version='relation-review-selection-v1', project_id=owned.binding.project_id,
                     model_sources_sha256=owned._sources_sha256,
                     model_resources_sha256=owned.resources_sha256,
                     rules=rules, artifacts=artifacts, relations=rows, ai_findings=_ai_findings(sources, states),
                     force_provenance=list(owned.force_provenance))
    return dict(selection=inventory, selection_sha256=canonical_json_sha256(inventory),
                approval_granted=False), contexts


def checked_selection(model, displayed_ids, inspected_sha256, selected_ids):
    """Rebuild the whole view before narrowing it. No authentication or write authority."""
    selected = selection_ids(selected_ids)
    owned = model.snapshot()
    sources = records(owned)
    statuses = RelationReviewStatuses(sources, force_provenance=owned.force_provenance)
    current, contexts = selection_view(owned, displayed_ids, sources, statuses)
    if current['selection_sha256'] != inspected_sha256:
        raise TargetError('review_selection_changed')
    rows = {row['relation_id']: row for row in current['selection']['relations']}
    if not rows.keys() >= set(selected):
        raise TargetError('review_relation_not_displayed')
    for identity in selected:
        if rows[identity]['requires_individual_resolution']:
            raise TargetError('review_selection_requires_individual_resolution')
    return current['selection'], {key: (rows[key], contexts[key]) for key in selected}
