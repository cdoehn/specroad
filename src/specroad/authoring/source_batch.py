"""Select changed imports before handing ordinary rows to the native batch compiler."""
import re

from ..changes.request_ids import AuthoringError
from ..changes.update_preview import preview_update
from ..model.canonical import canonical_json_bytes as jcs, canonical_json_sha256
from ..model.paths import PathClass, classify_path
from .code_inputs import CodeInputs
from .compact_batch import compile_batch
from .inputs import normalize_artifact_create_input
from .source_sections import FORMAT, INVENTORY, SECTION, observe, require, resolve, validate


class SectionConflict(AuthoringError):
    def __init__(self, report):
        super().__init__('source_map_needs_review', pointer='/source_map/entries', exit_code=6)
        self.report = report

    def diagnostic(self):
        return {**super().diagnostic(), 'source_map': self.report}


def _inventory(source, digest):
    """Append distinct file states. References are zero-based and never renumbered."""
    original = source.get('extensions', {}).get(INVENTORY)
    states = []
    if INVENTORY in source.get('extensions', {}):
        require(type(original) is dict and set(original) == {'format_version', 'path', 'states', 'current'}
                and original['format_version'] == FORMAT and original['path'] == source['locator'])
        states = original['states']
        require(type(states) is list and all(type(v) is str and re.fullmatch('[a-f0-9]{64}', v) for v in states)
                and len(set(states)) == len(states) and type(original['current']) is int
                and 0 <= original['current'] < len(states))
    if digest is None:
        require(original is not None, '/source_map/source_id')
        return original
    if digest not in states:
        states = [*states, digest]
    return dict(format_version=FORMAT, path=source['locator'], states=states, current=states.index(digest))


def _known(artifacts, source, report):
    """An entry belongs to a single target within the given source."""
    entries, targets, conflicts = {}, {}, set()
    previous = source.get('extensions', {}).get(INVENTORY, {}).get('states', [])
    for owner in artifacts.values():
        for index, row in enumerate(owner.get('provenance', [])):
            extensions = row.get('extensions', {})
            if row.get('source_id') != source['id'] or SECTION not in extensions:
                continue
            data = extensions[SECTION]
            require(type(data) is dict and data.get('format_version') == FORMAT
                    and type(data.get('entry')) is str and type(data.get('snapshot')) is int
                    and 0 <= data['snapshot'] < len(previous) and type(data.get('region')) is dict
                    and data['region'].get('sha256') == row.get('content_sha256'))
            key = data['entry']
            identity = owner['id']
            if key in entries:
                conflicts.update(((key, identity), (key, entries[key])))
            if identity in targets:
                other = targets[identity][1]['extensions'][SECTION]['entry']
                conflicts.update(((key, identity), (other, identity)))
            entries[key] = identity
            targets[identity] = (index, row)
    if conflicts:
        report['entries'] = [dict(entry=k, target=i, status='needs_review', reason='duplicate_binding')
                             for k, i in sorted(conflicts)]
        raise SectionConflict(report)
    return entries, targets


def _proof(source_id, binding, snapshot, time):
    return dict(source_id=source_id, captured_at=time, content_sha256=binding['region']['sha256'],
                extensions={SECTION: dict(binding, snapshot=snapshot)})


def _candidate(row, artifacts, known, source, key):
    """Check all caller guards, including those on rows that will be omitted."""
    if row.get('command_id') == 'artifact.create':
        require(set(row) == {'command_id', 'as', 'artifact_type', 'fields'} and type(row['as']) is str
                and re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,63}', row['as']) and type(row['artifact_type']) is str)
        fields = normalize_artifact_create_input(row['artifact_type'], row['fields']).fields
        require('provenance' not in fields)
        if key not in known:
            return None, True
        owner = artifacts[known[key]]
        if (row['artifact_type'] != owner['artifact_type']
                or any(k not in owner or jcs(v) != jcs(owner[k]) for k, v in fields.items())):
            raise AuthoringError('source_map_guarded_update_required', exit_code=6)
        return owner, False
    require(row.get('command_id') == 'artifact.update' and {'patch', 'target'} <= row.keys()
            and not row.keys() - {'command_id', 'target', 'patch', 'expected_revision', 'expected_sha256'})
    owner = artifacts.get(row['target'])
    require(owner is not None and owner['id'] != source['id'])
    preview = preview_update(owner, dict(op='update', **{k: v for k, v in row.items() if k != 'command_id'}))
    require(jcs(preview.candidate.get('provenance')) == jcs(owner.get('provenance')), '/operations/provenance')
    return owner, preview.changed


def _request_digest(intent, digest):
    return canonical_json_sha256(dict(intent=intent, file_sha256=digest))


def _source_path(source, path):
    # A mapped import must never invalidate its own original by publishing the plan.
    require(classify_path(path, source.configuration) in (PathClass.UNMANAGED, PathClass.ATTACHMENT),
            '/source_map/path')
    return path


def _original(source, inputs, path):
    return inputs.read(_source_path(source, path))


def verify_replay(intent, source, recorded):
    """Only a confirmed native request with the same input and original bytes may replay."""
    mapping = intent['source_map']
    validate(mapping)
    _, digest = _original(source, CodeInputs(source.boundary), mapping['path'])
    guard = recorded[0]
    if (guard.get('op') != 'update' or guard.get('target') != mapping['source_id']
            or not guard.get('patch') or guard['patch'][0].get(FORMAT) != _request_digest(intent, digest)):
        raise AuthoringError('request_operations_conflict', exit_code=6)


def section_guards(operations):
    """Only explicit locator tests carry the source-map publication contract."""
    for operation in operations:
        if operation['op'] != 'update':
            continue
        for guard in operation['patch']:
            if FORMAT not in guard or guard.get('op') != 'test' or guard.get('path') != '/locator':
                continue
            require(type(guard[FORMAT]) is str and re.fullmatch('[a-f0-9]{64}', guard[FORMAT]))
            yield operation['target'], guard['value']


def bind_saved_sections(source, inputs, operations, target):
    """Recheck only originals named by a guard and the validated source inventory."""
    owners = None
    for identity, path in section_guards(operations):
        if owners is None:
            owners = {item['id']: item for item in target.artifacts}
        owner = owners.get(identity)
        require(owner and owner['artifact_type'] == 'source' and owner['locator'] == path)
        inventory = _inventory(owner, None)
        digest = inventory['states'][inventory['current']]
        inputs.bind_original(_source_path(source, path), digest)


def _compare(rows, mapping, by_target, artifacts, source, regions, report):
    """No clock, identity allocation or write operations while matching inputs."""
    known, slots = _known(artifacts, source, report)
    digest = report['file_sha256']
    migrating = 'migration' in mapping
    pending = []
    for row in rows:
        require(type(row) is dict, '/operations')
        target = '@' + row['as'] if type(row.get('as')) is str else row.get('target')
        require(type(target) is str and target in by_target, '/operations')
        key = by_target.pop(target)
        observed, binding = observe(mapping, regions, key)
        report['entries'].append(observed)
        owner, content_changed = _candidate(row, artifacts, known, source, key)
        if owner is not None:
            observed['target'] = owner['id']
        if binding is None:
            continue
        slot = slots.get(observed['target'])
        if ((key in known and known[key] != observed['target'])
                or (slot and slot[1]['extensions'][SECTION]['entry'] != key)):
            observed.update(status='needs_review', reason='identity_conflict')
            continue
        old = slot[1]['extensions'][SECTION] if slot else {}
        previous = {k: v for k, v in old.items() if k != 'snapshot'}
        differences = [k for k in ('region', 'parents', 'dependencies', 'method') if previous.get(k) != binding[k]]
        proof_changed = jcs(previous) != jcs(binding)
        if migrating:
            from .source_migration import migration_status
            require(row['command_id'] == 'artifact.update' and row['patch'] == [], '/operations')
            problem = migration_status(owner, mapping, digest, observed, slot, proof_changed)
            if problem:
                observed.update(status='needs_review', reason=problem)
                continue
            report['migration'][observed['migration']] += 1
        observed.update(status='content_changed' if content_changed else
                        'provenance_only' if proof_changed else 'unchanged', changed_inputs=differences)
        if not (proof_changed or content_changed):
            continue
        if row['command_id'] == 'artifact.create' and owner is not None:
            observed.update(status='needs_review', reason='guarded_update_required')
            continue
        pending.append((row, owner, slot, binding if proof_changed else None))
    if any(entry['status'] == 'needs_review' for entry in report['entries']):
        raise SectionConflict(report)
    return pending


def _entry_row(row, owner, slot, binding, *, source_id, snapshot, time):
    if binding is None:
        return row
    proof = _proof(source_id, binding, snapshot, time)
    if owner is None:
        return dict(row, fields=dict(row['fields'], provenance=[proof]))
    history = list(owner.get('provenance', []))
    if slot:
        history[slot[0]] = proof
    else:
        history.append(proof)
    return dict(row, patch=[*row['patch'], dict(op='add', path='/provenance', value=history)])


def _source_row(intent, source, inventory, report):
    mapping = intent['source_map']
    digest = report['file_sha256']
    # RFC 6902 keeps the extra digest passive but covered by the operation hash.
    guard = dict(op='test', path='/locator', value=mapping['path'])
    guard[FORMAT] = _request_digest(intent, digest)
    patch = [guard]
    if report['inventory_changed']:
        extensions = {**source.get('extensions', {}), INVENTORY: inventory}
        patch.append(dict(op='add', path='/extensions', value=extensions))
    return dict(command_id='artifact.update', target=source['id'], expected_revision=source['revision'], patch=patch)


def compile_sections(intent, sources, actor, time):
    require(set(intent) == {'command_id', 'operations', 'source_map'})
    mapping = intent['source_map']
    by_target = validate(mapping)
    rows = intent['operations']
    require(type(rows) is list and len(rows) == len(by_target), '/operations')
    artifacts = {a['id']: a for a in sources.model.artifacts}
    source = artifacts.get(mapping['source_id'])
    require(source is not None and source['artifact_type'] == 'source' and source['locator'] == mapping['path']
            and not {'content_sha256', 'excerpt'} & source.keys(), '/source_map/source_id')
    raw, digest = _original(sources.source, sources.code_inputs, mapping['path'])
    inventory = _inventory(source, digest)
    regions = resolve(raw, mapping['regions'])
    changed = inventory != source.get('extensions', {}).get(INVENTORY)
    report = dict(format_version=FORMAT, source_id=source['id'], file_sha256=digest,
                  inventory_changed=changed, entries=[])
    migrating = 'migration' in mapping
    if migrating:
        report['migration'] = dict(method=mapping['migration'], attach=0, already_bound=0)
    pending = _compare(rows, mapping, by_target, artifacts, source, regions, report)
    if not pending and not changed:
        return [], report
    first = _source_row(intent, source, inventory, report)
    selected = [_entry_row(*item, source_id=source['id'], snapshot=inventory['current'], time=time)
                for item in pending]
    operations = compile_batch([first, *selected], sources, actor, time)
    created = iter(op['artifact']['id'] for op in operations if op['op'] == 'create')
    for entry in report['entries']:
        if entry['target'].startswith('@'):
            entry['target'] = next(created)
    return operations, report
