"""Compare measured inputs and selection without modifying either evaluation."""
from ..model.canonical import canonical_json_sha256 as digest
from ..model.errors import ModelError
from ._required_keys import _key
from .check_inputs import PATH, read_inputs
from .evaluation import assess_evaluation_binding


class CheckEvaluation:
    """Verify all bytes and roles before considering a single named input."""
    def __init__(self, project_id, evaluation=None, inputs=None, input_roles=None):
        binding = assess_evaluation_binding(evaluation, inputs=inputs, input_roles=input_roles).data
        self.reasons = list(binding['reasons'])
        self.binding = {key: binding[key] for key in ('evaluation_id', 'evaluation_sha256',
            'state_sha256', 'binding_status', 'input_observation', 'reasons')}
        self.data = None if evaluation is None else evaluation.data
        self.runs, self.files, self.checks = {}, {}, {}
        self.replaced = set()
        if self.data is None:
            return
        self.runs = {_key(row): row['run_ids'] for row in self.data['required_runs']}
        self.replaced = {_key(row) for row in self.data['replacements']}
        self.files = {row['logical_path']: row for row in self.data['evaluated_subject']['manifest']}
        if not self.reasons and PATH in self.files:
            try:
                self.checks = read_inputs(inputs[PATH], project_id, self.runs,
                                          self.data['configuration_hash'])
            except ModelError as error:
                self.reasons.append(error.reason)
                self.binding.update(binding_status='incomplete', reasons=self.reasons)

    def conflicts_with(self, other):
        return (self.data is not None and other.data is not None
                and self.binding['evaluation_id'] == other.binding['evaluation_id']
                and self.binding['evaluation_sha256'] != other.binding['evaluation_sha256'])


def _differences(old, new):
    def index(entry):
        return {(tuple(part['path']), part['field']): part['sha256']
                for part in entry['components']}
    before, after = index(old), index(new)
    return [dict(path=list(path), field=field, before=before.get((path, field)),
                 after=after.get((path, field)))
            for path, field in sorted(before.keys() | after.keys())
            if before.get((path, field)) != after.get((path, field))]


def comparison(entry, current, original):
    """Explain transfer of one historical check. Even equivalent failures still fail."""
    key = _key(entry)
    path = [entry['relation_id']]
    measured = current.checks.get(key)
    mismatch = measured is not None and measured != entry
    changes = _differences(measured, entry) if mismatch else []
    reasons = ['current_check_inputs_mismatch'] if mismatch else []
    if original.data is None:
        return [*reasons, 'original_evaluation_required'], changes
    reasons.extend('original_' + reason for reason in original.reasons)
    if current.data is None:
        return ['evaluation_required'], changes
    if original.conflicts_with(current):
        reasons.append('evaluation_identity_conflict')
    for field, before, after in (
            ('subject_id', original.data['evaluated_subject']['subject_id'],
             current.data['evaluated_subject']['subject_id']),
            ('configuration_hash', original.data['configuration_hash'], current.data['configuration_hash']),
            ('run_ids', original.runs.get(key), current.runs.get(key))):
        if before != after:
            changes.append(dict(field=field, path=path, before=before, after=after))
            reasons.append(field + '_changed')
    if key in original.replaced:
        reasons.append('original_replacement_review_required')
    for name in sorted((original.files.keys() | current.files.keys()) - {PATH}):
        if original.files.get(name) != current.files.get(name):
            changes.append(dict(field='external_input', path=path + [name],
                                before=original.files.get(name), after=current.files.get(name)))
            reasons.append('external_input_changed')
    old = original.checks.get(key)
    if old is None:
        reasons.append('original_check_inputs_missing')
    elif digest(old) != digest(entry):
        reasons.append('check_inputs_changed')
        if old != measured:
            changes.extend(_differences(old, entry))
    if key not in current.checks:
        reasons.append('current_check_inputs_missing')
    return list(dict.fromkeys(reasons)), changes
