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
    rows = _assignments(subjects, grouped, slots, records)
    aggregation.update(replacement_assessment=replaced,
        replacement_assessment_sha256=canonical_json_sha256(replaced),
        subjects=subjects, diagnostics=diagnostics)
    observed['aggregation_sha256'] = canonical_json_sha256(aggregation)
    return _seal(observed), rows


def _assignments(subjects, grouped, slots, records):
    """Match actual active observations, including every negative in a shared run."""
    checks = {_key(check): check for subject in subjects for check in subject['checks']}
    runs = {(key, run['run_id']): run for key, check in checks.items() for run in check['active_runs']}
    expected = {key: set(check['effective_expected_run_ids']) for key, check in checks.items()}
    rows = []
    for digest, slot in slots.items():
        key = _key(slot['key'])
        run_id = slot['run_id']
        ids = grouped[digest]
        if run_id not in expected[key] and not ids:
            continue
        run = runs.get((key, run_id))
        if run is None:
            raise ModelError('external_run_not_active')
        actual = {item['evidence_id']: item for item in run['evidence']}
        if any(identity not in actual for identity in ids):
            raise ModelError('external_run_not_selected')
        evidence = []
        for identity in ids:
            item = actual[identity]
            record = records[identity].data
            evidence.append(dict(evidence_id=identity, record_sha256=item['artifact_sha256'],
                producer=record['producer'], produced_at=record['produced_at'],
                result=item['result'], freshness=item['freshness']))
        rows.append(dict(slot_sha256=digest, key=slot['key'], run_id=run_id, evidence=evidence,
            machine_verified=bool(ids) and run['run_result'] == 'passed',
            result=run['run_result'] if ids else 'incomplete',
            reason=run['reason'] if ids else 'external_run_evidence_missing'))
    if not rows:
        raise ModelError('external_run_evidence_missing')
    return rows
