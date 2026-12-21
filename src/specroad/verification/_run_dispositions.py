"""Pure dispositions from a frozen selection and immutable document byte pairs.

Only native record/context/configuration comparisons operate on these inputs.
Scope resolution, model ownership and public report construction stay in their
adapters. No replacement or result-aggregation policy is introduced here.
"""
from functools import cache

from ..configurations import resolve_configuration
from ..graph.relations import SourceRelations
from ..storage.domain_artifact import DomainArtifact
from ..storage.json_syntax import parse_json_object
from ._context_contract import prepare_contract
from .context import VerificationContext, _assess_current
from .contracts import VerificationContract, VerificationTest
from ._required_keys import KEY_FIELDS, required_subjects
from ._run_candidates import check_exclusions, run_state_issue


def selected_run_dispositions(selected, inputs, configuration_id, *, group_exclusions=False):
    """Classify every selected record against the same snapshot used for selection."""
    eligible = selected['run_selection_evaluated']
    sources = inputs.inventory
    inventory = {row['evidence_id']: row for row in selected['evidence_inventory']}
    configuration = None
    if eligible and configuration_id is not None:
        # Detached evidence never participates in resolving the project configuration.
        configuration = resolve_configuration(
            [SourceRelations(d.content, path=d.path) for d in inputs.model.documents], configuration_id)

    @cache
    def contract_for(identity):
        document, kind = sources.documents[identity]
        if kind == 'verification':
            contract = VerificationContract(document.content, path=document.path)
            return contract.data, contract
        return parse_json_object(document.content), None

    @cache
    def context_for(identity):
        document, kind = sources.documents[identity]
        if kind == 'verification':
            _, subject = contract_for(identity)
        elif kind == 'test':
            subject = VerificationTest(document.content, path=document.path)
        elif kind in ('capability', 'task', 'requirement'):
            subject = DomainArtifact(document.content, path=document.path)
        else:
            return None
        return VerificationContext(subject, configuration=configuration)

    # These typed contracts and evidence bindings are private to this invocation.
    prepare = cache(prepare_contract)
    dispositions, bindings = {}, {}
    # Only these two dispositions are independent of every check key.
    # Retain separate rows even if two artifacts have matching hashes.
    groups = {'historical_other_state': [], 'unbound': []}
    for evidence_id, binding in inventory.items():
        _, value = sources.evidence[evidence_id]
        run = value['run_context']
        reasons = []
        issue = run_state_issue(run, selected['evaluated_subject'])
        if issue == 'run_context_missing':
            category = 'unbound'
            reasons.append(issue)
        elif issue:
            category = 'historical_other_state'
            reasons.append('evaluated_subject_mismatch')
        else:
            category = 'unselected' if eligible else 'not_evaluated'
            bindings[evidence_id] = {s['artifact_id']: s for s in value['subjects']}
        if group_exclusions and category in groups:
            groups[category].append({**binding, 'disposition': category,
                'reasons': reasons, 'missing_subject_ids': []})
        dispositions[evidence_id] = {**binding, 'disposition': category, 'reasons': reasons,
            'run_context': run, 'unbound_reason': value.get('unbound_reason'),
            'result': value['result'], 'candidate_checks': []}

    # Both maps preserve the inventory's UTF-8 order. A grouped report
    # visits only the records for this product state inside the check loop.
    individual = bindings if group_exclusions else inventory
    group_ids = [name for name, rows in groups.items() if rows]
    checks, missing_runs, unresolved = [], [], False
    for check in selected['checks']:
        key = {field: check[field] for field in KEY_FIELDS}
        ids = required_subjects(key)
        ordered_ids = sorted(ids, key=lambda item: item.encode('utf-8'))
        contract_value, contract = contract_for(key['contract_id'])
        runs, used = [], set()
        for run in check['runs']:
            observations = []
            for observation in run['evidence']:
                evidence_id = observation['evidence_id']
                record, value = sources.evidence[evidence_id]

                def hashes(binding=inventory[evidence_id]):
                    return binding['source_sha256'], binding['artifact_sha256']

                contexts, unsupported = [], []
                for subject_id in ordered_ids:
                    context = context_for(subject_id)
                    if context is None:
                        unsupported.append(subject_id)
                    else:
                        contexts.append(_assess_current(context, record, value, contract, prepare,
                                                        hashes=hashes).data)
                stale = any(row['freshness'] == 'stale' for row in contexts)
                # Incomplete context coverage must never be presented as current,
                # even when all assessable contexts match.
                freshness = 'stale' if stale else ('incomplete' if unsupported else 'current')
                unresolved = unresolved or bool(unsupported)
                observations.append({**observation, 'freshness': freshness,
                    'context_assessments': contexts, 'unsupported_subject_ids': unsupported,
                    'reasons': ['subject_context_unsupported'] if unsupported else []})
                dispositions[evidence_id]['disposition'] = 'candidate'
                dispositions[evidence_id]['candidate_checks'].append({**key, 'freshness': freshness})
                used.add(evidence_id)
            if not observations:
                missing_runs.append({**key, 'run_id': run['run_id']})
            runs.append({**run, 'evidence': observations,
                'presence': 'present' if observations else 'missing',
                'current_evidence_ids': [o['evidence_id'] for o in observations if o['freshness'] == 'current'],
                'stale_evidence_ids': [o['evidence_id'] for o in observations if o['freshness'] == 'stale'],
                'unresolved_evidence_ids': [o['evidence_id'] for o in observations if o['unsupported_subject_ids']]})
        excluded = []
        for evidence_id in individual:
            if evidence_id in used:
                continue
            binding = inventory[evidence_id]
            disposition = dispositions[evidence_id]
            _, value = sources.evidence[evidence_id]
            reasons = list(disposition['reasons'])
            missing_subjects = []
            if evidence_id in bindings:
                subjects = bindings[evidence_id]
                missing_subjects = sorted(ids - subjects.keys(), key=lambda item: item.encode('utf-8'))
                expected_hash = selected['coverage']['required_set']['configuration_hash']
                reasons.extend(detail for _, detail in check_exclusions(
                    value, key, contract_value, expected_hash, subjects, missing_subjects))
            excluded.append({**binding, 'disposition': (disposition['disposition']
                if disposition['disposition'] in ('historical_other_state', 'unbound') else 'unselected'),
                'reasons': reasons, 'missing_subject_ids': missing_subjects})
        row = {**check, 'runs': runs, 'excluded_evidence': excluded}
        if group_exclusions:
            row['exclusion_group_ids'] = list(group_ids)
        checks.append(row)

    return checks, list(dispositions.values()), missing_runs, unresolved, groups
