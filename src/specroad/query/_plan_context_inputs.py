"""Original-byte and selection guards for every planning-context delivery."""
from ..model.errors import ModelError
from ..storage.resource_discovery import current_model_paths
from .show import _preflight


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
