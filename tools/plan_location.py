"""Locate the authoritative progress document in current and historical source trees."""
import os
from pathlib import Path


PLAN_PATH = 'docs/development/implementation/SpecRoad_Implementierungsplan.md'
LEGACY_PLAN_PATH = 'docs/implementation/SpecRoad_Implementierungsplan.md'
ARCHIVED_PLAN_PATH = 'docs/development/archive/implementation/SpecRoad_Implementierungsplan.md'


def progress_file(root):
    root = Path(root)
    current = root / PLAN_PATH
    legacy = root / LEGACY_PLAN_PATH
    if os.path.lexists(legacy):
        if os.path.lexists(current):
            raise ValueError('Ambiguous implementation-plan locations')
        return legacy
    archived = root / ARCHIVED_PLAN_PATH
    if os.path.lexists(current) or not os.path.lexists(archived):
        return current
    return archived
