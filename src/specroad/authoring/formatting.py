"""Complete current formatting scope over native source bytes."""
from ..changes.request_ids import AuthoringError
from ..changes import ChangeOperation
from ..model.errors import ModelError
from ..model.paths import CURRENT_JSON_CLASSES, classify_path
from ..model.representation import NormalizationCandidate
from ..model._representation_scope import _validate_format_input


def operations(configuration, files):
    registry = configuration.data.get('language_registry', {}).get('path')
    result = []
    for path, raw in sorted(files.items()):
        kind = classify_path(path, configuration)
        if kind not in CURRENT_JSON_CLASSES or path == registry:
            continue
        try:
            _validate_format_input(configuration, path, raw, kind)
        except ModelError as error:
            if error.reason == 'protected_original_resource':
                continue
            raise
        candidate = NormalizationCandidate(path, raw)
        result.append(dict(op='representation_normalize', path=path,
            expected_byte_sha256=candidate.expected_byte_sha256,
            target_byte_sha256=candidate.result_byte_sha256))
    return result


def compile_intent(intent, sources, *, recorded=None):
    if intent != {'command_id': 'format'}:
        raise AuthoringError('invalid_authoring_intent')
    if recorded is not None:
        if not recorded or any(ChangeOperation(op).data['op'] != 'representation_normalize' for op in recorded):
            raise AuthoringError('request_operations_conflict', exit_code=6)
        return recorded
    return operations(sources.model.configuration, sources.model.source_files)
