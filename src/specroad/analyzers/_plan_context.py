"""Native Plan source metadata inside the existing passive analyzer context."""
from hashlib import sha256
from ..model.paths import artifact_path
from ..model.versions import PLAN_TYPES
from ._values import digest, hash_value, require, shape

DEFAULT_FIELDS = object()


def is_plan_id(identity):
    return type(identity) is str and len(identity.split('-', 2)) == 3 and identity.split('-', 2)[1] in ('IPLAN', 'PENTRY')


def default_fields(identity):
    return ('/description', '/title') if is_plan_id(identity) else ('/statement',)


def source_resources(source, records):
    groups = {}
    for record in records:
        value = record.data
        if value['artifact_type'] in PLAN_TYPES:
            owner = value.get('plan_id', value['id'])
            groups.setdefault(owner, []).append(record)
    resources = []
    for owner, members in sorted(groups.items()):
        path = artifact_path('implementation_plan', owner, owner.split('-')[0])
        require(all(r.path == path for r in members), 'analyzer_plan_source_mismatch')
        raw = source.read_plan_bytes(path)
        byte_hash = sha256(raw).hexdigest()
        require(all(getattr(r, 'carrier_sha256', None) == byte_hash for r in members),
                'analyzer_plan_source_changed', exit_code=6)
        value = dict(format_version='plan-source-context-v1', plan_id=owner,
            path=path, size=len(raw), byte_sha256=byte_hash,
            artifact_ids=sorted(r.identity.id for r in members))
        resources.append(dict(resource_id='plan-source:' + owner, value=value, sha256=digest(value)))
    return resources


def combined_context(supplied, native):
    if not native:
        return list(supplied)
    native_ids = {row['resource_id'] for row in native}
    require(all(type(row) is dict and row.get('resource_id') not in native_ids for row in supplied),
            'analyzer_plan_context_collision')
    names = [row.get('resource_id') for row in supplied]
    require(all(type(name) is str for name in names), 'analyzer_invalid_resource_id')
    require(names == sorted(set(names)), 'analyzer_sorted_unique_required', '/context/resources')
    # Full shapes and hashes remain checked by the native request reader.
    return sorted(list(supplied) + native, key=lambda row:row['resource_id'])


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
