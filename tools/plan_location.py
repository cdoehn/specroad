"""Locate verification inputs without rewriting historical path attestations."""
import stat
from pathlib import Path


SPEC_PATH = 'docs/specification/SpecRoad_Specification.md'
OLD_SPEC_PATH = 'docs/specification/SpecRoad_Spezifikation.md'
PLAN_PATH = 'docs/development/implementation/SpecRoad_Implementation_Plan.md'
OLD_PLAN_PATH = 'docs/development/implementation/SpecRoad_Implementierungsplan.md'
LEGACY_PLAN_PATH = 'docs/implementation/SpecRoad_Implementierungsplan.md'
ARCHIVED_PLAN_PATH = 'docs/development/archive/implementation/SpecRoad_Implementation_Plan.md'
OLD_ARCHIVED_PLAN_PATH = 'docs/development/archive/implementation/SpecRoad_Implementierungsplan.md'


def unique_input(root, names, label):
    """Check all allowed spellings, including links in intermediate components."""
    found = None
    for name in names:
        path = Path(root)
        for part in Path(name).parts:
            path = path / part
            try:
                mode = path.lstat().st_mode
            except FileNotFoundError:
                break
            if stat.S_ISLNK(mode):
                raise ValueError(f'Linked {label} input')
        else:
            if found is not None:
                raise ValueError(f'Ambiguous {label} locations')
            if not stat.S_ISREG(mode):
                raise ValueError(f'Invalid {label} input')
            found = path
    return found


def specification_file(root):
    return unique_input(root, (SPEC_PATH, OLD_SPEC_PATH), 'specification') or Path(root) / SPEC_PATH


def progress_file(root):
    # A live plan supersedes the completed plan archived alongside it.
    active = unique_input(root, (PLAN_PATH, OLD_PLAN_PATH, LEGACY_PLAN_PATH), 'implementation-plan')
    archived = unique_input(root, (ARCHIVED_PLAN_PATH, OLD_ARCHIVED_PLAN_PATH), 'archived plan')
    return active or archived or Path(root) / PLAN_PATH
