"""One private, create-only publication followed by atomic updates of our own file."""
import json
import os
from pathlib import Path
import secrets

from ._cache_store import CacheMiss, _destination, _directory, _read, _separate


def _protected(invocation, cwd):
    from ..authoring.code_qualification import ProjectCodeSource

    yield invocation.resolved.project_root
    provider = invocation.restore_services.code_source
    if provider is not None:
        if type(provider) is not ProjectCodeSource:
            raise CacheMiss('opaque_code_source')
        yield provider.boundary.root
    flags = invocation.options
    if flags.get('--cache') in ('read', 'read-write') and '--cache-dir' in flags:
        yield cwd / flags['--cache-dir']
        state = os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state'
        yield Path(state) / 'specroad-validation-v1'


class StatusFile:
    """Never adopt an old run, even if its JSON contains a familiar ID."""

    def __init__(self, invocation):
        if os.name != 'posix' or not hasattr(os, 'O_NOFOLLOW'):
            raise OSError('Safe status publication unavailable')
        cwd = invocation.resolved.working_directory or Path.cwd()
        raw = invocation.options['--status-file']
        if raw == '-' or raw.endswith('/') or raw.split('/')[-1] in ('.', '..'):
            raise CacheMiss('file_required')
        self.path = _destination(cwd / raw)
        self.roots = tuple(_protected(invocation, cwd))
        self._check_roots()
        with _directory(self.path.parent, False) as parent:
            self.parent = os.fstat(parent)
        self.previous = None

    def _check_roots(self):
        for root in self.roots:
            _separate(self.path, Path(root).resolve())

    def _check_parent(self, directory):
        self._check_roots()
        if (not os.path.samestat(self.parent, os.fstat(directory))
                or not os.path.samestat(self.parent, self.path.parent.lstat())):
            raise CacheMiss('directory_changed')

    def _publish(self, directory, data):
        name = self.path.name
        temporary = '.specroad-status-' + secrets.token_hex(16)
        descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                             0o600, dir_fd=directory)
        try:
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(data)
                stream.flush()
                current = os.fstat(stream.fileno())
            self._check_parent(directory)
            if self.previous is not None:
                original, content = self.previous
                if (_read(directory, name, len(content)) != content
                        or not os.path.samestat(original, os.stat(name, dir_fd=directory,
                                                                 follow_symlinks=False))):
                    raise CacheMiss('status_changed')
            if not os.path.samestat(current, os.stat(temporary, dir_fd=directory, follow_symlinks=False)):
                raise CacheMiss('temporary_changed')
            if self.previous is None:
                os.link(temporary, name, src_dir_fd=directory, dst_dir_fd=directory,
                        follow_symlinks=False)
            else:
                os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
            self.previous = current, data
        finally:
            try:
                os.unlink(temporary, dir_fd=directory)
            except FileNotFoundError:
                pass

    def __call__(self, record):
        data = (json.dumps(record, sort_keys=True, separators=(',', ':')) + '\n').encode()
        with _directory(self.path.parent, False) as directory:
            self._check_parent(directory)
            self._publish(directory, data)
