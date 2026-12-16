"""Read and assess a stored code reference using the H.1–H.3 selection rules."""
from .code_qualification import assessed, code_reader

from ..changes.request_ids import AuthoringError
from ..model.paths import artifact_path
from ..storage.record_artifact import read_record_artifact
from ..verification._code_selection_cursor import stored_line_span
from ..verification._code_selection_hash import normalized_text, selection_digest, selection_utf8


def _record(project, target):
    path = artifact_path('code_ref', target, project.configuration.id_prefix)
    return read_record_artifact(project, path, expected_type='code_ref')


def observe(project, target, git_commit=None, *, checkout=None):
    """Return the reader with the observation so refresh can recheck the selected bytes."""
    record = _record(project, target)
    value = record.data
    reader = code_reader(project.boundary, value, git_commit, checkout=checkout)
    report = assessed(reader, record, checkout).data
    if _record(project, target).source_bytes != record.source_bytes:
        raise AuthoringError('code_reference_record_changed', exit_code=6)
    return value, report, reader


def summary(project, target, git_commit=None, *, checkout=None):
    value, report, _ = observe(project, target, git_commit, checkout=checkout)
    if checkout is not None:
        path = artifact_path('code_ref', target, project.configuration.id_prefix)
        checkout.bind_check(project, path, report['reference_sha256'])
    source = report['source']
    return dict(format_version='code-ref-check-v1', id=target, revision=value['revision'],
                path=value['path'], state=report['state'], reason=report['reason'],
                diagnostics=report['diagnostics'], new_position=report['new_position'],
                file_sha256=source['file_sha256'] if source else None, git_commit=report['git_commit'])


def select_lines(raw, start, end, encoding):
    if type(start) is not int or type(end) is not int or not 1 <= start <= end:
        raise AuthoringError('code_reference_inclusive_range_required')
    text = normalized_text(raw, encoding)
    left, right, _ = stored_line_span(text, start, end)
    if left is None or right is None:
        raise AuthoringError('code_reference_range_outside_file', exit_code=3)
    return dict(start_line=start, end_line=end, encoding=encoding,
                selection_sha256=selection_digest(selection_utf8(text[left:right])))
