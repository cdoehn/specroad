"""Expand ordered authoring rows into ordinary ChangeOperations before one native fold."""
import re
from types import SimpleNamespace

from ..changes.request_ids import AuthoringError
from ..model.errors import ModelError
from ..model.identity_values import artifact_identity
from ..model.relation_identity import relation_identity

_ACTIONS = {'artifact.create', 'artifact.update', 'relation.add', 'relation.remove', 'relation.replace'}


def _rows(row, aliases):
    if type(row) is not dict or type(row.get('command_id')) is not str or row['command_id'] not in _ACTIONS:
        raise AuthoringError('batch_operation_required')
    row = dict(row)
    action = row['command_id']
    named = 'as' in row
    alias = row.pop('as', None)
    if named and (action != 'artifact.create' or type(alias) is not str
            or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', alias) or alias in aliases):
        raise AuthoringError('invalid_or_duplicate_batch_alias', pointer='/as')
    for key in ('source', 'target'):
        value = row.get(key)
        if key in row and type(value) is not str:
            raise AuthoringError('artifact_reference_required', pointer='/' + key)
        if isinstance(value, str) and value.startswith('@'):
            if value[1:] not in aliases:
                raise AuthoringError('unknown_batch_alias', pointer='/' + key)
            row[key] = aliases[value[1:]]
    if action == 'artifact.update' and ('options' in row or 'patch' not in row):
        raise AuthoringError('batch_json_patch_required', pointer='/patch')
    if action != 'relation.replace':
        return alias, [row]
    required = {'source', 'relation_id', 'expected_sha256', 'reason', 'type', 'target'}
    if not required <= row.keys() or row.keys() - required - {'command_id', 'rationale', 'position'}:
        raise AuthoringError('invalid_relation_replacement')
    remove = {k: row[k] for k in ('source', 'relation_id', 'expected_sha256', 'reason')}
    add = {k: row[k] for k in ('source', 'type', 'target', 'rationale', 'position') if k in row}
    return None, [dict(command_id='relation.remove', **remove), dict(command_id='relation.add', **add)]


def compile_batch(rows, sources, actor, time, *, recorded=None):
    from .native_intents import compile_intent

    if type(rows) is not list or not rows:
        raise AuthoringError('nonempty_batch_required', pointer='/operations')
    aliases, operations = {}, []
    working = SimpleNamespace(source=sources.source)
    if recorded is None:
        working.identities, working.relations = sources.identities, sources.relations
        working.artifacts_by_id = {v['id']: v for v in sources.model.artifacts}
    for index, row in enumerate(rows):
        try:
            alias, intents = _rows(row, aliases)
            for item in intents:
                pos = len(operations)
                prior = None if recorded is None else recorded[pos:pos + 1]
                op, = compile_intent(item, working, actor, time, recorded=prior)
                if op['op'] == 'create':
                    value = op['artifact']
                    if alias is not None:
                        aliases[alias] = value['id']
                    if recorded is None:
                        working.identities = working.identities.reserve(artifact_identity(value))
                        working.artifacts_by_id[value['id']] = value
                if op['op'] == 'relation_add' and recorded is None:
                    working.relations = working.relations.reserve(relation_identity(op['relation']))
                operations.append(op)
        except ModelError as error:
            raise AuthoringError(error.reason, pointer=f'/operations/{index}' + error.pointer,
                                 exit_code=getattr(error, 'exit_code', 3)) from error
    if recorded is not None and len(operations) != len(recorded):
        raise AuthoringError('request_operations_conflict', exit_code=6)
    return operations
