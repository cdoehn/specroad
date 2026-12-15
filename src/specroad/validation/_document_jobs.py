"""One pass over disjoint native JSON sources. No project paths are opened."""
from hashlib import sha256
import json
import os
import sys
from typing import NamedTuple

from ..runtime._local_jobs import interpreter, partitions
from ..runtime.children import run_child
from ..storage.json_syntax import parse_json_object
from ._model_checks import check_document
from .values import ModelDocument

_BOOTSTRAP = ('import sys; sys.path.insert(0, sys.argv[1]); '
              'from specroad.validation._document_jobs import _worker; _worker()')
_cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)
# Amortize interpreter startup and the private copy of the registry.
_MIN_DOCUMENTS_PER_JOB = 256


class _Observation(NamedTuple):
    path: str
    identity: str
    checksum: str
    fields: str
    language: str
    prose: bool


def worker_count(jobs, size):
    return min(jobs, _cpu_count() or 1, size // _MIN_DOCUMENTS_PER_JOB)


def _encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def _receipt(request, rows):
    digest = sha256(request)
    digest.update(_encode(rows))
    return _encode([digest.hexdigest(), rows])


def _inspect(request):
    from ..documents.blocks import ContentBlock
    from ..documents.prose import parse_prose
    from ..languages import evaluate_language
    from ..model.language_policy import LanguagePolicy
    from ..model.language_registry import LanguageRegistry
    from ..profiles.fields import observe_profile_fields

    rows, profile, configuration, registry_text = json.loads(request)
    merge = parse_json_object(profile.encode())['merge']
    registry = None
    if registry_text is not None:
        project = parse_json_object(configuration.encode())
        binding = project['language_registry']
        registry = LanguageRegistry(registry_text.encode(), expected_sha256=binding['sha256'],
                                    expected_version=binding['registry_version'])
        policy = LanguagePolicy(project.get('language_policy', {}))

    completed = []
    for path, text in rows:
        document = ModelDocument(path, text.encode())
        digest = sha256(document.content).hexdigest()
        data = parse_json_object(document.content, path=path)
        source = check_document(document, data)
        # Keep findings local. The parent reproduces any affected diagnostics
        # at their original stages, with the actual scope and diagnostic policy.
        _, findings = observe_profile_fields(merge, data)
        language = 'absent'
        if registry is not None and 'language' in data:
            result = evaluate_language(data['language'], policy=policy, registry=registry)
            language = 'repeat' if result['diagnostics'] else 'clean'
        prose = data['artifact_type'] == 'content_block' and data['block_kind'] in ('prose', 'admonition')
        if prose:
            parse_prose(ContentBlock(document.content, path=path))
        completed.append(_Observation(path, source.identity.id, digest, 'repeat' if findings else 'clean',
                                      language, prose))
    return _receipt(request, completed)


def _worker():
    sys.stdout.buffer.write(_inspect(sys.stdin.buffer.read()))


def _partition(model, documents, values):
    registry = model.language_registry
    request = _encode([[(d.path, d.content.decode()) for d in documents],
                       model.profile.canonical_bytes.decode(), model.configuration_bytes.decode(),
                       None if registry is None else registry.source_bytes.decode()])
    command, cwd = interpreter(_BOOTSTRAP)
    result = run_child(command, cwd=cwd, environment={'LANG': 'C.UTF-8'}, input_bytes=request)
    if result.returncode != 0:
        return None
    _, rows = json.loads(result.stdout)
    if (type(rows) is not list or len(rows) != len(documents)
            or _receipt(request, rows) != result.stdout):
        return None
    confirmed = []
    for doc, row in zip(documents, rows):
        if type(row) is not list or len(row) != 6:
            return None
        path, identity, checksum, fields, language, prose = row
        data = values[doc.path]
        expected = data['artifact_type'] == 'content_block' and data.get('block_kind') in ('prose', 'admonition')
        languages = ('clean', 'repeat') if registry is not None and 'language' in data else ('absent',)
        if (path != doc.path or identity != data['id']
                or checksum != sha256(doc.content).hexdigest() or fields not in ('clean', 'repeat')
                or language not in languages or prose is not expected):
            return None
        confirmed.append(_Observation(*row))
    return confirmed


def inspect_documents(model, values, workers):
    """Admit a whole pass or let the caller use the ordered serial algorithms."""
    def check(i):
        return _partition(model, model.documents[i::workers], values)

    groups = partitions(workers, check)
    if groups is None or any(group is None for group in groups):
        return None
    return [row for group in groups for row in group]
