"""Explain eligibility, separately from approval, formal review and execution."""
from collections import defaultdict
from hashlib import sha256

from ..model.errors import ModelError
from ._check_comparison import CheckEvaluation, comparison
from ._required_keys import _key
from ._run_candidates import exclusion_reason
from ._subject_binding import subject_context_sha256
from .check_inputs import build_inputs, KEY_FIELDS, PATH
from .required_checks import _required_resolution, _compare_resolution
from .run_selection import _evidence_records


OBSERVATIONS = ('professional_review', 'technical')


def _observed(checks, kind):
    """Report observations of this kind only. Neither type grants approval."""
    proofs = [proof for check in checks for proof in check['evidence'] if proof['kind'] == kind]
    if not proofs:
        return 'absent'
    applicable = [proof for proof in proofs if proof['basis'] != 'historical']
    if not applicable:
        return 'historical'
    if any(proof['result'] == 'failed' for proof in applicable):
        return 'failed'
    if any(proof['result'] != 'passed' for proof in applicable):
        return 'incomplete'
    for check in checks:
        covered = {proof['run_context']['run_id'] for proof in check['evidence']
                   if proof['kind'] == kind and proof['basis'] != 'historical'}
        if not check['expected_run_ids'] or not covered.issuperset(check['expected_run_ids']):
            return 'incomplete'
    return 'passed'


def _proof(value, raw_hash):
    producer = value['producer']
    return dict(id=value['id'], source_sha256=raw_hash, result=value['result'],
        kind='professional_review' if producer['producer_type'] in ('human', 'ai') else 'technical',
        producer=producer, produced_at=value['produced_at'], run_context=value['run_context'],
        tool=value.get('tool'), configuration_hash=value.get('configuration_hash'))


def _assess(entry, candidates, records, current, original, blockers):
    key = _key(entry)
    contract = records[entry['contract_id']]
    expected = current.runs.get(key, [])
    blocked = list(blockers)
    if key in current.replaced:
        blocked.append('replacement_review_required')
    if not expected:
        blocked.append('required_run_missing')
    transfer, changes = comparison(entry, current, original)
    selected, proofs = set(), []
    failed = incomplete = transferred = False
    ids = {entry[k] for k in KEY_FIELDS[:3]} - {None}
    contexts = {i: subject_context_sha256(records[i]) for i in ids}
    for value, raw_hash in candidates:
        proof = _proof(value, raw_hash)
        proofs.append(proof)
        reason = ('evaluation_required' if current.data is None else
                  exclusion_reason(value, entry, contract, current.data))
        old = reason == 'subject_state_changed' and original.data is not None and (
            exclusion_reason(value, entry, contract, original.data) is None)
        proof['basis'] = 'historical' if reason else 'current'
        proof['reasons'] = [reason] if reason else []
        if old:
            proof['reasons'] = list(transfer)
            if not transfer:
                proof['basis'] = 'equivalent'
        for binding in value['subjects']:
            identity = binding['artifact_id']
            if binding['verification_context_sha256'] != contexts.get(identity):
                proof['reasons'].append('subject_context_changed' if identity in ids
                                        else 'additional_subject_unverified')
                proof.setdefault('changes', []).append(dict(field='verification_context',
                    path=[entry['relation_id'], identity], before=binding['verification_context_sha256'],
                    after=contexts.get(identity)))
        if proof['reasons']:
            proof['basis'] = 'historical'
        if reason and (not old or transfer):
            if reason in ('run_subjects_incomplete', 'configuration_missing',
                          'configuration_policy_unconfirmed'):
                incomplete = True
            continue
        if proof['reasons']:
            incomplete = True
            continue
        transferred |= old
        selected.add(value['run_context']['run_id'])
        failed |= value['result'] == 'failed'
        incomplete |= value['result'] not in ('passed', 'failed')
    missing = sorted(set(expected) - selected)
    if missing:
        blocked.append('required_run_missing')
    if incomplete:
        blocked.append('evidence_incomplete')
    if not proofs:
        blocked.append('evidence_missing')
    if missing and not changes:
        changes.append(dict(field='required_runs', path=[entry['relation_id'], entry['contract_id']],
                            before=sorted(selected), after=expected))
    if failed:
        blocked.insert(0, 'observed_failure')
    if blocked:
        blocked.extend(reason for proof in proofs for reason in proof['reasons'])
    status = 'failed' if failed else 'recheck' if blocked else (
        'reusable' if transferred or key in current.checks else 'global_only')
    return {**{k: entry[k] for k in KEY_FIELDS}, 'status': status, 'expected_run_ids': expected,
        'path': [entry['relation_id'], entry['contract_id'], entry['check_id']],
        'missing_run_ids': missing, 'evidence': proofs, 'changes': changes,
        'reasons': list(dict.fromkeys(blocked)) or ['bound_inputs_match' if status == 'reusable'
                                                   else 'current_global_binding_only'],
        'transfer_blockers': transfer}


def _decision(checks, reason=None):
    observed = {kind: _observed(checks, kind) for kind in OBSERVATIONS}
    if not checks:
        unresolved = reason not in (None, 'outside_selected_configuration')
        return dict(status='recheck' if unresolved else 'not_applicable', observed=observed,
                    reasons=[reason or 'no_required_check'], checks=[],
                    actions=['resolve_check_scope'] if unresolved else [])
    status = next(s for s in ('failed', 'recheck', 'global_only', 'reusable')
                  if any(c['status'] == s for c in checks))
    reasons = list(dict.fromkeys(r for c in checks if c['status'] == status for r in c['reasons']))
    actions = {'failed': ['inspect_failure'], 'recheck': ['verify_inputs_or_rerun'],
               'global_only': ['retain_original_binding'], 'reusable': ['retain_original_evidence']}
    return dict(status=status, observed=observed, reasons=reasons, actions=actions[status], checks=checks)


def explain_checks(model, rows, records, configuration_id, evaluation, original_evaluation):
    """Index the inventory once. A display filter never narrows the obligation set."""
    current = CheckEvaluation(model.binding.project_id, **evaluation)
    original = CheckEvaluation(model.binding.project_id, **original_evaluation)
    details = dict(check_inputs=None, evaluation=current.binding, original_evaluation=original.binding,
                   approval_granted=False, test_code_executed=False, reasons=[])
    decisions = {r['relation_id']: _decision([]) for r in rows}
    verified = {r['relation_id'] for r in rows if r['relation_type'] == 'verified_by'}
    if not verified:
        return details, decisions
    try:
        resolution = _required_resolution(model, configuration_id, None, None)
        required = resolution.data
        native = build_inputs(model, records, required)
        details['check_inputs'] = native
        evidence = _evidence_records(model)
        coverage = _compare_resolution(resolution, evaluation.get('evaluation')).data
    except ModelError as error:
        details['reasons'] = [error.reason]
        decisions.update({i: _decision([], error.reason) for i in verified})
        return details, decisions
    blockers = list(dict.fromkeys(current.reasons + coverage['reasons']))
    if PATH in current.files and current.checks != {_key(c): c for c in native['checks']}:
        blockers.append('current_check_inputs_mismatch')
    if current.conflicts_with(original):
        blockers.append('evaluation_identity_conflict')
    if model.force_provenance:
        blockers.append('forced_history_requires_review')
    details['reasons'] = blockers
    by_subject = defaultdict(list)
    for record, value in evidence:
        raw_hash = sha256(record.source_bytes).hexdigest()
        subjects = {s['artifact_id'] for s in value['subjects']}
        for identity in subjects:
            by_subject[identity].append((subjects, value, raw_hash))
    checks = defaultdict(list)
    for entry in native['checks']:
        identity = entry['relation_id']
        if identity in verified:
            candidates = [(value, raw_hash) for subjects, value, raw_hash
                          in by_subject[entry['subject_artifact_id']] if entry['contract_id'] in subjects]
            checks[identity].append(_assess(entry, candidates, records, current, original, blockers))
    excluded = {item['artifact_id'] for item in required['subjects'] if item['status'] == 'excluded'}
    for row in rows:
        identity = row['relation_id']
        if identity in verified:
            reason = ('outside_selected_configuration' if row['source_id'] in excluded
                      else 'required_check_unresolved')
            decisions[identity] = _decision(checks[identity], reason)
    return details, decisions
