"""The complete native source inventory shared by return transport boundaries."""
from ..authoring._inspection_snapshot import InspectionSnapshot


def observe(root):
    return InspectionSnapshot(root, None, include_archive_objects=True, include_plan_sources=True)
