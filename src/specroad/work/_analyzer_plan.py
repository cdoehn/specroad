"""One sealed-selection validator for legacy and native Plan Work contracts."""
from ..model.paths import artifact_path
from ..analyzers._plan_context import is_plan_id, default_fields
from ..analyzers._values import hash_value, require, shape
from ._data_contract import _require


def check_selection(data, control):
    supplied = control['supplied']
    _require(all(data[key] == supplied[key] for key in ('analyzers','settings','extensions')))
    if control['format_version'] == 'analyzer-work-request-v3':
        check_work_context(data, supplied['context'])
    else:
        _require(data['context']['resources'] == supplied['context'])
    groups = {}
    for subject in data['subjects']:
        groups.setdefault(subject['artifact_id'],set()).add(subject['field_pointer'])
    _require(all(fields == set(default_fields(identity) if control['field_pointers'] is None
        else control['field_pointers']) for identity,fields in groups.items()))
    if control['subject_ids'] is not None:
        _require(set(groups) == set(control['subject_ids']))


def check_work_context(data, supplied):
    """Check sealed v3 membership without reading a saved path or claiming freshness."""
    resources = data['context']['resources']
    originals = {row['resource_id']:row for row in supplied}
    require(all(row in resources for row in supplied), 'analyzer_work_context_mismatch')
    native = [row for row in resources if row['resource_id'] not in originals]
    selected = {s['artifact_id'] for s in data['subjects'] if is_plan_id(s['artifact_id'])}
    covered = set()
    for row in native:
        value = row['value']
        shape(value, ('format_version','plan_id','path','size','byte_sha256','artifact_ids'))
        require(value['format_version'] == 'plan-source-context-v1', 'analyzer_plan_context_version')
        owner = value['plan_id']
        require(is_plan_id(owner) and owner.split('-')[1] == 'IPLAN', 'analyzer_plan_context_owner')
        require(row['resource_id'] == 'plan-source:' + owner, 'analyzer_plan_context_identity')
        require(value['path'] == artifact_path('implementation_plan', owner, owner.split('-')[0]),
                'analyzer_plan_context_path')
        require(type(value['size']) is int and value['size'] > 0, 'analyzer_plan_context_size')
        hash_value(value['byte_sha256'], '/byte_sha256')
        members = value['artifact_ids']
        require(type(members) is list and bool(members) and all(is_plan_id(v) for v in members),
                'analyzer_plan_context_members')
        require(members == sorted(set(members)) and not covered.intersection(members)
                and set(members) <= selected, 'analyzer_plan_context_members')
        require(all(v.split('-')[0] == owner.split('-')[0]
                and (v == owner or v.split('-')[1] == 'PENTRY') for v in members),
                'analyzer_plan_context_owner')
        covered.update(members)
    require(covered == selected, 'analyzer_plan_context_coverage')
