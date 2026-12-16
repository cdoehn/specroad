"""Native sources and exact preimages for a guarded code-reference refresh."""
from dataclasses import replace
from functools import cached_property
import re

from ..changes.request_ids import AuthoringError
from ..model.paths import artifact_path
from ..qualification.services import native_services
from ..security import ProjectBoundary
from ..storage.record_artifact import RecordArtifact
from ..verification.code_reference_state import assess_code_reference


def code_reader(boundary, value, commit=None, *, checkout=None):
    if checkout is not None:
        boundary = checkout.boundary
    pinned = value.get('git_commit')
    if commit is not None and (type(commit) is not str or not re.fullmatch(r'(?:[a-f0-9]{40}|[a-f0-9]{64})', commit)
                               or pinned is not None and pinned != commit):
        raise AuthoringError('code_reference_git_commit_mismatch', pointer='/git_commit')
    if commit or pinned:
        from ..query.git_source import GitObjectSource
        if checkout is not None:
            return checkout.git_reader(commit or pinned)
        return GitObjectSource(boundary.root, commit or pinned)
    if 'git_blob' in value:
        raise AuthoringError('code_reference_git_source_required', pointer='/git_commit')
    return boundary


class ProjectCodeSource:
    """Bind an explicit checkout immediately and retain lazy project defaults."""
    def __init__(self, root, *, explicit=False, model_root=None):
        self.root = root
        self.checkout = None
        if explicit:
            from .code_checkout import CodeCheckout
            self.checkout = CodeCheckout(root, model_root=model_root)

    @cached_property
    def boundary(self):
        return ProjectBoundary(self.root) if self.checkout is None else self.checkout.boundary

    def reader(self, record, commit=None):
        return code_reader(self.boundary, record.data, commit, checkout=self.checkout)

    def __call__(self, model, record):
        return self.reader(record)


def project_code_services(root, services, *, explicit=False, model_root=None):
    """Never let a caller-selected checkout silently displace a host source."""
    services = native_services(services)
    if services.code_source is not None:
        if explicit:
            raise AuthoringError('code_source_already_bound', pointer='/code_root')
        return services
    return replace(services, code_source=ProjectCodeSource(root, explicit=explicit, model_root=model_root))


def selected_checkout(services):
    provider = getattr(services, 'code_source', None)
    return provider.checkout if type(provider) is ProjectCodeSource else None


def native_reader(provider, model, record, commit=None):
    if type(provider) is ProjectCodeSource:
        return provider.reader(record, commit)
    return provider(model.snapshot(), record)


def assessed(reader, record, checkout):
    observation = assess_code_reference(reader, record)
    if checkout is not None:
        report = observation.data
        checkout.bind(reader, report['path'], report['source']['file_sha256'] if report['source'] else None)
    return observation


def refresh_preimage(model, intent, services, *, proposed=None):
    """Bind the exact old record and observe its real source before accepting a repair."""
    path = artifact_path('code_ref', intent['target'], model.configuration.id_prefix)
    content = model.source_files.get(path)
    if content is None:
        raise AuthoringError('code_reference_record_missing', exit_code=6)
    record = RecordArtifact(content, expected_type='code_ref', path=path)
    if record.data['revision'] != intent['expected_revision']:
        raise AuthoringError('code_reference_revision_changed', pointer='/expected_revision', exit_code=6)
    reader = native_reader(services.code_source, model, record, intent.get('git_commit'))
    observed = assessed(reader, record, selected_checkout(services))
    if proposed is not None:
        from .code_links import observed_refresh
        if observed_refresh(record.data, observed.data, reader, intent) != proposed:
            raise AuthoringError('code_reference_proposed_refresh_changed', exit_code=6)
    return observed


def proposal_refresh_preimage(model, original, services):
    """Reconstruct a single guarded H.4 refresh from its immutable operation and source."""
    if services is None or services.code_source is None:
        return None
    return saved_refresh_preimage(model, original.data['change_plan']['operations'], services)


def saved_refresh_preimage(model, operations, services):
    """Only an exact, reproducible single refresh can repair a stale preimage."""
    if len(operations) != 1 or operations[0]['op'] != 'update':
        return None
    from .code_links import is_refresh, refresh_intent
    operation = operations[0]
    if not is_refresh(operation):
        return None
    return refresh_preimage(model, refresh_intent(operation), services, proposed=operation)
