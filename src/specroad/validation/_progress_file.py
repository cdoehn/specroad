"""One private, create-only publication followed by atomic updates of our own file."""
import errno
import json
import os
from pathlib import Path
import secrets
import stat

from ._cache_store import CacheMiss, _directory, _read, _separate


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
        requested = Path.cwd() / cwd / raw
        self.path = Path(os.path.abspath(requested))
        self.roots = tuple(_protected(invocation, cwd))
        self._check_roots()
        self.previous = None
        try:
            # Walk even the components before ".." without following links.
            with _directory(requested.parent, False) as parent:
                self.parent = os.fstat(parent)
                try:
                    info = os.stat(self.path.name, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    return
                if stat.S_ISLNK(info.st_mode):
                    raise CacheMiss('unsafe_file')
                raise FileExistsError(self.path.name)
        except OSError as error:
            if error.errno in (errno.ENOTDIR, errno.ELOOP):
                raise CacheMiss('unsafe_parent') from error
            raise

    def _check_roots(self):
        for root in self.roots:
            _separate(self.path, Path(root).resolve())

    def _check_parent(self, directory):
        self._check_roots()
        if not os.path.samestat(self.parent, os.fstat(directory)):
            raise CacheMiss('directory_changed')

    def _close(self):
        if self.previous is not None:
            stream, _ = self.previous
            self.previous = None
            stream.close()

    def _publish(self, directory, data, running):
        if not running and self.previous is None:
            raise CacheMiss('status_changed')
        temporary = '.specroad-status-' + secrets.token_hex(16)
        descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                             0o600, dir_fd=directory)
        stream = os.fdopen(descriptor, 'wb')
        try:
            self._install(directory, temporary, stream, data)
            self._close()
            if running:
                # Pin the inode until the next publication, even after an unlink.
                self.previous = stream, data
        finally:
            if self.previous is None or self.previous[0] is not stream:
                stream.close()

    def _install(self, directory, temporary, stream, data):
        name = self.path.name

        def same_file(path, handle):
            entry = os.stat(path, dir_fd=directory, follow_symlinks=False)
            return os.path.samestat(os.fstat(handle.fileno()), entry)

        moved = False
        try:
            stream.write(data)
            stream.flush()
            with _directory(self.path.parent, False) as current:
                self._check_parent(current)
            if not same_file(temporary, stream):
                raise CacheMiss('temporary_changed')
            if self.previous is None:
                os.link(temporary, name, src_dir_fd=directory, dst_dir_fd=directory,
                        follow_symlinks=False)
            else:
                original, content = self.previous
                if (not same_file(name, original) or _read(directory, name, len(content)) != content
                        or not same_file(name, original)):
                    raise CacheMiss('status_changed')
                os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
                moved = True
        finally:
            if not moved:
                try:
                    if same_file(temporary, stream):
                        os.unlink(temporary, dir_fd=directory)
                except FileNotFoundError:
                    pass

    def report_failure(self, record):
        if self.previous is not None:
            self(record)

    def __call__(self, record):
        try:
            data = (json.dumps(record, sort_keys=True, separators=(',', ':')) + '\n').encode()
            with _directory(self.path.parent, False) as directory:
                self._check_parent(directory)
                self._publish(directory, data, record['state'] == 'running')
        except BaseException:
            self._close()
            raise
