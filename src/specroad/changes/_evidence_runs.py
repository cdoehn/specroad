"""Run-identity lookup for repeated checks against one immutable model."""
from .evidence import _run_history


def _conflicting_run_ids(state):
    bindings = {}
    conflicts = set()
    for artifact in state.values():
        if artifact['artifact_type'] != 'evidence':
            continue
        try:
            run = artifact['run_context']
            if run is None:
                continue
            key = run['run_id']
            subject = run['subject_id'], run['subject_state_sha256']
            if bindings.setdefault(key, subject) != subject:
                conflicts.add(key)
        except (KeyError, TypeError):
            # A TargetModel can still contain locally invalid records. Its native
            # reader and the ordered history check determine which error comes first.
            return None
    return conflicts


class RecordedRuns:
    """Compare existing records only, retaining the native conflict diagnostic."""

    def __init__(self, state):
        self._state = state
        self._conflicts = _conflicting_run_ids(state)

    @property
    def consistent(self):
        """Only a complete conflict-free index permits independent partitions."""
        return self._conflicts is not None and not self._conflicts

    def check(self, record):
        run = record['run_context']
        if run is not None and (self._conflicts is None or run['run_id'] in self._conflicts):
            _run_history(self._state, record)
