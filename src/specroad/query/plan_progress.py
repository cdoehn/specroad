"""Current read-only checkbox progress, preserving complete source binding."""
from ..graph.plan_progress import plan_progress
from ..storage.project import ProjectSource
from ._plan_observation import observe_plan


def read_plan_progress(root, target, *, summary_only=False):
    return _read_plan_progress(ProjectSource(root), target, summary_only=summary_only)


def _read_plan_progress(source, target, *, summary_only=False):
    return observe_plan(source, lambda values: plan_progress(values, target, summary_only=summary_only),
                        validation_scope='current_project_plan_checkbox_progress',
                        include_sources=not summary_only)
