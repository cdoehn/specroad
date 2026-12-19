"""Publish large, self-contained artifact changes in one Linux directory exchange.

The root mutex, pending marker and all receipts stay at their original paths.
Only the calling writer can switch names or retire a verified private image.
"""
import ctypes
import errno
import os

from ..authoring._bootstrap_io import rename_function
from ._spec_tree import SpecTree
from .publication_check import _rights
from .publication_values import PublicationCheckError
from .write_guard_values import require

_MIN_FILES = 8
_RENAME_EXCHANGE = 2
_UNSUPPORTED = {errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP, errno.EXDEV}


def _exchange(function, stage, root):
    if function(stage, b'spec', root, b'spec', _RENAME_EXCHANGE) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def _eligible(session):
    # Only the normal model adapter opts in. Snapshot and force publications
    # have distinct backup, mode, prefix and interruption contracts.
    if (not session.inputs.tree_jobs or session.inputs.force_record is not None
            or session.inputs.effect_path is not None or len(session.paths) < _MIN_FILES
            or not all(p.startswith('spec/') for p in session.paths)):
        return False
    return all(p.count('/') == 2 for p in session.before.keys() | session.target.keys()
               if p.startswith('spec/'))


def _adopt(session, target):
    # No new identities are learned from live paths after the exchange.
    session.expected = dict(session.target)
    session.parents.update(target.parents)
    for path in session.before.keys() - session.target.keys():
        session.identities.pop(path)
        session.modes.pop(path)
        session.owners.pop(path)
    session.identities.update(target.ids)
    session.modes.update(target.modes)
    owner = (os.geteuid(), os.getegid(), 0)
    session.owners.update(dict.fromkeys(target.ids, owner))


def _retire(session, stage):
    session.held.check()
    session.private_tree.verify(stage, remove=True)
    session.private_tree = None
    session.guard()


def publish_tree(session):
    """False permits the file path only while the original is still in place."""
    if not _eligible(session):
        return False
    session.guard()
    root = session.files.root_fd
    source = SpecTree(session.before, session.modes.copy())
    try:
        function = rename_function()
        _rights(root, 'spec')
        with session.files.directory(('spec',)) as fd:
            if fd is None or not source.capture(session, fd):
                return False
    except PublicationCheckError:
        # The file writer may be able to update children of a read-only root.
        return False
    except OSError as error:
        if error.errno in _UNSUPPORTED:
            return False
        raise

    with session.files.directory((*session.storage, 'staging')) as stage:
        require(stage is not None and not os.listdir(stage), 'write_staging_changed')
        if os.fstat(stage).st_mode & 0o077 or os.fstat(stage).st_dev != os.fstat(root).st_dev:
            return False
        if os.fstat(stage).st_gid != os.getegid() or os.listxattr(stage):
            return False
        # Preserve unchanged Markdown and JSON bytes as well as edited modes.
        modes = {p: session.modes.get(p, 0o644) for p in session.target if p.startswith('spec/')}
        target = SpecTree(session.target, modes)
        target.build(stage, source, session.inputs.tree_jobs)
        session.private_tree = target
        session.checkpoint('tree_staged')
        session.qualify()
        session.checkpoint('before_tree_exchange')
        source.verify(root, private=False)
        session.guard()
        _rights(root, 'spec')
        session.held.check()
        source.check_root(root)
        target.check_root(stage)
        try:
            _exchange(function, stage, root)
        except OSError as error:
            if error.errno not in _UNSUPPORTED:
                raise
            # A missing kernel/filesystem capability is a pre-effect outcome.
            # Prove both original identities before falling back. Never retry
            # ambiguous I/O or any failure after a successful exchange.
            source.verify(root, private=False)
            session.guard()
            _retire(session, stage)
            return False
        session.checkpoint('tree_exchanged')
        os.fsync(root)
        os.fsync(stage)
        session.checkpoint('tree_synced')
        session.private_tree = source
        _adopt(session, target)
        target.verify(root, private=False)
        session.guard()
        _retire(session, stage)
        session.checkpoint('tree_retired')
        return True
