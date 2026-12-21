"""Read-only work list over the final gate observations of one assessment.

No service calls, model changes or extra release decisions. Keep paths as
predecessors and findings as references into the existing, ordered gates.
"""
from collections import Counter, defaultdict

from ..graph._review_explanation import review_proof, review_reason
from ..graph.closure_inputs import artifact_node
from ..graph.review_status import _time_key
from ..model.canonical import canonical_json_sha256
from ..verification._required_keys import KEY_FIELDS, _key


def _paths(release_id, scope, origins, records, edges):
    """First admitted parent per node, plus the stored reason for seed membership."""
    if scope is None:
        return []
    seeds = set(scope['seed_artifact_ids'])
    milestones = {key for key in seeds if records[key]['artifact_type'] == 'milestone'
                  and any(edge['type'] == 'part_of' and edge['target'] == release_id
                          for edge in records[key]['relations'])}
    result = []
    for node, (parent, relation_id, pointer) in origins:
        identity = node.identity
        via = 'seed'
        if parent is not None:
            via = ('review' if pointer.startswith('/current_reviews/') else
                   'relation' if relation_id else 'dependency')
        elif node.kind == 'artifact' and identity != release_id:
            # Release selection walks incoming schedule/membership links.
            # Keep their direction distinct from outgoing closure links.
            source = records[identity]
            candidates = []
            for link in source['relations']:
                target = link['target']
                if target not in seeds or target == identity:
                    continue
                direct = target == release_id
                if not direct and target not in milestones:
                    continue
                if link['type'] == 'scheduled_for' or (link['type'] == 'part_of' and
                        (source['artifact_type'] == 'task' or
                         (direct and source['artifact_type'] == 'milestone'))):
                    candidates.append((not direct, target, link['relation_id']))
            if candidates:
                _, target, relation_id = min(candidates)
                parent = artifact_node(target)
                via = 'incoming_seed'
        result.append(dict(kind=node.kind, id=identity, via=via, pointer=pointer,
            parent=None if parent is None else parent.data, relation_id=relation_id,
            relation_type=edges[relation_id]['type'] if relation_id else None))
    return result


def _group(rows):
    items = sorted(rows, key=lambda row: row['id'])
    return dict(total=len(items), open_count=sum(row['open'] for row in items),
                by_status=dict(Counter(row['status'] for row in items)), items=items)


def _item(identity, subject, status, reasons, actor, action, **details):
    return dict(id=identity, subject_id=subject, status=status, open=action is not None,
                reasons=sorted(set(reasons)), required_actor=actor, next_action=action, **details)


def _relations(observations, findings, records, edges):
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
        if status == 'current' and identity in findings:
            action = 'include_required_review'
        actor = ('project_author' if action in ('repair_relation', 'include_required_review')
                 else 'human_reviewer' if action else None)
        yield _item(identity, row['source_id'], status, [reason, *findings.get(identity, ())],
                    actor, action, relation_type=edges[identity]['type'], target_id=row['target_id'],
                    review=proof)


def _risks(observations, records, mitigations, checks):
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
                    risk_status=item['stored_status'], impact=record.get('impact'),
                    mitigation_ids=measures,
                    check_ids=sorted({key for source in measures for key in by_subject[source]}),
                    acceptance_rationale=record.get('acceptance_rationale'),
                    decision=decision['decision'] if decision else None,
                    decision_reason=decision['reason'] if decision else None,
                    review_verified=item['review_verified'],
                    review=None if review is None else {key: review[key] for key in
                        ('review_id', 'decision', 'reviewer', 'reviewed_at')})


def _checks(coverage, observations, records, members, inputs_ready):
    # The required set is independent of observed and even expected runs.
    selected = {_key(check): check for row in observations
                for check in row['observation']['checks']}
    required = next((b['required_checks'] for b in coverage if 'required_checks' in b), ())
    for entry in required:
        key = {field: entry[field] for field in KEY_FIELDS}
        check = selected.get(_key(entry))
        runs, reasons = [], []
        status = 'unselected' if check is None else check['evidence_result']
        if check is None:
            reasons.append('required_check_unselected')
        else:
            reasons.extend(check['reasons'])
            for run in check['active_runs']:
                evidence = []
                for item in run['evidence']:
                    identity = item['evidence_id']
                    evidence.append(dict(id=identity, producer=records[identity].get('producer'),
                                         result=item['result'], freshness=item['freshness']))
                    if identity not in members:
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


def _other(gate, subject, reasons, profile):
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
    elif any(reason.startswith('profile_') for reason in reasons):
        action = 'resolve_profile_obligation'
        actor = ('authenticated_human' if any(r.startswith('profile_activation') for r in reasons)
                 else profile['rule']['required'] if profile else 'release_owner')
    return _item(canonical_json_sha256([gate, subject]), subject, 'blocked', reasons,
                 actor, action, gate_id=gate)


def explain_release(report, records, origins):
    gates = {gate['gate_id']: gate for gate in report['gates']}
    scope = report['binding']['release_scope']
    members = set(scope['artifact_ids']) if scope is not None else set()
    edges, mitigations = {}, defaultdict(set)
    for source in members | {report['release_id']}:
        for edge in records[source]['relations']:
            edges[edge['relation_id']] = edge
            if edge['type'] == 'mitigates' and source in members:
                mitigations[edge['target']].add(source)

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

    approvals, relations, other = defaultdict(set), defaultdict(set), defaultdict(set)
    risks = gates['risks']['evidence_bindings']
    risk_ids = {row['subject_id'] for row in risks}
    for gate, result in gates.items():
        for finding in result['findings']:
            subject, reason = finding['subject_id'], finding['reason']
            if gate == 'relations' and finding['relation_ids']:
                for identity in finding['relation_ids']:
                    relations[identity].add(reason)
            elif gate == 'approval' and subject in members and not reason.startswith('profile_'):
                approvals[subject].add(reason)
            elif gate != 'risks' or subject not in risk_ids:
                other[gate, subject].add(reason)

    checks = list(_checks(coverage, gates['verification']['evidence_bindings'],
                          records, members, inputs_ready))
    groups = {
        'approvals': _group(_item(key, key, 'blocked', reasons,
            'human_reviewer' if records[key]['artifact_type'] == 'requirement' else 'approver',
            'obtain_approval' if 'artifact_not_approved' in reasons else 'verify_approval',
            artifact_type=records[key]['artifact_type'], maturity=records[key]['maturity'])
            for key, reasons in approvals.items()),
        'relations': _group(_relations(gates['relations']['evidence_bindings'], relations, records, edges)),
        'risks': _group(_risks(risks, records, mitigations, checks)),
        'checks': _group(checks),
        'other': _group(_other(gate, subject, reasons, report.get('profile_decision'))
                        for (gate, subject), reasons in other.items()),
    }
    return dict(format_version='release-obligations-v1', input_sha256=report['input_sha256'],
                provisional=bool(unbound), provisional_reasons=sorted(set(unbound)),
                scope_paths=_paths(report['release_id'], scope, origins, records, edges),
                groups=groups, approval_granted=False, write_authorized=False)
