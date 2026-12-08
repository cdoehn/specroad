"""Ordered proposal operation inputs and exact idempotent batch comparison."""
import re

from ..changes.values import ChangeOperation
from ..model.errors import ModelError
from .values import ProposalError, require


def unpack(document, *, indexed=False):
    require(type(document) is dict and set(document) == {'format_version', 'operation', 'explanation'}
            and document['format_version'] == 'proposal-operation-v1', 'proposal_operation_input_required')
    try:
        operation = ChangeOperation(document['operation'])
    except ModelError as error:
        if not indexed:
            raise
        raise ProposalError(error.reason, pointer='/operation' + error.pointer,
                            exit_code=getattr(error, 'exit_code', 3)) from error
    return operation.data, document['explanation']


def at_item(index, error, pointer=''):
    suffix = error.pointer
    if pointer == '/explanation' and (suffix == '/0' or suffix.startswith('/0/')):
        suffix = suffix[2:]
    return ProposalError(error.reason, pointer=f'/{index}' + pointer + suffix,
                         exit_code=getattr(error, 'exit_code', 3))


def batch_inputs(documents):
    require(type(documents) is list and documents, 'proposal_batch_nonempty_array_required')
    operations, explanations = [], []
    for index, document in enumerate(documents):
        try:
            operation, explanation = unpack(document, indexed=True)
        except ModelError as error:
            raise at_item(index, error) from error
        operations.append(operation)
        explanations.append(explanation)
    return operations, explanations


def bind_batch_plan(planner, model, template, existing, appended):
    try:
        return planner(model, existing + appended, template)
    except ModelError as error:
        # A native operation index includes the pre-existing proposal prefix.
        match = re.match(r'^/operations/(\d+)(/.*)?$', error.pointer or '')
        index = int(match[1]) if match else getattr(error, 'operation_index', None)
        if type(index) is int and len(existing) <= index < len(existing) + len(appended):
            suffix = (match[2] or '') if match else ''
            raise ProposalError(error.reason, pointer=f'/{index - len(existing)}/operation' + suffix,
                                exit_code=getattr(error, 'exit_code', 3)) from error
        raise


def matches_batch(record, changed, documents):
    if not changed or type(documents) is not list or len(changed) != len(documents):
        return False
    rows = record['changes'][-len(changed):]
    operations = record['change_plan']['operations'][-len(changed):]
    expected = [dict(format_version='proposal-operation-v1', operation=op,
                     explanation={k: v for k, v in row.items() if k not in ('change_id', 'targets')})
                for row, op in zip(rows, operations)]
    from ..model.canonical import canonical_json_bytes
    return [row['change_id'] for row in rows] == changed and canonical_json_bytes(expected) == canonical_json_bytes(documents)
