"""Short-lived code inputs. Never part of the model, work files or a plan."""
from hashlib import sha256
import os

from ..changes.request_ids import AuthoringError
from ..security import ProjectBoundary, SafetyViolation
from ..security.resource_access import opened_resource
from .code_inputs import CodeInputs


class CodeCheckout:
    """Bind the caller's directory once and retain only observations, never verdicts."""

    def __init__(self, root, *, model_root=None):
        self.boundary = ProjectBoundary(root)
        if os.path.abspath(root) != str(self.boundary.root):
            raise SafetyViolation('A canonical code root is required')
        # Work continuations can own their model binding instead of selecting
        # a live project. Never substitute the checkout for an absent model.
        self.model = None if model_root is None else ProjectBoundary(model_root)
        self.read_inputs = None
        self.files = CodeInputs(self.boundary)
        self.missing = set()
        self.trees = {}
        self.blobs = {}

    def bind_check(self, project, path, digest):
        """Keep the original record through delivery of a read-only check.

        A refresh legitimately replaces this file, so its writer verifies
        the model transaction separately instead of pinning the old bytes.
        """
        if self.model != project.boundary:
            raise SafetyViolation('The selected project changed')
        self.read_inputs = CodeInputs(self.model)
        self.read_inputs.bind('specroad.json', sha256(project.configuration_bytes).hexdigest())
        self.read_inputs.bind(path, digest)

    def _check_roots(self):
        for boundary in (self.boundary, self.model):
            if boundary is not None:
                boundary._check_root()
                # An ancestor may have become a link to the original inode.
                if os.path.realpath(boundary.root, strict=True) != str(boundary.root):
                    raise SafetyViolation('The selected root changed')

    def git_reader(self, commit):
        from ..query.git_source import GitObjectSource
        self.boundary._check_root()
        if commit not in self.trees:
            reader = GitObjectSource(self.boundary.root, commit)
            if reader.commit_id != commit:
                raise AuthoringError('code_reference_git_commit_mismatch', pointer='/git_commit')
            self.trees[commit] = reader
        return self.trees[commit]

    def bind(self, reader, path, digest):
        if reader is self.boundary:
            if digest is None:
                if path in self.files.observed:
                    raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
                self.missing.add(path)
            else:
                if path in self.missing:
                    raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
                self.files.bind(path, digest)
        else:
            key = reader.commit_id, path
            if self.blobs.setdefault(key, digest) != digest:
                raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)

    def verify(self):
        self._check_roots()
        self.files.verify()
        for path in sorted(self.missing):
            with opened_resource(self.boundary, path, missing_ok=True) as (descriptor, _):
                if descriptor is not None:
                    raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
        for (commit, path), digest in self.blobs.items():
            raw = self.trees[commit].read_optional_bytes(path)
            if (None if raw is None else sha256(raw).hexdigest()) != digest:
                raise AuthoringError('code_reference_observed_hash_changed', exit_code=6)
        if self.read_inputs is not None:
            self.read_inputs.verify()
        self._check_roots()
