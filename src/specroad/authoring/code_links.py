"""CLI authoring for H.1–H.3. All writes are compiled to ordinary native operations."""
from .code_qualification import code_reader
from hashlib import sha256

from ..changes._common import _reference
from ..changes.request_ids import AuthoringError
from ..model.paths import artifact_path, project_path
from ..storage.record_artifact import read_record_artifact
from ..verification._code_reference_sources import read_file_source, read_git_source
from ..verification._code_selection_cursor import stored_line_span
from ..verification._code_selection_hash import normalized_text, selection_digest, selection_utf8
from ..verification.code_reference_state import assess_code_reference



def _record(project, target):
    path = artifact_path('code_ref', target, project.configuration.id_prefix)
    return read_record_artifact(project, path, expected_type='code_ref')


def observe(project, target, git_commit=None):
    record = _record(project, target)
    reader = code_reader(project.boundary, record.data, git_commit)
    report = assess_code_reference(reader, record).data
    if _record(project, target).source_bytes != record.source_bytes:
        raise AuthoringError('code_reference_record_changed', exit_code=6)
    return record.data, report


def summary(project, target, git_commit=None):
    value, report = observe(project, target, git_commit)
    source = report['source']
    return dict(format_version='code-ref-check-v1', id=target, revision=value['revision'],
                path=value['path'], state=report['state'], reason=report['reason'],
                diagnostics=report['diagnostics'], new_position=report['new_position'],
                file_sha256=source['file_sha256'] if source else None, git_commit=report['git_commit'])


def _selection(raw, start, end, encoding):
    if type(start) is not int or type(end) is not int or not 1 <= start <= end:
        raise AuthoringError('code_reference_inclusive_range_required')
    text = normalized_text(raw, encoding)
    left, right, _ = stored_line_span(text, start, end)
    if left is None or right is None:
        raise AuthoringError('code_reference_range_outside_file', exit_code=3)
    return dict(start_line=start, end_line=end, encoding=encoding,
                selection_sha256=selection_digest(selection_utf8(text[left:right])))


_LINK_TYPES = {'requirement': 'implemented_by', 'verification': 'references', 'test': 'references'}
_REFRESH_PATHS = {'/file_sha256', '/selection_sha256', '/git_commit', '/git_blob',
                  '/encoding', '/start_line', '/end_line', '/anchor', '/start_byte', '/byte_count'}


def is_capture(operations):
    first, *links = operations
    if first['op'] != 'create' or first['artifact']['artifact_type'] != 'code_ref':
        return False
    target = first['artifact']['id']
    return all(op['op'] == 'relation_add' and op['relation']['target'] == target
               and _LINK_TYPES.get(_reference(op['source'], '/source').artifact_type) == op['relation']['type']
               for op in links)


def is_refresh(operation):
    if (operation['op'] != 'update' or 'expected_revision' not in operation
            or _reference(operation['target'], '/target').artifact_type != 'code_ref'):
        return False
    marker = {'op': 'test', 'path': '/artifact_type', 'value': 'code_ref'}
    return marker in operation['patch'] and all(
        item == marker or (item['op'] in ('add', 'replace', 'test') and item['path'] in _REFRESH_PATHS)
        for item in operation['patch'])


def capture(intent, sources, actor, time, recorded):
    from .compact_batch import compile_batch
    if set(intent) - {'command_id','path','start_line','end_line','links','git_commit'} or 'path' not in intent:
        raise AuthoringError('invalid_code_reference_capture')
    path = project_path(intent['path'])
    ranged = 'start_line' in intent or 'end_line' in intent
    fields = dict(path=path, title=path, reference_kind='line_range' if ranged else 'file')
    commit = intent.get('git_commit')
    if recorded is None:
        reader = code_reader(sources.source.boundary, fields, commit)
        if commit is None:
            raw = read_file_source(reader, fields)
        else:
            raw, fields['git_commit'], fields['git_blob'] = read_git_source(reader, fields)
        fields['file_sha256'] = sha256(raw).hexdigest()
        if commit is None:
            sources.code_inputs.bind(path, fields['file_sha256'])
        if ranged:
            fields.update(_selection(raw, intent.get('start_line'), intent.get('end_line'), 'utf-8'))
    else:
        if not recorded or recorded[0].get('op') != 'create' or recorded[0]['artifact']['artifact_type'] != 'code_ref':
            raise AuthoringError('request_operations_conflict', exit_code=6)
        original = recorded[0]['artifact']
        fields['file_sha256'] = original['file_sha256']
        if ranged:
            fields.update(start_line=intent.get('start_line'), end_line=intent.get('end_line'),
                          encoding='utf-8', selection_sha256=original.get('selection_sha256'))
        if commit is not None:
            fields.update(git_commit=commit, git_blob=original.get('git_blob'))
    rows = [dict(command_id='artifact.create', artifact_type='code_ref', fields=fields, **{'as':'ref'})]
    links = intent.get('links', [])
    if type(links) is not list:
        raise AuthoringError('code_reference_link_list_required')
    seen = set()
    for source in links:
        kind = _reference(source, '/links').artifact_type
        if kind not in _LINK_TYPES or source in seen:
            raise AuthoringError('invalid_or_duplicate_code_reference_link', pointer='/links')
        seen.add(source)
        rows.append(dict(command_id='relation.add', source=source, target='@ref',
                         type=_LINK_TYPES[kind]))
    return compile_batch(rows, sources, actor, time, recorded=recorded)


def _refresh_fields(value, report, reader, intent):
    state = report['state']
    manual = 'accept_file_sha256' in intent
    ranged = 'start_line' in intent or 'end_line' in intent
    if state == 'missing' or state == 'stale' and not manual:
        raise AuthoringError('code_reference_review_required', exit_code=6)
    observed = report['source']['file_sha256']
    fields = {'file_sha256': observed}
    if manual:
        if intent['accept_file_sha256'] != observed:
            raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
        kind = value['reference_kind']
        if kind not in ('file', 'line_range') or ranged != (kind == 'line_range'):
            raise AuthoringError('explicit_code_reference_range_required')
        if ranged:
            raw = (read_git_source(reader, value)[0] if report['git_commit'] else read_file_source(reader, value))
            if sha256(raw).hexdigest() != observed:
                raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
            fields.update(_selection(raw, intent.get('start_line'), intent.get('end_line'), value['encoding']))
    elif ranged:
        raise AuthoringError('explicit_file_hash_required_for_reselection')
    elif state == 'relocated':
        position = report['new_position']
        if value['reference_kind'] == 'line_range':
            fields.update(position)
        else:
            anchor = value['anchor']
            key = 'start_line' if anchor['mode'] == 'text' else 'start_byte'
            fields['anchor'] = {**anchor, key:position[key]}
            fields.update({k:v for k,v in position.items() if k in value})
    if 'git_commit' in intent:
        fields['git_commit'] = report['git_commit']
        fields['git_blob'] = report['source']['git_blob']
    return fields


_GUARD_FIELDS = {'accept_file_sha256': 'file_sha256', 'start_line': 'start_line',
                 'end_line': 'end_line', 'git_commit': 'git_commit'}


def _refresh_tests(intent):
    tests = [dict(op='test', path='/artifact_type', value='code_ref')]
    tests.extend(dict(op='test', path='/' + field, value=intent[key])
                 for key, field in _GUARD_FIELDS.items() if key in intent)
    return tests


def refresh_intent(operation):
    """Recover the explicit H.4 inputs from a guarded proposal operation."""
    guards = {item['path']: item['value'] for item in operation['patch'] if item['op'] == 'test'}
    return dict(target=operation['target'], expected_revision=operation['expected_revision'],
                **{key: guards['/' + field] for key, field in _GUARD_FIELDS.items() if '/' + field in guards})


def observed_refresh(value, report, reader, intent):
    from ..changes.update_inputs import normalize_artifact_update_input
    fields = _refresh_fields(value, report, reader, intent)
    patch = [dict(op='replace' if key in value else 'add', path='/'+key, value=new)
             for key, new in fields.items() if value.get(key) != new]
    return normalize_artifact_update_input(value, patch=patch + _refresh_tests(intent),
                                           expected_revision=intent['expected_revision']).data


def refresh(intent, sources, recorded):
    allowed = {'command_id','target','expected_revision','accept_file_sha256','start_line','end_line','git_commit'}
    if set(intent) - allowed or not {'target','expected_revision'} <= intent.keys():
        raise AuthoringError('guarded_code_reference_refresh_required')
    target, revision = intent['target'], intent['expected_revision']
    if type(revision) is not int or revision < 1:
        raise AuthoringError('positive_code_reference_revision_required', pointer='/expected_revision')
    if recorded is not None:
        if len(recorded) != 1 or recorded[0].get('op') != 'update':
            raise AuthoringError('request_operations_conflict', exit_code=6)
        op = recorded[0]
        if (op['target'] != target or op.get('expected_revision') != revision or
                [item for item in op['patch'] if item['op'] == 'test'] != _refresh_tests(intent)):
            raise AuthoringError('request_operations_conflict', exit_code=6)
        return recorded
    value, report = observe(sources.source, target, intent.get('git_commit'))
    if value['revision'] != revision:
        raise AuthoringError('code_reference_revision_changed', pointer='/expected_revision', exit_code=6)
    reader = code_reader(sources.source.boundary, value, intent.get('git_commit'))
    operation = observed_refresh(value, report, reader, intent)
    if report['source_kind'] == 'file':
        sources.code_inputs.bind(value['path'], report['source']['file_sha256'])
    return [operation]
