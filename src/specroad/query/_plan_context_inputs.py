"""Original-byte and selection guards for every planning-context delivery."""
from ..model.canonical import canonical_json_bytes
from ..model.errors import ModelError
from ..storage.resource_discovery import current_model_paths
from .show import _preflight


def _preview_number(value):
    if type(value) is not str or not value.isascii() or not value.isdigit():
        raise ModelError('plan_context_nonnegative_page_required')
    digits = value.lstrip('0') or '0'
    # No finite JCS number has more than 309 integral digits. Reject before
    # int() so the runtime's configurable conversion limit cannot decide the exit.
    if len(digits) > 309:
        raise ModelError('nonfinite_number')
    number = int(digits)
    # Reject precision loss before opening a Work store or reading the model.
    canonical_json_bytes(number)
    return number


def preview_numbers(options):
    """Use identical page values for live, sealed and resumed reads."""
    return (_preview_number(options.get('--offset', '0')),
            _preview_number(options.get('--limit', '100')))


def _page(offset, limit):
    if type(offset) is not int or type(limit) is not int or min(offset,limit)<0:
        raise ModelError('plan_context_nonnegative_page_required')


def _input_current(binding):
    if binding is None:return
    boundary,path,raw=binding
    try:actual=boundary.read_bytes(path)
    except FileNotFoundError as error:
        raise ModelError('query_input_changed',path=path) from error
    if actual!=raw:raise ModelError('query_input_changed',path=path)


def _current(source,names,originals):
    _preflight(source)
    if current_model_paths(source)!=names:
        raise ModelError('plan_observation_inventory_changed')
    for path,raw in originals.items():
        try: actual=source.boundary.read_bytes(path)
        except FileNotFoundError as error:
            raise ModelError('plan_observation_source_changed',path=path) from error
        if actual!=raw:raise ModelError('plan_observation_source_changed',path=path)
    if current_model_paths(source)!=names:
        raise ModelError('plan_observation_inventory_changed')
    source.check_current()
