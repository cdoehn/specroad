"""Read-only prerequisites for the planned semantic three-way merge."""
from .sources import MergeSources, SourceRequest, SourceSnapshot, load_merge_sources
from .inventory import MergeInventory, build_merge_inventory, read_merge_inventory
from .fields import FieldValue, FieldConflict, FieldMergeResult, merge_fields
from .field_values import CollectionConflict
from .attachments import AttachmentConflict, AttachmentMergeResult, merge_attachments

__all__ = ['MergeSources', 'SourceRequest', 'SourceSnapshot', 'load_merge_sources',
           'MergeInventory', 'build_merge_inventory', 'read_merge_inventory',
           'FieldValue', 'FieldConflict', 'FieldMergeResult', 'merge_fields', 'CollectionConflict',
           'AttachmentConflict', 'AttachmentMergeResult', 'merge_attachments',
           'merge_relations', 'inspect_merge_identities', 'RelationMergeResult',
           'inspect_merge_lifecycle', 'LifecycleMergeResult']
from .relations import merge_relations, inspect_merge_identities, RelationMergeResult
from .lifecycle import inspect_merge_lifecycle, LifecycleMergeResult

from .conflicts import MergeConflicts, build_merge_conflicts, parse_merge_conflicts, read_merge_conflicts
__all__ += ['MergeConflicts', 'build_merge_conflicts', 'parse_merge_conflicts', 'read_merge_conflicts']

from .resolutions import (MergeResolutions, parse_merge_resolutions, parse_resolution_plan,
                          parse_resolution_value, read_merge_resolutions, resolve_merge_conflict)
__all__ += ['MergeResolutions', 'parse_merge_resolutions', 'parse_resolution_plan',
            'parse_resolution_value', 'read_merge_resolutions', 'resolve_merge_conflict']

from .metadata import MergeMetadata, prepare_merge_metadata, verify_merge_metadata
__all__ += ['MergeMetadata', 'prepare_merge_metadata', 'verify_merge_metadata']

from .target import MergeTarget, prepare_merge_target, verify_merge_target
__all__ += ['MergeTarget', 'prepare_merge_target', 'verify_merge_target']

from .publication import plan_merge_publication, apply_merge_publication
from .publication_backup import create_merge_backup
__all__ += ['plan_merge_publication','apply_merge_publication','create_merge_backup']

from .resolutions import resolve_merge_conflicts
__all__ += ['resolve_merge_conflicts']
