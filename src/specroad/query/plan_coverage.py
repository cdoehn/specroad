"""Observe explicit stored plan scopes against all current original carriers."""
from ..graph.plan_coverage import plan_coverage
from ..storage.project import ProjectSource
from ._plan_observation import observe_plan


def read_plan_coverage(root, plan_ids, *, configuration_id=None):
    return _read_plan_coverage(ProjectSource(root), plan_ids, configuration_id=configuration_id)


def _read_plan_coverage(source, plan_ids, *, configuration_id=None):
    return observe_plan(source, lambda values: plan_coverage(values, plan_ids,
        configuration_id=configuration_id), validation_scope='current_project_explicit_plan_coverage')
