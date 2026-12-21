"""Read-only status and repair data over a byte-bound supplied project model.

The CLI owns disk discovery and rechecks the input files before publication.
History is supplied evidence; neither its authenticity nor approval is granted.
"""
from dataclasses import replace

from ..changes.target_model import TargetModel
from ..changes.target_values import TargetError
from ..diagnostics import assess_diagnostics
from ..graph._relation_status_projection import project_rows
from ..graph.review_status import RelationReviewStatuses


def relation_status_report(model, artifact_id=None, *, fail_on='error', strict=False, explain=False,
                           configuration_id=None, evaluation=None, original_evaluation=None, review_ids=None):
    """Stable outgoing/incoming observations for an optional existing artifact.

    All supplied inputs are validated before filtering. Revision differences
    are shown as evidence; only Appendix J hashes determine currentness.
    """
    if type(model) is not TargetModel:
        raise TargetError('target_model_required')
    owned = model.snapshot()
    from ..migration.model_inputs import records
    sources = records(owned)
    statuses = RelationReviewStatuses(sources, force_provenance=owned.force_provenance)
    index = {source.identity.id: source for source in sources}
    if artifact_id is not None:
        if type(artifact_id) is not str:
            raise TargetError('review_artifact_identity_required')
        if artifact_id not in index:
            raise TargetError('review_artifact_missing')
    reviews = {identity: source.data for identity, source in index.items()
        if source.identity.artifact_type == 'relation_review'}
    edges = {(source.identity.id, relation.identity.id): relation
        for source in sources for relation in source.relations}
    selected = [value for value in statuses.statuses
        if artifact_id is None or artifact_id in (value.source_id, value.target_id)]
    if review_ids is not None:
        from ..changes._review_selection import selection_view
        if artifact_id is not None or explain or any(value is not None for value in
                                                     (configuration_id, evaluation, original_evaluation)):
            raise TargetError('review_set_requires_explicit_ids_only')
        view, contexts = selection_view(owned, review_ids, sources, statuses)
        selected = [value for value in selected if value.relation_id in contexts]
    rows = project_rows(selected, index, edges, reviews, owned.profile)
    by_relation = {row['relation_id']: row for row in rows}
    findings = []
    for finding in statuses.diagnostics:
        # Every status finding carries exactly one stored relation identity.
        row = next((by_relation[key] for key in finding.related_ids if key in by_relation), None)
        if row is not None:
            findings.append(replace(finding, severity=row['severity']))
    assessment = assess_diagnostics(findings,
        checked_ids=tuple(sorted({value.source_id for value in selected})),
        complete=True, fail_on=fail_on, strict=strict)
    if type(explain) is not bool:
        raise TargetError('relation_explain_boolean_required')
    result = {**assessment.as_dict(), **({'force_provenance': list(owned.force_provenance)} if owned.force_provenance else {}), 'report_version': 'relation-status-v1',
        'validation_scope': 'supplied_relation_status_policy_only', 'approval_granted': False,
        'artifact_filter': artifact_id, 'profile': owned.profile.binding(), 'relations': rows}
    if review_ids is not None:
        result['review_set'] = view
    if explain:
        from ..graph._review_explanation import explain_rows
        result['explanation'] = explain_rows(rows, reviews, owned,
            {i: record.data for i, record in index.items()}, configuration_id,
            evaluation or {}, original_evaluation or {})
    return result
