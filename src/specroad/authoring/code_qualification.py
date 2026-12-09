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


def code_reader(boundary, value, commit=None):
    pinned = value.get('git_commit')
    if commit is not None and (type(commit) is not str or not re.fullmatch(r'(?:[a-f0-9]{40}|[a-f0-9]{64})', commit)
                               or pinned is not None and pinned != commit):
        raise AuthoringError('code_reference_git_commit_mismatch', pointer='/git_commit')
    if commit or pinned:
        from ..query.git_source import GitObjectSource
        return GitObjectSource(boundary.root, commit or pinned)
    if 'git_blob' in value:
        raise AuthoringError('code_reference_git_source_required', pointer='/git_commit')
    return boundary


class ProjectCodeSource:
    """Hold one checkout boundary throughout this invocation, binding it on first use."""
    def __init__(self, root):
        self.root = root

    @cached_property
    def boundary(self):
        return ProjectBoundary(self.root)

    def __call__(self, model, record):
        return code_reader(self.boundary, record.data)


def project_code_services(root, services):
    """Supply the selected checkout only when the host did not bind its own reader."""
    services = native_services(services)
    if services.code_source is not None:
        return services

    return replace(services, code_source=ProjectCodeSource(root))


def native_reader(provider, model, record, commit=None):
    if type(provider) is ProjectCodeSource:
        return code_reader(provider.boundary, record.data, commit)
    return provider(model.snapshot(), record)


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
    observed = assess_code_reference(reader, record)
    if proposed is not None:
        from .code_links import observed_refresh
        if observed_refresh(record.data, observed.data, reader, intent) != proposed:
            raise AuthoringError('code_reference_proposed_refresh_changed', exit_code=6)
    return observed


def proposal_refresh_preimage(model, original, services):
    """Reconstruct a single guarded H.4 refresh from its immutable operation and source."""
    if services is None or services.code_source is None:
        return None
    operations = original.data['change_plan']['operations']
    if len(operations) != 1 or operations[0]['op'] != 'update':
        return None
    from .code_links import is_refresh, refresh_intent
    operation = operations[0]
    if not is_refresh(operation):
        return None
    return refresh_preimage(model, refresh_intent(operation), services, proposed=operation)
