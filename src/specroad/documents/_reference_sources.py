"""Shared source, reference and table reads on one owned document snapshot."""
from functools import cached_property

from ..model.canonical import canonical_json_bytes
from ._read_model import (local_references, partial_observation, read_records, read_root,
                          require_read_model, typed_value)
from .blocks import ContentBlock


class ReferenceReads:
    """Private to a single pass. Construction does not read the model."""

    def __init__(self, model, *, recheck_partial=False):
        self.model = model
        self.recheck_partial = recheck_partial
        self.snapshot = None
        self.references = None
        self.roots = {}

    def prepare(self):
        require_read_model(self.model)
        if self.snapshot is None:
            snapshot = self.model.snapshot()
            records = read_records(snapshot)
            self.index = {record.identity.id: record for record in records}
            self.records = records
            self.snapshot = snapshot
        elif self.recheck_partial:
            # PartialDocumentModel.snapshot also checks live membership. Keep
            # that observation at each former render snapshot boundary.
            partial = partial_observation(self.snapshot)
            if partial is not None:
                partial.verify_current()
        return self.snapshot

    def block_source(self, block_id, error_type):
        require_read_model(self.model)
        if type(block_id) is not str:
            raise error_type('content_block_id_required', pointer='/block_id')
        self.prepare()
        source = self.index.get(block_id)
        if source is None:
            raise error_type('content_block_not_found', pointer='/block_id')
        return source

    def check_references(self):
        if self.references is None:
            self.references = local_references(self.snapshot, self.records)
        return self.references

    @cached_property
    def queries(self):
        from ..query.selection import _DocumentQueries
        return _DocumentQueries()

    @cached_property
    def plan_progress_inputs(self):
        return tuple(record.data for record in self.records)

    def sources(self, block_id, error_type):
        source = self.block_source(block_id, error_type)
        if source.identity.artifact_type != 'content_block':
            raise error_type('artifact_reference_block_required', path=source.path, pointer='/block_id')
        block = ContentBlock(source.source_bytes, path=source.path)
        if block.block_kind != 'artifact_ref':
            raise error_type('artifact_reference_block_required', path=source.path, pointer='/block_kind')
        self.check_references()
        position, relation = next((position, relation) for position, relation in enumerate(source.relations)
                                  if relation.type == 'references')
        target = self.index.get(relation.target)
        if target is None:
            raise error_type('artifact_reference_target_not_loaded', path=source.path, pointer='/relations')
        return self.snapshot, source, block, position, relation, target, typed_value(target)

    def root(self, descriptor):
        key = canonical_json_bytes(descriptor)
        if key not in self.roots:
            self.roots[key] = read_root(self.snapshot, descriptor)
        return self.roots[key]
