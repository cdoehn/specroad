"""Join authorized native Evidence to the independently resolved check inventory."""
from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from ._required_keys import KEY_FIELDS, _key


def expected_slots(selection, evaluation, target_sha256):
    """Only native required checks and their declared runs can open a slot."""
    if (evaluation is None or selection['evaluation_sha256'] != evaluation.sha256
            or selection['coverage']['coverage_status'] != 'ready'
            or selection['selection_status'] != 'selected'):
        raise ModelError('external_run_selection_unbound')
    required = selection['coverage']['required_set']
    descriptor = evaluation.data
    expected = {_key(row): set(row['run_ids']) for row in descriptor['required_runs']}
    for decision in descriptor['replacements']:
        expected[_key(decision)].update(decision['replacement_run_ids'])
    slots = {}
    for entry in required['required_checks']:
        key = {field: entry[field] for field in KEY_FIELDS}
        runs = expected.pop(_key(entry), ())
        if not runs:
            raise ModelError('external_run_slot_missing')
        for run_id in sorted(runs):
            request = dict(target_sha256=target_sha256, key=key, run_id=run_id)
            digest = canonical_json_sha256(request)
            if digest in slots:
                raise ModelError('external_run_slot_duplicate')
            slots[digest] = request
    if expected or not slots:
        raise ModelError('external_run_slot_unknown')
    return slots


def group_submissions(slots, observations, *, stored_ids):
    """Preserve all observations. Empty slots are never inferred from another run."""
    used = set(stored_ids)
    grouped = {digest: [] for digest in slots}
    for identity, digest in observations:
        if digest not in slots:
            raise ModelError('external_run_slot_unknown')
        if identity in used:
            raise ModelError('external_run_evidence_duplicate')
        used.add(identity)
        grouped[digest].append(identity)
    return {slot: tuple(sorted(ids)) for slot, ids in grouped.items()}
