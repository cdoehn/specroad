"""Private, byte-bound input reuse for one live validation.

The cache has exactly the native JSON sources observed at preflight. It never
grows to include historical snapshots, foreign workspaces or derived plans.
Readers receive independent records and freshly bound manifest resources.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy

from ..graph.relations import SourceRelations
from ..graph._review_projection import context_projection
from ..model.canonical import canonical_json_sha256
from ..model.manifest_resources import artifact_entry
from ..model.model_manifest import ManifestResource

_CURRENT = ContextVar('specroad_validation_inventory', default=None)


class _Inventory:
    def __init__(self, documents, jobs):
        self.by_path = {d.path: SourceRelations(d.content, path=d.path) for d in documents}
        self.entries = {}
        self.endpoints = {}
        self.checked_paths = frozenset()
        self.edge_hashes = {}
        self.plans = {}
        self.relations = {}
        self.jobs = jobs
        self.authoring = False
        self.reuse = None

    def owns(self, record):
        return (type(record) is SourceRelations and type(record.path) is str
                and type(record.source_bytes) is bytes and record.validation_scope == 'relation_fields_only'
                and self.by_path.get(record.path) == record)

    def accept(self, rows):
        # Admission runs only after every partition and every row has matched.
        self.entries = {row.path: row.entry for row in rows}
        self.endpoints = {row.path: row.context for row in rows if row.context is not None}
        self.checked_paths = frozenset(self.entries)
        self.edge_hashes = {(row.path, key): digest
                            for row in rows for key, digest in row.relation_hashes}

    def schema_checked(self, record):
        return self.owns(record) and record.path in self.checked_paths

    def endpoint(self, source):
        if source.path not in self.endpoints:
            self.endpoints[source.path] = canonical_json_sha256(context_projection(source.data))
        return self.endpoints[source.path]


@contextmanager
def inventory(model, jobs):
    active = None
    if model is not None and model.legacy_manifest is None:
        active = _Inventory(model.documents, jobs)
    token = _CURRENT.set(active)
    try:
        yield active
    finally:
        _CURRENT.reset(token)


def current_inventory():
    return _CURRENT.get()


def read_plan(raw, *, path, id_prefix=None):
    """Rebind only an exact, twice-observed native carrier in live validation."""
    from ..storage.plan_markdown import parse_plan
    active = _CURRENT.get()
    if active is not None and type(path) is str and type(raw) is bytes:
        entry = active.plans.get(path)
        if entry is not None:
            prefix, source = entry
            if source.source_bytes == raw and (id_prefix is None or id_prefix == prefix):
                return deepcopy(source)
    return parse_plan(raw, path=path, id_prefix=id_prefix)


def read_native(document):
    active = _CURRENT.get()
    if active is not None and type(document.path) is str and type(document.content) is bytes:
        source = active.by_path.get(document.path)
        if source is not None and source.source_bytes == document.content:
            return deepcopy(source)
    return SourceRelations(document.content, path=document.path)


def prepared_resource(model, record):
    """Reuse only an owned native record, never a caller's editable dictionary."""
    active = _CURRENT.get()
    if active is None or getattr(model, 'legacy_manifest', None) is not None or not active.owns(record):
        return None
    if record.path not in active.entries:
        active.entries[record.path] = artifact_entry(record.data)
    return ManifestResource(model.binding, active.entries[record.path])
