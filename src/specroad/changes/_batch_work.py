"""One private working set for equivalent stages of a native batch write.

There is no persistent key or shared project registry. Live history, external
inputs, validation, authorization and observed file impacts are always fresh.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy

from ..model.canonical import canonical_json_bytes
from ..storage.json_syntax import parse_json_object


_CURRENT = ContextVar('specroad_batch_work', default=None)
_MAX_FILES = 65536
_MAX_BYTES = 128 * 1024 * 1024
_MAX_COMPARISON_BYTES = 16 * 1024 * 1024


class _Work:
    def __init__(self):
        self.closed = False
        self.target_files = None
        self.project = None
        self.comparison = None

    def close(self):
        # A callback may have copied the context. Revoke its work even
        # when it attempts another binding after the writer has exited.
        self.closed = True
        self.target_files = self.project = self.comparison = None


@contextmanager
def batch_work(enabled):
    # Start clean even when a host callback invokes another writer.
    work = _Work() if enabled else None
    token = _CURRENT.set(work)
    try:
        yield
    finally:
        _CURRENT.reset(token)
        if work is not None:
            work.close()


def bind_target(files):
    """Only the gate's private target image can enter the working set."""
    work = _CURRENT.get()
    if work is not None and not work.closed and work.target_files is None and _bounded(files):
        work.target_files = files


def _bounded(files):
    return (type(files) is dict and len(files) <= _MAX_FILES
            and all(type(p) is str and type(raw) is bytes for p, raw in files.items())
            and sum(len(p) + len(raw) for p, raw in files.items()) <= _MAX_BYTES)


def prepare_project(files, build):
    """Share the pure, successful native build only, before live providers run."""
    work = _CURRENT.get()
    if work is None or files is not work.target_files:
        return build(files)
    # Pin all paths and immutable bytes, including plans, packages and any
    # operational input. Never trust container identity or just a digest.
    if not _bounded(files):
        work.project = None
        return build(files)
    image = tuple(files.items())
    if work.project is not None:
        original, prototype = work.project
        if original == image:
            return deepcopy(prototype)
        work.project = None
    result = build(files)
    model, _ = result
    if model.legacy_manifest is None and not model.force_provenance:
        work.project = (image, deepcopy(result))
    return result


def _image(model):
    files = model.source_files
    if model.legacy_manifest is not None or model.force_provenance or not _bounded(files):
        return None
    binding = model.binding
    return (binding.project_id, binding.source_root, binding.root_identity,
            model._sources_sha256, model.profile.canonical_bytes,
            tuple(package.source_bytes for package in model.language_packages),
            tuple(files.items()))


def describe_target(before, after, plan, policy, strict, describe):
    """Reuse a detached semantic comparison after independent target validation."""
    work = _CURRENT.get()
    if work is None or work.target_files is None or policy.command_id != 'change.batch':
        return describe()
    left, right = _image(before), _image(after)
    if left is None or right is None:
        return describe()
    key = (left, right, plan.source_bytes, policy, strict)
    if work.comparison is not None:
        original, raw = work.comparison
        if original == key:
            saved = parse_json_object(raw)
            return saved['diff'], saved['impact']
        work.comparison = None
    diff, impact = describe()
    if all(impact[side]['complete'] for side in ('before', 'after')):
        raw = canonical_json_bytes({'diff': diff, 'impact': impact})
        if len(raw) <= _MAX_COMPARISON_BYTES:
            work.comparison = key, raw
    return diff, impact
