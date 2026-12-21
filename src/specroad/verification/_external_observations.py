"""Evaluate the union without inserting records into the project or changing its scope."""
from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from ._required_keys import _key
from .aggregation import _subject_results
from .read_input import _seal
from .run_assessment import _assess_selection
from .run_replacements import _replace_runs
from .run_selection import _select_inventory


def combine(model, observed, documents, records, grouped, slots):
    """Reuse the frozen scope, comparison, role checks and waiver observations.

    'observed' is a fresh decoded copy. The strict input in the context and the
    baseline admission path cannot see the additional records.
    """
    aggregation = observed['aggregation']
    selection = aggregation['replacement_assessment']['assessment']['selection']
    required = selection['coverage']
    contracts = {(k['subject_artifact_id'], k['contract_id']): documents[k['contract_id']]
                 for k in required['required_set']['required_checks']}
    additional = tuple(records.values())
    evaluation = observed['evaluation']
    inventory, checks, unused = _select_inventory(model, evaluation, required, contracts,
                                                  additional=additional)
    if records.keys() & set(unused):
        raise ModelError('external_run_not_selected')
    selection.update(evidence_inventory=inventory, checks=checks, unselected_evidence_ids=unused)
    assessed = _assess_selection(model, selection, observed['scope_descriptor']['configuration_id'],
                                 _for_readiness=True, additional=additional)
    replaced = _replace_runs(model, assessed, evaluation['replacements'], additional=additional)
    subjects, diagnostics = _subject_results(model, aggregation['subjects'], replaced,
                                             aggregation['input_binding'])
    assignments = _assignments(subjects, assessed, grouped, slots, records)
    aggregation.update(replacement_assessment=replaced,
        replacement_assessment_sha256=canonical_json_sha256(replaced),
        subjects=subjects, diagnostics=diagnostics)
    observed['aggregation_sha256'] = canonical_json_sha256(aggregation)
    return _seal(observed), assignments


def _evidence(run, ids, records):
    actual = {item['evidence_id']: item for item in run['evidence']}
    evidence = []
    for identity in ids:
        if identity not in actual:
            raise ModelError('external_run_not_selected')
        item = actual[identity]
        record = records[identity].data
        evidence.append(dict(evidence_id=identity, record_sha256=item['artifact_sha256'],
            producer=record['producer'], produced_at=record['produced_at'],
            result=item['result'], freshness=item['freshness']))
    return evidence


def _assignments(subjects, assessed, grouped, slots, records):
    """Report exactly the active union and keep effective predecessors for audit."""
    checks = {_key(check): check for subject in subjects for check in subject['checks']}
    runs = {(key, run['run_id']): run for key, check in checks.items() for run in check['active_runs']}
    expected = {key: set(check['effective_expected_run_ids']) for key, check in checks.items()}
    old = {}
    broken = set()
    for key, check in checks.items():
        for replacement in check['replacements']:
            if not replacement['effective']:
                broken.add(key)
                continue
            old[key, replacement['decision']['replaced_run_id']] = replacement
    history = {}
    if old:
        for check in assessed['checks']:
            key = _key(check)
            for run in check['runs']:
                identity = key, run['run_id']
                if identity in old:
                    history[identity] = run
    reasons = {run['reason'] for run in runs.values() if run['run_result'] != 'passed'}
    if broken:
        reasons.add('replacement_binding_changed')
    rows, superseded = [], []
    for digest, slot in slots.items():
        key = _key(slot['key'])
        run_id = slot['run_id']
        ids = grouped[digest]
        if run_id not in expected[key] and not ids:
            continue
        row = dict(slot_sha256=digest, key=slot['key'], run_id=run_id)
        replacement = old.get((key, run_id))
        if replacement is not None:
            # The native decision has already checked the complete old set,
            # including stored records, and the transitive terminal observations.
            superseded.append(dict(row, machine_verified=False,
                evidence=_evidence(history[key, run_id], ids, records),
                evidence_set_sha256=replacement['actual_evidence_set_sha256'],
                terminal_run_ids=replacement['terminal_run_ids']))
            continue
        run = runs.get((key, run_id))
        if run is None:
            raise ModelError('external_run_not_active')
        result, reason = run['run_result'], run['reason']
        if not ids:
            result, reason = 'incomplete', 'external_run_evidence_missing'
        elif key in broken and result == 'passed':
            result, reason = 'incomplete', 'replacement_binding_changed'
        if result != 'passed':
            reasons.add(reason)
        rows.append(dict(row, evidence=_evidence(run, ids, records),
                         machine_verified=result == 'passed', result=result, reason=reason))
    if not rows:
        raise ModelError('external_run_evidence_missing')
    return dict(assignments=rows, superseded=superseded, reasons=sorted(reasons))
