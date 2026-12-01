"""Preserve observed domain facts when complete result delivery fails."""
from dataclasses import replace
from .results import failed_result


def delivery_failure(outcome, kind):
    failure = failed_result(outcome.command, kind, "Result delivery could not be confirmed.")
    return replace(outcome, status=failure.status, failure=kind, complete=False,
        result=None, result_ref=None, partial_scope=None, continuation=None,
        diagnostics=(*outcome.diagnostics, *failure.diagnostics),
        details={**outcome.details, 'delivery_failure': {'original_status': outcome.status.value,
            'result_ref': None if outcome.result_ref is None else outcome.result_ref.as_dict()}})
