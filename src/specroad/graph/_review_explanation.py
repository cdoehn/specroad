"""Explain Appendix J observations independently of technical run evidence."""
from collections import Counter
from copy import deepcopy


def review_reason(row):
    return row['reason'] or {'current': 'review_context_matches',
        'suspect': 'review_context_changed', 'invalid': 'relation_invalid',
        'unreviewed': 'review_missing'}[row['status']]


def review_proof(record, *, selected):
    return dict(id=record['id'], decision=record['decision'],
                reviewer=deepcopy(record.get('reviewer')), reviewed_at=record.get('reviewed_at'),
                created_at=record['created_at'], selected=selected)


def formal_review(row, records):
    """Explain the selected review, or show the closest available historical record."""
    selected = row['selected_review']
    historical = selected if selected is not None else row['latest_review']
    changes = []
    proof = None
    if historical is not None:
        record = records[historical['id']]
        proof = review_proof(record, selected=selected is not None)
        for end in ('source', 'target'):
            current = row['current_' + end]
            key = end + '_context_sha256'
            if current is None or record[key] != current['context_sha256']:
                changes.append(dict(field=key, before=record[key],
                    after=None if current is None else current['context_sha256'],
                    path=[row['relation_id'], row[end + '_id']]))
        field = 'relation_content_sha256'
        if record[field] != row[field]:
            changes.append(dict(field=field, before=record[field], after=row[field],
                                path=[row['relation_id']]))
    return dict(status=row['status'], reason=review_reason(row), proof=proof, changes=changes,
                actions=list(row['required_repair']))


def explain_rows(rows, reviews, model, records, configuration_id, evaluation, original):
    """Count exactly the supplied rows after endpoint filtering."""
    from ..verification.check_reuse import OBSERVATIONS, explain_checks
    details, checks = explain_checks(model, rows, records, configuration_id, evaluation, original)
    counts, verification = Counter(), Counter()
    observed = {kind: Counter() for kind in OBSERVATIONS}
    decisions = []
    for row in rows:
        formal = formal_review(row, reviews)
        counts[formal['status']] += 1
        check = checks[row['relation_id']]
        verification[check['status']] += 1
        for kind, status in check['observed'].items():
            observed[kind][status] += 1
        decisions.append(dict(relation_id=row['relation_id'], source_id=row['source_id'],
                              target_id=row['target_id'], formal_review=formal, verification=check))
    return dict(format_version='relation-explanations-v1', rows=decisions,
                counts=dict(relations=len(decisions), formal_review=dict(sorted(counts.items())),
                            verification=dict(sorted(verification.items())),
                            **{k: dict(sorted(v.items())) for k, v in observed.items()}), **details)
