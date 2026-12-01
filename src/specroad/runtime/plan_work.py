"""Scoped native control points for shared plan kernels, without a scheduler."""
from contextlib import contextmanager
from contextvars import ContextVar
from .control_points import PhaseBoundary

_current = ContextVar('plan_consumption', default=None)


@contextmanager
def measured_plan_work(call):
    token = _current.set(call)
    try:
        yield
    finally:
        _current.reset(token)


def boundary(phase, edge='end'):
    phase={'plan_scan':'graph_load','plan_projection':'graph_load',
           'plan_context_graph':'graph_views','plan_coverage':'graph_views',
           'plan_work_unit':'work_unit'}[phase]
    call = _current.get()
    return False if call is None else call.control(PhaseBoundary(phase, edge))['soft_budget_exceeded']
