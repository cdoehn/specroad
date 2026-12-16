"""Recheck working-file evidence across the existing native publication gates."""
from hashlib import sha256
import os

from ..changes.request_ids import AuthoringError
from ..security.resource_access import opened_resource


def _identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


class CodeInputs:
    def __init__(self, boundary):
        self.boundary = boundary
        self.observed = {}

    def read(self, path):
        """Observe file bytes and their stamp on the same guarded descriptor."""
        with opened_resource(self.boundary, path) as (descriptor, info):
            with os.fdopen(descriptor, 'rb', closefd=False) as stream:
                raw = stream.read()
            digest = sha256(raw).hexdigest()
            if path in self.observed and self.observed[path][0] != digest:
                raise AuthoringError('source_map_input_changed', exit_code=6)
            self.observed[path] = (digest, _identity(info))
        return raw, digest

    def bind(self, path, digest):
        previous = self.observed.get(path)
        if previous is not None and previous[0] != digest:
            raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
        self.observed[path] = (digest, self._stamp(path, digest, previous))

    def verify(self):
        for path, (digest, stamp) in self.observed.items():
            current = self._stamp(path, digest, (digest, stamp))
            self.observed[path] = (digest, current)

    def _stamp(self, path, digest, previous):
        with opened_resource(self.boundary, path, missing_ok=True) as (descriptor, info):
            if descriptor is None:
                raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
            stamp = _identity(info)
            if previous is None or previous[1] != stamp:
                actual = sha256()
                with os.fdopen(descriptor, 'rb', closefd=False) as stream:
                    for part in iter(lambda: stream.read(1024 * 1024), b''):
                        actual.update(part)
                if actual.hexdigest() != digest:
                    raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
        return stamp
