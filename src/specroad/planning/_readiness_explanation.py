"""Read-only work list over the final gate observations of one assessment.

No service calls, model changes or extra release decisions. Keep paths as
predecessors and findings as references into the existing, ordered gates.
"""
from collections import Counter, defaultdict

from ..graph._review_explanation import review_proof, review_reason
from ..graph.review_status import _time_key
from ..model.canonical import canonical_json_sha256
from ..verification._required_keys import KEY_FIELDS, _key
from ._readiness_index import FindingIndex, ScopeLinks


def _group(rows):
    items = sorted(rows, key=lambda row: row['id'])
    return dict(total=len(items), open_count=sum(row['open'] for row in items),
                by_status=dict(Counter(row['status'] for row in items)), items=items)


def _item(identity, subject, status, reasons, actor, action, **details):
    return dict(id=identity, subject_id=subject, status=status, open=action is not None,
                reasons=sorted(set(reasons)), required_actor=actor, next_action=action, **details)


def _approvals(findings, records):
    for identity, linked in findings.items():
        record = records[identity]
        actor = 'human_reviewer' if record['artifact_type'] == 'requirement' else 'approver'
        action = 'obtain_approval' if 'artifact_not_approved' in linked.values() else 'verify_approval'
        yield _item(identity, identity, 'blocked', linked.values(), actor, action,
                    artifact_type=record['artifact_type'], maturity=record['maturity'],
                    finding_indices=list(linked))


def _relations(observations, findings, records, scope, rules_sha256):
    for row in observations:
        if 'relation_id' not in row:  # minimum-relations validation has its own findings
            continue
        identity = row['relation_id']
        reason = review_reason(row)
        status = {'suspect': 'stale', 'unreviewed': 'missing'}.get(row['status'], row['status'])
        if reason == 'current_review_rejected':
            status = 'rejected'
        selected = row['selected_review_id']
        proof = None
        if selected or row['historical_review_ids']:
            record = records[selected] if selected else max(
                (records[key] for key in row['historical_review_ids']), key=_time_key)
            proof = dict(review_proof(record, selected=selected is not None),
                         reason=record.get('reason'))
        action = {'missing': 'review_relation', 'stale': 'review_changed_context',
                  'invalid': 'repair_relation', 'rejected': 'resolve_rejection',
                  'current': None}[status]
        linked = findings.get(identity, {})
        if status == 'current' and linked:
            action = ('review_changed_context' if 'relation_review_binding_unconfirmed' in linked.values()
                      else 'include_required_review')
        elif status == 'current' and rules_sha256 is not None and proof is not None:
            # The selected original includes the statement and both context hashes.
            # No previous report, grant, or run ID is an input to this comparison.
            proof['review_binding_sha256'] = canonical_json_sha256(
                dict(relation_rules_sha256=rules_sha256, review_sha256=canonical_json_sha256(record)))
        actor = ('project_author' if action in ('repair_relation', 'include_required_review')
                 else 'human_reviewer' if action else None)
        yield _item(identity, row['source_id'], status, [reason, *linked.values()],
                    actor, action, relation_type=scope.relation_types[identity], target_id=row['target_id'],
                    finding_indices=list(linked), review=proof,
                    review_in_scope=(proof['id'] in scope.members
                                     if proof is not None and scope.resolved else None),
                    external_dependency=scope.external.get(identity))


def _risks(observations, records, mitigations, checks, findings):
    by_subject = defaultdict(list)
    for check in checks:
        by_subject[check['subject_id']].append(check['id'])
    for item in observations:
        identity = item['subject_id']
        record = records[identity]
        review = item.get('review')
        decision = item.get('decision')
        passed = item['status'] == 'passed'
        measures = sorted(mitigations[identity])
        yield _item(identity, identity, item['status'], item['reasons'] or ['blocker_review_verified'],
                    None if passed else 'authenticated_human',
                    None if passed else 'review_residual_risk',
                    finding_indices=list(findings.get(identity, ())),
                    risk_status=item['stored_status'], impact=record.get('impact'),
                    mitigation_ids=measures,
                    check_ids=sorted({key for source in measures for key in by_subject[source]}),
                    acceptance_rationale=record.get('acceptance_rationale'),
                    decision=decision['decision'] if decision else None,
                    decision_reason=decision['reason'] if decision else None,
                    review_verified=item['review_verified'],
                    review=None if review is None else {key: review[key] for key in
                        ('review_id', 'decision', 'reviewer', 'reviewed_at')})


def _checks(coverage, observations, records, members, inputs_ready, assignments):
    detached = {}
    external_reasons = defaultdict(set)
    for assignment in assignments:
        for item in assignment['evidence']:
            detached[item['evidence_id']] = item['producer']
        if not assignment['machine_verified']:
            external_reasons[_key(assignment['key'])].add(assignment['reason'])
    # The required set is independent of observed and even expected runs.
    selected = {_key(check): check for row in observations
                for check in row['observation']['checks']}
    required = next((b['required_checks'] for b in coverage if 'required_checks' in b), ())
    for entry in required:
        key = {field: entry[field] for field in KEY_FIELDS}
        check = selected.get(_key(entry))
        runs, reasons = [], list(external_reasons.get(_key(entry), ()))
        status = 'unselected' if check is None else check['evidence_result']
        if check is None:
            reasons.append('required_check_unselected')
        else:
            reasons.extend(check['reasons'])
            for run in check['active_runs']:
                evidence = []
                blockers = {item['evidence_id']: item['reasons'] for item in run['blocking_observations']}
                for item in run['evidence']:
                    identity = item['evidence_id']
                    evidence.append(dict(id=identity, producer=(detached[identity] if identity in detached
                                                  else records[identity].get('producer')),
                                         result=item['result'], freshness=item['freshness'],
                                         reasons=blockers.get(identity, [])))
                    if identity not in members and identity not in detached:
                        reasons.append('required_evidence_outside_scope')
                    if item['freshness'] != 'current':
                        reasons.append('evidence_' + item['freshness'])
                    if item['result'] != 'passed':
                        reasons.append('evidence_result_' + item['result'])
                runs.append(dict(id=run['run_id'], result=run['run_result'],
                                 reason=run['reason'], evidence=evidence))
        if not inputs_ready:
            reasons.append('evaluation_inputs_unbound')
        if key['test_id'] is not None and key['test_id'] not in members:
            reasons.append('required_test_reference_missing')
        if status == 'passed' and any(r != 'all_required_evidence_passed' for r in reasons):
            status = 'incomplete'
        action = {'passed': None, 'failed': 'resolve_failed_check', 'stale': 'renew_evidence',
                  'unselected': 'bind_required_run', 'incomplete': 'supply_current_evidence'}[status]
        if not inputs_ready:
            action = 'bind_evaluation_inputs'
        yield _item(canonical_json_sha256(key), key['subject_artifact_id'], status, reasons,
                    'verification_owner' if action else None, action, key=key, runs=runs)


def _other(gate, subject, linked, profile):
    reasons = set(linked.values())
    reviews = []
    actor, action = {
        'scope': ('project_author', 'resolve_scope'),
        'implementation': ('implementer', 'complete_implementation'),
        'verification': ('verification_owner', 'resolve_verification'),
        'coverage': ('verification_owner', 'complete_coverage'),
        'issues': ('authenticated_human', 'review_issue_resolution'),
        'relations': ('project_author', 'repair_required_links'),
        'risks': ('authenticated_human', 'review_residual_risk'),
        'approval': ('approver', 'verify_approval'),
    }[gate]
    if 'complete_scope_required' in reasons:
        actor, action = 'project_author', 'resolve_scope'
    elif gate == 'approval' and profile and reasons.intersection(profile['supplemental_blockers']):
        # Only the active rule can require a role. A preview or a claim for a
        # different profile cannot turn into a blocker of this assessment.
        required = profile['rule']['required']
        reviews = [dict(review_id=row['review_id'], kind=row['kind'], status=row['status'])
                   for row in profile['reviews']
                   if row['kind'] in ('activation', required, 'exception')
                   and row.get('profile', profile['profile']) == profile['profile']]
        if 'profile_stored_build_missing' in reasons:
            actor, action = 'verification_owner', 'bind_evaluation_inputs'
        elif reasons.intersection(('profile_activation_missing', 'profile_activation_rejected')):
            actor, action = 'authenticated_human', 'authorize_profile'
        else:
            actor, action = required, 'resolve_profile_obligation'
    return _item(canonical_json_sha256([gate, subject]), subject, 'blocked', reasons,
                 actor, action, gate_id=gate, finding_indices=list(linked), profile_reviews=reviews)


def explain_release(report, records, origins):
    gates = {gate['gate_id']: gate for gate in report['gates']}
    scope = report['binding']['release_scope']
    scope_error = next((b['scope_resolution_error'] for b in gates['scope']['evidence_bindings']
                        if 'scope_resolution_error' in b), None)
    coverage = gates['coverage']['evidence_bindings']
    aggregation = next((b['observation']['aggregation'] for b in coverage
                        if 'aggregation' in b.get('observation', {})), None)
    unbound = []
    if report['provisional']:
        unbound.append('stored_evaluation_missing')
    if scope is None or not scope['scope_applicability_complete']:
        unbound.append('scope_incomplete')
    inputs_ready = aggregation is not None and aggregation['input_binding']['binding_status'] == 'ready'
    if not inputs_ready:
        unbound.extend(aggregation['input_binding']['reasons'] if aggregation else ['evaluation_unavailable'])

    profile = report.get('profile_decision')
    links = ScopeLinks(report, records)
    findings = FindingIndex(gates, profile)
    external = report.get('external_runs', {})
    checks = _group(_checks(coverage, gates['verification']['evidence_bindings'],
                            records, links.members, inputs_ready, external.get('assignments', ())))
    groups = {
        'approvals': _group(_approvals(findings.approvals, records)),
        'relations': _group(_relations(gates['relations']['evidence_bindings'],
                                       findings.relations, records, links,
                                       external.get('relation_rules_sha256'))),
        'risks': _group(_risks(gates['risks']['evidence_bindings'], records,
                               links.mitigations, checks['items'], findings.risks)),
        'checks': checks,
        'other': _group(_other(gate, subject, linked, profile)
                        for (gate, subject), linked in findings.other.items()),
    }
    return dict(format_version='release-obligations-v1', input_sha256=report['input_sha256'],
                scope_error=scope_error, provisional=bool(unbound), provisional_reasons=sorted(set(unbound)),
                scope_paths=list(links.paths(origins)),
                groups=groups, approval_granted=False, write_authorized=False)
